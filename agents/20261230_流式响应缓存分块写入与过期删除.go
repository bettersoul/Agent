package main

import (
	"context"
	"fmt"
	"log"
	"sync"
	"time"
)

// Chunk 表示流式响应中的一个缓存分块。
type Chunk struct {
	ID    int
	Data  []byte
	At    time.Time
}

// ChunkCache 支持分块写入与过期删除的并发安全缓存。
type ChunkCache struct {
	mu     sync.Mutex
	chunks map[int]Chunk
	ttl    time.Duration
	seq    int
	stats  map[string]int
}

// NewChunkCache 创建一个带 TTL 的分块缓存。
func NewChunkCache(ttl time.Duration) *ChunkCache {
	return &ChunkCache{chunks: make(map[int]Chunk), ttl: ttl, stats: map[string]int{}}
}

// Write 写入一个分块并返回其 ID。
func (c *ChunkCache) Write(ctx context.Context, data []byte) (int, error) {
	if err := ctx.Err(); err != nil {
		return 0, err
	}
	c.mu.Lock()
	defer c.mu.Unlock()
	c.seq++
	id := c.seq
	c.chunks[id] = Chunk{ID: id, Data: append([]byte(nil), data...), At: time.Now()}
	c.stats["write"]++
	return id, nil
}

// Read 读取分块，过期或不存在返回错误。
func (c *ChunkCache) Read(id int) (Chunk, error) {
	c.mu.Lock()
	defer c.mu.Unlock()
	ch, ok := c.chunks[id]
	if !ok {
		return Chunk{}, fmt.Errorf("chunk %d not found", id)
	}
	if time.Since(ch.At) > c.ttl {
		delete(c.chunks, id)
		c.stats["expired"]++
		return Chunk{}, fmt.Errorf("chunk %d expired", id)
	}
	c.stats["hit"]++
	return ch, nil
}

// Expire 删除所有过期分块并返回删除数量。
func (c *ChunkCache) Expire() int {
	c.mu.Lock()
	defer c.mu.Unlock()
	n := 0
	for id, ch := range c.chunks {
		if time.Since(ch.At) > c.ttl {
			delete(c.chunks, id)
			n++
		}
	}
	c.stats["expired"] += n
	return n
}

// Stats 返回可观测指标快照。
func (c *ChunkCache) Stats() map[string]int {
	c.mu.Lock()
	defer c.mu.Unlock()
	out := make(map[string]int, len(c.stats))
	for k, v := range c.stats {
		out[k] = v
	}
	return out
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	cache := NewChunkCache(100 * time.Millisecond)

	id, err := cache.Write(ctx, []byte("stream-chunk-1"))
	if err != nil {
		log.Fatalf("write failed: %v", err)
	}
	if ch, err := cache.Read(id); err == nil {
		log.Printf("read ok id=%d data=%q", ch.ID, ch.Data)
	}
	time.Sleep(150 * time.Millisecond)
	if _, err := cache.Read(id); err != nil {
		log.Printf("expected expiry: %v", err)
	}
	log.Printf("expired now=%d stats=%v", cache.Expire(), cache.Stats())
}
