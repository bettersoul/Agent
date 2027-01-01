package main

import (
	"context"
	"fmt"
	"log/slog"
	"os"
	"sync"
	"time"
)

// Stats 缓存统计计数器（面向性能：无锁读用原子语义由 sync.Mutex 粗粒度保护）
type Stats struct {
	mu          sync.Mutex
	hits        int64
	misses      int64
	evictions   int64
	hitRateHist []float64
}

// RecordHit 记录命中
func (s *Stats) RecordHit() { s.mu.Lock(); s.hits++; s.mu.Unlock() }

// RecordMiss 记录未命中
func (s *Stats) RecordMiss() { s.mu.Lock(); s.misses++; s.mu.Unlock() }

// RecordEviction 记录淘汰
func (s *Stats) RecordEviction() { s.mu.Lock(); s.evictions++; s.mu.Unlock() }

// Snapshot 返回一致快照与命中率
func (s *Stats) Snapshot() (hits, misses, evictions int64, rate float64) {
	s.mu.Lock()
	hits, misses, evictions = s.hits, s.misses, s.evictions
	total := hits + misses
	s.mu.Unlock()
	if total > 0 {
		rate = float64(hits) / float64(total)
	}
	return
}

// Cache 简易 LRU 式容量缓存，带指标
type Cache struct {
	mu    sync.Mutex
	data  map[string]string
	order []string
	cap   int
	stats *Stats
}

// NewCache 创建缓存
func NewCache(capacity int, stats *Stats) *Cache {
	return &Cache{data: make(map[string]string), cap: capacity, stats: stats}
}

// Get 查询缓存并记录命中情况
func (c *Cache) Get(key string) (string, bool) {
	c.mu.Lock()
	v, ok := c.data[key]
	c.mu.Unlock()
	if ok {
		c.stats.RecordHit()
	} else {
		c.stats.RecordMiss()
	}
	return v, ok
}

// Put 写入缓存，超容量时淘汰最旧项
func (c *Cache) Put(key, value string) {
	c.mu.Lock()
	defer c.mu.Unlock()
	if _, exists := c.data[key]; !exists && len(c.order) >= c.cap {
		old := c.order[0]
		c.order = c.order[1:]
		delete(c.data, old)
		c.stats.RecordEviction()
	}
	c.data[key] = value
	c.order = append(c.order, key)
}

// monitor 周期性输出命中率指标，直到 ctx 取消
func monitor(ctx context.Context, s *Stats, interval time.Duration, logger *slog.Logger) {
	ticker := time.NewTicker(interval)
	defer ticker.Stop()
	for {
		select {
		case <-ctx.Done():
			logger.Info("monitor stopped", "reason", ctx.Err())
			return
		case <-ticker.C:
			h, m, e, r := s.Snapshot()
			logger.Info("cache.metrics", "hits", h, "misses", m, "evictions", e, "hit_rate", fmt.Sprintf("%.2f", r))
		}
	}
}

func main() {
	logger := slog.New(slog.NewJSONHandler(os.Stdout, nil))
	stats := &Stats{}
	cache := NewCache(3, stats)
	ctx, cancel := context.WithTimeout(context.Background(), 500*time.Millisecond)
	defer cancel()
	go monitor(ctx, stats, 100*time.Millisecond, logger)

	for i := 0; i < 5; i++ {
		cache.Put(fmt.Sprintf("k%d", i), fmt.Sprintf("v%d", i))
	}
	for i := 0; i < 6; i++ {
		_, ok := cache.Get(fmt.Sprintf("k%d", i))
		_ = ok
	}
	<-ctx.Done()
	h, m, e, r := stats.Snapshot()
	fmt.Printf("final hits=%d misses=%d evictions=%d hit_rate=%.2f\n", h, m, e, r)
}
