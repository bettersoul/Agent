package main

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"sync"
	"time"
)

// Entry 表示一条语义缓存项
type Entry struct {
	Key     string    // 语义键
	Vec     []float64 // 向量
	Expires time.Time // 过期时间
}

// Cache 是带相似度去重与过期清理的语义缓存
type Cache struct {
	mu       sync.RWMutex
	items    map[string]*Entry
	threshold float64 // 相似度阈值
	ttl      time.Duration
	evictions int64
}

// NewCache 创建语义缓存
func NewCache(threshold float64, ttl time.Duration) *Cache {
	return &Cache{items: make(map[string]*Entry), threshold: threshold, ttl: ttl}
}

// cosine 计算余弦相似度
func cosine(a, b []float64) float64 {
	if len(a) != len(b) || len(a) == 0 {
		return 0
	}
	var dot, na, nb float64
	for i := range a {
		dot += a[i] * b[i]
		na += a[i] * a[i]
		nb += b[i] * b[i]
	}
	if na == 0 || nb == 0 {
		return 0
	}
	return dot / (sqrt(na) * sqrt(nb))
}

// sqrt 简单牛顿迭代开方，避免额外依赖
func sqrt(x float64) float64 {
	if x <= 0 {
		return 0
	}
	z := x
	for i := 0; i < 20; i++ {
		z = 0.5 * (z + x/z)
	}
	return z
}

// Put 写入缓存，若与已有项相似度超过阈值则去重跳过
func (c *Cache) Put(key string, vec []float64) error {
	if len(vec) == 0 {
		return errors.New("空向量")
	}
	c.mu.Lock()
	defer c.mu.Unlock()
	for _, e := range c.items {
		if cosine(e.Vec, vec) >= c.threshold {
			c.evictions++
			return fmt.Errorf("语义重复: 命中 %q, 已跳过", e.Key)
		}
	}
	c.items[key] = &Entry{Key: key, Vec: vec, Expires: time.Now().Add(c.ttl)}
	return nil
}

// Cleanup 清理过期项，返回清理数量
func (c *Cache) Cleanup(now time.Time) int {
	c.mu.Lock()
	defer c.mu.Unlock()
	n := 0
	for k, e := range c.items {
		if now.After(e.Expires) {
			delete(c.items, k)
			n++
		}
	}
	return n
}

// StartJanitor 后台定时清理，通过 context 控制生命周期
func (c *Cache) StartJanitor(ctx context.Context, interval time.Duration, log *slog.Logger) {
	go func() {
		t := time.NewTicker(interval)
		defer t.Stop()
		for {
			select {
			case <-ctx.Done():
				log.Info("janitor 退出", "reason", ctx.Err())
				return
			case now := <-t.C:
				if n := c.Cleanup(now); n > 0 {
					log.Info("清理过期项", "count", n)
				}
			}
		}
	}()
}

func main() {
	log := slog.Default()
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	c := NewCache(0.95, 300*time.Millisecond)
	c.StartJanitor(ctx, 100*time.Millisecond, log)
	if err := c.Put("a", []float64{1, 0, 0}); err != nil {
		log.Error("put 失败", "err", err)
	}
	if err := c.Put("b", []float64{0.99, 0.01, 0}); err != nil {
		log.Warn("去重", "err", err)
	}
	if err := c.Put("c", []float64{0, 1, 0}); err != nil {
		log.Error("put 失败", "err", err)
	}
	<-ctx.Done()
	time.Sleep(50 * time.Millisecond)
	log.Info("完成", "evictions", c.evictions)
}
