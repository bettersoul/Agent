package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"sync/atomic"
	"time"
)

// Segment 表示一个前缀 KV 缓存分段，key 为前缀区间，data 为压缩后的字节。
type Segment struct {
	Start, End uint64
	Data       []byte
}

// Cache 维护按前缀区间有序的分段，支持压缩与相邻合并。
type Cache struct {
	segs    []Segment
	merges  atomic.Int64
	compres atomic.Int64
	mu      chan struct{} // 使用单槽 channel 作为互斥，显式并发控制
}

func NewCache() *Cache { return &Cache{mu: make(chan struct{}, 1)} }

func (c *Cache) lock(ctx context.Context) error {
	select {
	case c.mu <- struct{}{}:
		return nil
	case <-ctx.Done():
		return ctx.Err()
	}
}
func (c *Cache) unlock() { <-c.mu }

func (c *Cache) Compress(ctx context.Context, s Segment) error {
	if err := c.lock(ctx); err != nil {
		return fmt.Errorf("lock: %w", err)
	}
	defer c.unlock()
	if s.End < s.Start {
		return errors.New("invalid segment range")
	}
	// 模拟压缩：截断零字节
	out := make([]byte, 0, len(s.Data))
	for _, b := range s.Data {
		if b != 0 {
			out = append(out, b)
		}
	}
	s.Data = out
	c.compressionAdd()
	c.segs = append(c.segs, s)
	return nil
}

func (c *Cache) compressionAdd() { c.compres.Add(1) }

// Merge 合并所有可相邻的段（End+1 >= Start）。
func (c *Cache) Merge(ctx context.Context, maxGap uint64) (int, error) {
	if err := c.lock(ctx); err != nil {
		return 0, fmt.Errorf("lock: %w", err)
	}
	defer c.unlock()
	sortSegments(c.segs)
	merged := c.segs[:0]
	var count int
	for _, s := range c.segs {
		if len(merged) == 0 {
			merged = append(merged, s)
			continue
		}
		last := &merged[len(merged)-1]
		if s.Start <= last.End+maxGap {
			last.End = maxUint(last.End, s.End)
			last.Data = append(last.Data, s.Data...)
			count++
			c.merges.Add(1)
			continue
		}
		merged = append(merged, s)
	}
	c.segs = merged
	return count, nil
}

func (c *Cache) Len() int { return len(c.segs) }

func maxUint(a, b uint64) uint64 {
	if a > b {
		return a
	}
	return b
}

func sortSegments(s []Segment) {
	for i := 1; i < len(s); i++ {
		for j := i; j > 0 && s[j-1].Start > s[j].Start; j-- {
			s[j-1], s[j] = s[j], s[j-1]
		}
	}
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	c := NewCache()
	segs := []Segment{
		{Start: 0, End: 10, Data: []byte("ab\x00cd")},
		{Start: 11, End: 20, Data: []byte("ef\x00gh")},
		{Start: 100, End: 110, Data: []byte("ij")},
	}
	for _, s := range segs {
		if err := c.Compress(ctx, s); err != nil {
			log.Printf("compress error: %v", err)
		}
	}
	n, err := c.Merge(ctx, 1)
	if err != nil {
		log.Fatalf("merge error: %v", err)
	}
	log.Printf("segments=%d merged=%d compressions=%d", c.Len(), n, c.compres.Load())
}
