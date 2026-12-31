package main

import (
	"context"
	"encoding/json"
	"fmt"
	"log"
	"sync"
	"time"
)

// 消息结构体：一条对话消息
type Message struct {
	Role    string `json:"role"`
	Content string `json:"content"`
	Tokens  int    `json:"tokens"`
}

// 上下文缓存：按 token 预算剪枝
type ContextCache struct {
	mu       sync.RWMutex
	messages []Message
	budget   int
	used     int
	// 可观测性指标
	evictions int
	truncated int
}

// NewContextCache 创建带预算的上下文缓存
func NewContextCache(budget int) *ContextCache {
	return &ContextCache{budget: budget}
}

// Add 添加消息，超出预算时从最旧消息开始剪枝
func (c *ContextCache) Add(ctx context.Context, m Message) error {
	select {
	case <-ctx.Done():
		return ctx.Err()
	default:
	}
	c.mu.Lock()
	defer c.mu.Unlock()
	if m.Tokens > c.budget {
		// 单条消息超预算，截断内容语义由调用方负责，这里直接拒绝
		c.truncated++
		return fmt.Errorf("message tokens %d exceeds budget %d", m.Tokens, c.budget)
	}
	c.messages = append(c.messages, m)
	c.used += m.Tokens
	c.pruneLocked()
	return nil
}

// pruneLocked 在持有锁时从最旧消息开始驱逐，直到满足预算
func (c *ContextCache) pruneLocked() {
	for c.used > c.budget && len(c.messages) > 0 {
		oldest := c.messages[0]
		c.messages = c.messages[1:]
		c.used -= oldest.Tokens
		c.evictions++
		log.Printf("evicted role=%s tokens=%d used=%d", oldest.Role, oldest.Tokens, c.used)
	}
}

// Snapshot 返回当前上下文的只读拷贝
func (c *ContextCache) Snapshot() []Message {
	c.mu.RLock()
	defer c.mu.RUnlock()
	out := make([]Message, len(c.messages))
	copy(out, c.messages)
	return out
}

// Stats 返回可观测指标
func (c *ContextCache) Stats() map[string]int {
	c.mu.RLock()
	defer c.mu.RUnlock()
	return map[string]int{"messages": len(c.messages), "used": c.used, "budget": c.budget, "evictions": c.evictions, "truncated": c.truncated}
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	cache := NewContextCache(100)

	// 并发写入消息，验证锁与 context 控制
	var wg sync.WaitGroup
	for i := 0; i < 5; i++ {
		wg.Add(1)
		go func(idx int) {
			defer wg.Done()
			msg := Message{Role: "user", Content: fmt.Sprintf("msg-%d", idx), Tokens: 30}
			if err := cache.Add(ctx, msg); err != nil {
				log.Printf("add error: %v", err)
			}
		}(i)
	}
	wg.Wait()

	// 结构化输出最终状态
	stats, _ := json.Marshal(cache.Stats())
	log.Printf("stats=%s", stats)
	fmt.Printf("snapshot=%+v\n", cache.Snapshot())
}
