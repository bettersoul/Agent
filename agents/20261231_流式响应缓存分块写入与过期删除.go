package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"sync"
	"time"
)

type Chunk struct {
	Key  string
	Seq  int
	Data []byte
}

type Cache struct {
	mu      sync.Mutex
	chunks  map[string][][]byte
	expire  map[string]time.Time
	ttl     time.Duration
	evicted int64
}

func NewCache(ttl time.Duration) *Cache {
	return &Cache{chunks: make(map[string][][]byte), expire: make(map[string]time.Time), ttl: ttl}
}

// WriteChunk appends one stream chunk to key, refreshing expiration.
func (c *Cache) WriteChunk(k string, seq int, data []byte) error {
	if k == "" {
		return errors.New("cache: empty key")
	}
	c.mu.Lock()
	defer c.mu.Unlock()
	if exp, ok := c.expire[k]; ok && time.Now().After(exp) {
		delete(c.chunks, k)
		delete(c.expire, k)
		c.evicted++
	}
	c.chunks[k] = append(c.chunks[k], data)
	c.expire[k] = time.Now().Add(c.ttl)
	log.Printf("write key=%s seq=%d size=%d chunks=%d", k, seq, len(data), len(c.chunks[k]))
	return nil
}

// Read joins all chunks for key in write order.
func (c *Cache) Read(k string) ([]byte, bool) {
	c.mu.Lock()
	defer c.mu.Unlock()
	if exp, ok := c.expire[k]; ok && time.Now().After(exp) {
		delete(c.chunks, k)
		delete(c.expire, k)
		c.evicted++
		return nil, false
	}
	parts, ok := c.chunks[k]
	if !ok {
		return nil, false
	}
	total := 0
	for _, p := range parts {
		total += len(p)
	}
	out := make([]byte, 0, total)
	for _, p := range parts {
		out = append(out, p...)
	}
	return out, true
}

// Cleanup removes expired entries; run from a ticker goroutine.
func (c *Cache) Cleanup() int {
	c.mu.Lock()
	defer c.mu.Unlock()
	now := time.Now()
	n := 0
	for k, exp := range c.expire {
		if now.After(exp) {
			delete(c.chunks, k)
			delete(c.expire, k)
			n++
		}
	}
	c.evicted += int64(n)
	return n
}

func main() {
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	c := NewCache(300 * time.Millisecond)

	go func() {
		t := time.NewTicker(100 * time.Millisecond)
		defer t.Stop()
		for {
			select {
			case <-ctx.Done():
				return
			case <-t.C:
				if n := c.Cleanup(); n > 0 {
					log.Printf("cleanup removed=%d", n)
				}
			}
		}
	}()

	input := []Chunk{{"a", 0, []byte("he")}, {"a", 1, []byte("llo")}, {"b", 0, []byte("world")}}
	for _, ch := range input {
		if err := c.WriteChunk(ch.Key, ch.Seq, ch.Data); err != nil {
			log.Printf("write error: %v", err)
		}
	}
	if v, ok := c.Read("a"); ok {
		fmt.Printf("a=%s\n", v)
	}
	time.Sleep(400 * time.Millisecond)
	_, ok := c.Read("a")
	fmt.Printf("expired=%v evicted=%d\n", !ok, c.evicted)
}
