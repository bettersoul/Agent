package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"sync"
	"sync/atomic"
	"time"
)

// Chunk 表示一个待缓存的数据分块。
type Chunk struct {
	Key  string
	Data []byte
	TS   time.Time
}

// Cache 是并发安全的流式响应分块缓存，支持分块写入、过期删除与指标统计。
type Cache struct {
	mu        sync.RWMutex
	items     map[string]*Chunk
	ch        chan Chunk
	ttl       time.Duration
	written   int64
	evicted   int64
	dropCount int64
	stop      chan struct{}
	wg        sync.WaitGroup
}

// NewCache 创建缓存并启动后台写入与过期清理协程。
func NewCache(ctx context.Context, ttl time.Duration, buf int) *Cache {
	c := &Cache{
		items: make(map[string]*Chunk),
		ch:    make(chan Chunk, buf),
		ttl:   ttl,
		stop:  make(chan struct{}),
	}
	c.wg.Add(2)
	go c.writerLoop(ctx)
	go c.evictLoop(ctx)
	return c
}

// Write 以非阻塞方式投递分块，缓冲满时丢弃并计入指标。
func (c *Cache) Write(chunk Chunk) {
	select {
	case c.ch <- chunk:
	default:
		atomic.AddInt64(&c.dropCount, 1)
	}
}

// writerLoop 消费分块并原子写入 map，保证写入顺序由 channel 串行化。
func (c *Cache) writerLoop(ctx context.Context) {
	defer c.wg.Done()
	for {
		select {
		case <-ctx.Done():
			return
		case <-c.stop:
			return
		case chunk := <-c.ch:
			c.mu.Lock()
			c.items[chunk.Key] = &chunk
			c.mu.Unlock()
			atomic.AddInt64(&c.written, 1)
		}
	}
}

// evictLoop 周期性扫描并删除超过 TTL 的条目。
func (c *Cache) evictLoop(ctx context.Context) {
	defer c.wg.Done()
	ticker := time.NewTicker(c.ttl / 2)
	defer ticker.Stop()
	for {
		select {
		case <-ctx.Done():
			return
		case <-c.stop:
			return
		case now := <-ticker.C:
			c.mu.Lock()
			for k, v := range c.items {
				if now.Sub(v.TS) > c.ttl {
					delete(c.items, k)
					atomic.AddInt64(&c.evicted, 1)
				}
			}
			c.mu.Unlock()
		}
	}
}

// Close 停止后台协程并等待其退出，保证资源清理。
func (c *Cache) Close() error {
	select {
	case <-c.stop:
		return errors.New("cache already closed")
	default:
		close(c.stop)
		c.wg.Wait()
		return nil
	}
}

// Snapshot 返回当前指标与条目数，用于可观测性输出。
func (c *Cache) Snapshot() (size int, written, evicted, dropped int64) {
	c.mu.RLock()
	size = len(c.items)
	c.mu.RUnlock()
	return size, atomic.LoadInt64(&c.written), atomic.LoadInt64(&c.evicted), atomic.LoadInt64(&c.dropCount)
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	cache := NewCache(ctx, 300*time.Millisecond, 16)
	// 模拟流式分块写入
	for i := 0; i < 100; i++ {
		cache.Write(Chunk{Key: fmt.Sprintf("chunk-%d", i%10), Data: make([]byte, 8), TS: time.Now()})
	}
	time.Sleep(700 * time.Millisecond)
	size, written, evicted, dropped := cache.Snapshot()
	log.Printf("size=%d written=%d evicted=%d dropped=%d", size, written, evicted, dropped)
	if err := cache.Close(); err != nil {
		log.Printf("close error: %v", err)
	}
	log.Println("done")
}
