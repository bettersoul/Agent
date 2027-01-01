package main

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"fmt"
	"log/slog"
	"os"
	"strings"
	"sync"
	"time"
)

// CacheKey 规范化后的提示词模板缓存键
type CacheKey string

// Normalize 压缩空白并去除首尾空白后生成稳定哈希键
func Normalize(tmpl string) CacheKey {
	fields := strings.Fields(tmpl)
	h := sha256.Sum256([]byte(strings.Join(fields, " ")))
	return CacheKey(hex.EncodeToString(h[:]))
}

// Cache 模板缓存接口
type Cache interface {
	Get(ctx context.Context, key CacheKey) (string, bool, error)
	Put(ctx context.Context, key CacheKey, val string) error
}

// memCache 带锁的并发安全内存缓存
type memCache struct {
	mu sync.RWMutex
	m  map[CacheKey]string
}

func NewMemCache() *memCache { return &memCache{m: make(map[CacheKey]string)} }

func (c *memCache) Get(ctx context.Context, key CacheKey) (string, bool, error) {
	if err := ctx.Err(); err != nil {
		return "", false, err
	}
	c.mu.RLock()
	defer c.mu.RUnlock()
	v, ok := c.m[key]
	return v, ok, nil
}

func (c *memCache) Put(ctx context.Context, key CacheKey, val string) error {
	if err := ctx.Err(); err != nil {
		return err
	}
	c.mu.Lock()
	defer c.mu.Unlock()
	c.m[key] = val
	return nil
}

func main() {
	logger := slog.New(slog.NewJSONHandler(os.Stdout, &slog.HandlerOptions{Level: slog.LevelInfo}))
	cache := NewMemCache()
	ctx, cancel := context.WithTimeout(context.Background(), 200*time.Millisecond)
	defer cancel()

	templates := []string{
		"  你好   世界 ",
		"你好 世界",
		"Summarize the   following text",
	}
	var wg sync.WaitGroup
	for _, tmpl := range templates {
		wg.Add(1)
		go func(t string) {
			defer wg.Done()
			key := Normalize(t)
			if v, ok, err := cache.Get(ctx, key); err == nil && ok {
				logger.Info("cache hit", "key", key, "value", v)
				return
			}
			if err := cache.Put(ctx, key, t); err != nil {
				logger.Error("cache put failed", "err", err)
				return
			}
			logger.Info("cache store", "key", key, "value", t)
		}(tmpl)
	}
	wg.Wait()
	fmt.Println("done")
}
