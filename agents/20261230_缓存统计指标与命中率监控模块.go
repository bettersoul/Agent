package main

import (
	"context"
	"encoding/json"
	"fmt"
	"log"
	"os"
	"sync"
	"sync/atomic"
	"time"
)

// Metrics 缓存统计指标，面向并发读写设计
type Metrics struct {
	Hits      atomic.Int64
	Misses    atomic.Int64
	Evictions atomic.Int64
	mu        sync.Mutex
	latencies []int64 // 采样延迟(ns)，用于 P50/P95
	maxSample int
}

// NewMetrics 创建指标收集器
func NewMetrics(maxSample int) *Metrics { return &Metrics{maxSample: maxSample} }

// RecordHit 记录命中，dur 为查找耗时
func (m *Metrics) RecordHit(dur time.Duration) {
	m.Hits.Add(1)
	m.mu.Lock()
	if len(m.latencies) < m.maxSample {
		m.latencies = append(m.latencies, dur.Nanoseconds())
	}
	m.mu.Unlock()
}

// RecordMiss 记录未命中
func (m *Metrics) RecordMiss() { m.Misses.Add(1) }

// Snapshot 返回瞬时快照，命中率与延迟分位数
func (m *Metrics) Snapshot() map[string]any {
	h, ms, ev := m.Hits.Load(), m.Misses.Load(), m.Evictions.Load()
	total := h + ms
	rate := 0.0
	if total > 0 {
		rate = float64(h) / float64(total)
	}
	m.mu.Lock()
	ls := append([]int64(nil), m.latencies...)
	m.mu.Unlock()
	return map[string]any{"hits": h, "misses": ms, "evictions": ev, "hit_rate": rate,
		"p50_ns": percentile(ls, 50), "p95_ns": percentile(ls, 95)}
}

// percentile 简单排序取分位，样本量受限故成本可控
func percentile(xs []int64, p int) int64 {
	if len(xs) == 0 {
		return 0
	}
	for i := 1; i < len(xs); i++ {
		for j := i; j > 0 && xs[j] < xs[j-1]; j-- {
			xs[j], xs[j-1] = xs[j-1], xs[j]
		}
	}
	idx := (len(xs) - 1) * p / 100
	return xs[idx]
}

// Cache 极简 LRU 风格缓存接口
type Cache interface {
	Get(ctx context.Context, k string) (string, bool)
	Set(k, v string)
}

// SimpleCache 基于 map 的缓存，带容量上限
type SimpleCache struct {
	mu    sync.RWMutex
	data  map[string]string
	limit int
	m     *Metrics
}

// NewSimpleCache 构造缓存
func NewSimpleCache(limit int, m *Metrics) *SimpleCache {
	return &SimpleCache{data: make(map[string]string, limit), limit: limit, m: m}
}

// Get 读取并记录指标
func (c *SimpleCache) Get(ctx context.Context, k string) (string, bool) {
	start := time.Now()
	if err := ctx.Err(); err != nil {
		return "", false
	}
	c.mu.RLock()
	v, ok := c.data[k]
	c.mu.RUnlock()
	dur := time.Since(start)
	if ok {
		c.m.RecordHit(dur)
	} else {
		c.m.RecordMiss()
	}
	return v, ok
}

// Set 写入，超容量时淘汰一个键
func (c *SimpleCache) Set(k, v string) {
	c.mu.Lock()
	defer c.mu.Unlock()
	if _, exists := c.data[k]; !exists && len(c.data) >= c.limit {
		for old := range c.data {
			delete(c.data, old)
			c.m.Evictions.Add(1)
			break
		}
	}
	c.data[k] = v
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	m := NewMetrics(1000)
	c := NewSimpleCache(4, m)
	var wg sync.WaitGroup
	for i := 0; i < 8; i++ {
		wg.Add(1)
		go func(id int) {
			defer wg.Done()
			for j := 0; j < 200; j++ {
				key := fmt.Sprintf("k%d", j%10)
				if _, ok := c.Get(ctx, key); !ok {
					c.Set(key, fmt.Sprintf("v-%d-%d", id, j))
				}
			}
		}(i)
	}
	wg.Wait()
	enc := json.NewEncoder(os.Stdout)
	enc.SetIndent("", "  ")
	if err := enc.Encode(m.Snapshot()); err != nil {
		log.Fatalf("encode snapshot: %v", err)
	}
}
