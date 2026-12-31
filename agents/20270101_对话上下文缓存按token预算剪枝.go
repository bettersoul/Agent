package main

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"os"
	"sync"
	"time"
)

// Message 表示一条对话消息，Tokens 为预估 token 数。
type Message struct {
	Role   string
	Text   string
	Tokens int
}

// Cache 按 token 预算保存对话上下文，超出预算时从最旧消息开始剪枝。
type Cache struct {
	mu      sync.Mutex
	msgs    []Message
	used    int
	budget  int
	pruned  int
	dropped int
	log     *slog.Logger
}

// NewCache 创建容量为 budget 个 token 的上下文缓存。
func NewCache(budget int, log *slog.Logger) (*Cache, error) {
	if budget <= 0 {
		return nil, errors.New("budget must be positive")
	}
	return &Cache{budget: budget, log: log}, nil
}

// Append 追加消息并按预算剪枝，返回被剪掉的消息数。
func (c *Cache) Append(m Message) int {
	if m.Tokens < 0 {
		m.Tokens = 0
	}
	c.mu.Lock()
	defer c.mu.Unlock()
	c.msgs = append(c.msgs, m)
	c.used += m.Tokens
	cut := 0
	for c.used > c.budget && len(c.msgs) > 0 {
		c.used -= c.msgs[0].Tokens
		c.msgs = c.msgs[1:]
		cut++
	}
	c.pruned += cut
	c.log.Info("append", "role", m.Role, "tokens", m.Tokens, "used", c.used, "cut", cut)
	return cut
}

// Snapshot 返回当前上下文副本与占用 token 数。
func (c *Cache) Snapshot() ([]Message, int) {
	c.mu.Lock()
	defer c.mu.Unlock()
	out := make([]Message, len(c.msgs))
	copy(out, c.msgs)
	return out, c.used
}

// Run 用 context 控制并发写入，所有 goroutine 结束后返回统计。
func (c *Cache) Run(ctx context.Context, workers int, n int) (int, error) {
	var wg sync.WaitGroup
	var mu sync.Mutex
	totalCut := 0
	errCh := make(chan error, workers)
	for w := 0; w < workers; w++ {
		wg.Add(1)
		go func(id int) {
			defer wg.Done()
			for i := 0; i < n; i++ {
				select {
				case <-ctx.Done():
					errCh <- ctx.Err()
					return
				default:
				}
				cut := c.Append(Message{Role: "user", Text: fmt.Sprintf("w%d-%d", id, i), Tokens: 50})
				mu.Lock()
				totalCut += cut
				mu.Unlock()
			}
		}(w)
	}
	wg.Wait()
	close(errCh)
	for err := range errCh {
		if err != nil {
			return totalCut, err
		}
	}
	return totalCut, nil
}

func main() {
	log := slog.New(slog.NewJSONHandler(os.Stdout, &slog.HandlerOptions{Level: slog.LevelInfo}))
	cache, err := NewCache(400, log)
	if err != nil {
		log.Error("init failed", "err", err)
		os.Exit(1)
	}
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	cut, err := cache.Run(ctx, 4, 10)
	if err != nil {
		log.Error("run failed", "err", err)
		os.Exit(1)
	}
	msgs, used := cache.Snapshot()
	log.Info("done", "cut", cut, "kept", len(msgs), "used", used, "budget", cache.budget)
}
