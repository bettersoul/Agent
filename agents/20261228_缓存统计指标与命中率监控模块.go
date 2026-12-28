package main

import (
	"context"
	"fmt"
	"log"
	"sync"
	"sync/atomic"
	"time"
)

// Stats 缓存统计指标：命中/未命中计数，支持原子并发读写与命中率计算。
type Stats struct {
	hits, misses atomic.Int64
}

func (s *Stats) Hit()  { s.hits.Add(1) }
func (s *Stats) Miss() { s.misses.Add(1) }

// HitRate 返回命中率（0~1），无请求时返回 0。
func (s *Stats) HitRate() float64 {
	h, m := s.hits.Load(), s.misses.Load()
	if h+m == 0 {
		return 0
	}
	return float64(h) / float64(h+m)
}

// Snapshot 结构化快照，便于日志/指标输出。
type Snapshot struct {
	Hits, Misses int64   `json:"hits"`
	HitRate      float64 `json:"hit_rate"`
}

func (s *Stats) Snapshot() Snapshot {
	return Snapshot{Hits: s.hits.Load(), Misses: s.misses.Load(), HitRate: s.HitRate()}
}

// Cache 带统计的缓存接口，便于测试替换。
type Cache interface {
	Get(key string) (string, bool)
	Set(key, val string)
	Stats() Snapshot
}

// MemCache 基于 map+互斥锁的简单缓存实现。
type MemCache struct {
	mu    sync.RWMutex
	data  map[string]string
	stats *Stats
}

func NewMemCache() *MemCache {
	return &MemCache{data: make(map[string]string), stats: &Stats{}}
}

func (c *MemCache) Get(key string) (string, bool) {
	c.mu.RLock()
	v, ok := c.data[key]
	c.mu.RUnlock()
	if ok {
		c.stats.Hit()
	} else {
		c.stats.Miss()
	}
	return v, ok
}

func (c *MemCache) Set(key, val string) {
	c.mu.Lock()
	c.data[key] = val
	c.mu.Unlock()
}

func (c *MemCache) Stats() Snapshot { return c.stats.Snapshot() }

// reporter 周期性采集并输出指标，支持 context 取消。
func reporter(ctx context.Context, c Cache, interval time.Duration, out chan<- Snapshot) {
	t := time.NewTicker(interval)
	defer t.Stop()
	for {
		select {
		case <-ctx.Done():
			close(out)
			return
		case <-t.C:
			s := c.Stats()
			log.Printf("cache stats hits=%d misses=%d hitRate=%.3f", s.Hits, s.Misses, s.HitRate)
			select {
			case out <- s:
			case <-ctx.Done():
				close(out)
				return
			}
		}
	}
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 300*time.Millisecond)
	defer cancel()
	c := NewMemCache()
	c.Set("a", "1")
	var wg sync.WaitGroup
	for i := 0; i < 4; i++ {
		wg.Add(1)
		go func(id int) {
			defer wg.Done()
			for j := 0; j < 100; j++ {
				c.Get("a")
				c.Get(fmt.Sprintf("miss-%d-%d", id, j))
			}
		}(i)
	}
	snap := make(chan Snapshot, 2)
	go reporter(ctx, c, 50*time.Millisecond, snap)
	wg.Wait()
	for s := range snap {
		fmt.Printf("%+v\n", s)
	}
	final := c.Stats()
	fmt.Printf("final: hits=%d misses=%d hitRate=%.4f\n", final.Hits, final.Misses, final.HitRate)
}
