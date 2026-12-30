package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"sync"
	"time"
)

// Msg 对话消息，Tokens 为预估 token 数
type Msg struct {
	Role   string
	Text   string
	Tokens int
}

// Cache 按 token 预算剪枝的对话上下文缓存
type Cache struct {
	mu      sync.Mutex
	msgs    []Msg
	total   int
	budget  int
	dropped int
}

func NewCache(budget int) *Cache {
	return &Cache{budget: budget}
}

// Append 追加消息并裁剪超出预算的最旧消息，返回被裁剪条数
func (c *Cache) Append(ctx context.Context, m Msg) (int, error) {
	if err := ctx.Err(); err != nil {
		return 0, err
	}
	if m.Tokens < 0 {
		return 0, errors.New("负 token 数不允许")
	}
	c.mu.Lock()
	defer c.mu.Unlock()
	c.msgs = append(c.msgs, m)
	c.total += m.Tokens
	n := 0
	for c.total > c.budget && len(c.msgs) > 1 { // 至少保留最新一条
		c.total -= c.msgs[0].Tokens
		c.msgs = c.msgs[1:]
		n++
		c.dropped++
	}
	return n, nil
}

// Snapshot 返回当前上下文副本与统计信息
func (c *Cache) Snapshot() ([]Msg, int, int) {
	c.mu.Lock()
	defer c.mu.Unlock()
	out := make([]Msg, len(c.msgs))
	copy(out, c.msgs)
	return out, c.total, c.dropped
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	c := NewCache(100) // 预算 100 tokens
	in := []Msg{{"user", "hi", 20}, {"assistant", "hello", 30}, {"user", "deep dive", 70}, {"assistant", "answer", 25}}
	var wg sync.WaitGroup
	for _, m := range in {
		m := m
		wg.Add(1)
		go func() {
			defer wg.Done()
			n, err := c.Append(ctx, m)
			if err != nil {
				log.Printf("append err: %v", err)
				return
			}
			if n > 0 {
				log.Printf("dropped %d oldest messages (tokens=%d)", n, m.Tokens)
			}
		}()
	}
	wg.Wait()
	msgs, total, dropped := c.Snapshot()
	fmt.Printf("kept=%d totalTokens=%d dropped=%d\n", len(msgs), total, dropped)
	for i, m := range msgs {
		fmt.Printf("  [%d] %s: %s (%d tokens)\n", i, m.Role, m.Text, m.Tokens)
	}
}
