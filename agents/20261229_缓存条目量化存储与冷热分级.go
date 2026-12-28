package main

import (
	"context"
	"fmt"
	"log"
	"sync"
	"sync/atomic"
	"time"
)

// 冷热分级：命中次数量化条目价值，用于淘汰与分级
type Level int

const (
	Cold Level = iota
	Warm
	Hot
)

type Entry struct {
	Key   string
	Val   string
	Hits  int
	Level Level
}

type Cache struct {
	mu    sync.Mutex
	items map[string]*Entry
	hits  int64
	evict int64
	stop  chan struct{}
}

func New() *Cache {
	c := &Cache{items: make(map[string]*Entry), stop: make(chan struct{})}
	go c.janitor()
	return c
}

// janitor 定期按量化命中数调整冷热分级并淘汰冷条目
func (c *Cache) janitor() {
	t := time.NewTicker(50 * time.Millisecond)
	defer t.Stop()
	for {
		select {
		case <-c.stop:
			return
		case <-t.C:
			c.rebalance()
		}
	}
}

func (c *Cache) rebalance() {
	c.mu.Lock()
	defer c.mu.Unlock()
	for k, e := range c.items {
		switch {
		case e.Hits >= 5:
			e.Level = Hot
		case e.Hits >= 2:
			e.Level = Warm
		default:
			e.Level = Cold
			delete(c.items, k)
			atomic.AddInt64(&c.evict, 1)
		}
	}
}

func (c *Cache) Get(ctx context.Context, k string) (string, bool) {
	select {
	case <-ctx.Done():
		return "", false
	default:
	}
	c.mu.Lock()
	defer c.mu.Unlock()
	e, ok := c.items[k]
	if !ok {
		return "", false
	}
	e.Hits++
	atomic.AddInt64(&c.hits, 1)
	return e.Val, true
}

func (c *Cache) Set(ctx context.Context, k, v string) error {
	select {
	case <-ctx.Done():
		return ctx.Err()
	default:
	}
	c.mu.Lock()
	defer c.mu.Unlock()
	c.items[k] = &Entry{Key: k, Val: v}
	return nil
}

func (c *Cache) Stats() string {
	c.mu.Lock()
	defer c.mu.Unlock()
	var cold, warm, hot int
	for _, e := range c.items {
		switch e.Level {
		case Hot:
			hot++
		case Warm:
			warm++
		default:
			cold++
		}
	}
	return fmt.Sprintf("items=%d cold=%d warm=%d hot=%d hits=%d evicted=%d",
		len(c.items), cold, warm, hot, atomic.LoadInt64(&c.hits), atomic.LoadInt64(&c.evict))
}

func (c *Cache) Close() { close(c.stop) }

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), time.Second)
	defer cancel()
	c := New()
	defer c.Close()
	for i := 0; i < 10; i++ {
		if err := c.Set(ctx, fmt.Sprintf("k%d", i), fmt.Sprintf("v%d", i)); err != nil {
			log.Printf("set error: %v", err)
			return
		}
	}
	for i := 0; i < 3; i++ {
		c.Get(ctx, "k1")
	}
	c.Get(ctx, "k2")
	time.Sleep(120 * time.Millisecond) // 等待 janitor 调整分级与淘汰
	fmt.Println("stats:", c.Stats())
}
