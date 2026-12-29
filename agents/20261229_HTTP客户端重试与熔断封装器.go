package main

import (
	"context"
	"errors"
	"fmt"
	"io"
	"log"
	"net/http"
	"sync"
	"sync/atomic"
	"time"
)

// ErrCircuitOpen 表示熔断器处于打开状态，请求被快速失败。
var ErrCircuitOpen = errors.New("circuit open")

// CircuitBreaker 是一个基于连续失败计数的简单熔断器。
type CircuitBreaker struct {
	mu       sync.Mutex
	fails    int
	limit    int
	openUntil time.Time
	cooldown time.Duration
	opens    atomic.Int64 // 打开次数指标
}

// NewCircuitBreaker 创建熔断器，连续失败达到 limit 后打开 cooldown 时长。
func NewCircuitBreaker(limit int, cooldown time.Duration) *CircuitBreaker {
	return &CircuitBreaker{limit: limit, cooldown: cooldown}
}

// Allow 判断当前是否允许发起请求。
func (b *CircuitBreaker) Allow() bool {
	b.mu.Lock()
	defer b.mu.Unlock()
	if b.openUntil.IsZero() {
		return true
	}
	if time.Now().After(b.openUntil) {
		b.openUntil = time.Time{}
		b.fails = 0
		return true
	}
	return false
}

// Record 记录一次请求结果，success 为真时清零失败计数。
func (b *CircuitBreaker) Record(success bool) {
	b.mu.Lock()
	defer b.mu.Unlock()
	if success {
		b.fails = 0
		return
	}
	b.fails++
	if b.fails >= b.limit {
		b.openUntil = time.Now().Add(b.cooldown)
		b.opens.Add(1)
		log.Printf("circuit opened, cooldown=%s", b.cooldown)
	}
}

// Client 是带重试与熔断的 HTTP 客户端封装。
type Client struct {
	HTTP     *http.Client
	Breaker  *CircuitBreaker
	Retries  int
	Backoff  time.Duration
	Requests atomic.Int64 // 总请求数指标
	Failures atomic.Int64 // 失败请求数指标
}

// Do 发送请求，失败时按指数退避重试，并由熔断器保护。
func (c *Client) Do(ctx context.Context, req *http.Request) (*http.Response, error) {
	var lastErr error
	for attempt := 0; attempt <= c.Retries; attempt++ {
		if !c.Breaker.Allow() {
			return nil, ErrCircuitOpen
		}
		c.Requests.Add(1)
		// 每次重试需要重建请求体（此处假设无 Body 或可重复读取的场景）
		resp, err := c.HTTP.Do(req.WithContext(ctx))
		if err == nil && resp.StatusCode < 500 {
			c.Breaker.Record(true)
			return resp, nil
		}
		if err != nil {
			lastErr = err
		} else {
			io.Copy(io.Discard, resp.Body)
			resp.Body.Close()
			lastErr = fmt.Errorf("status %d", resp.StatusCode)
		}
		c.Breaker.Record(false)
		c.Failures.Add(1)
		if attempt == c.Retries {
			break
		}
		select {
		case <-ctx.Done():
			return nil, ctx.Err()
		case <-time.After(c.Backoff << attempt):
		}
	}
	return nil, lastErr
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	cli := &Client{
		HTTP:    &http.Client{Timeout: 2 * time.Second},
		Breaker: NewCircuitBreaker(3, 10*time.Second),
		Retries: 2,
		Backoff: 100 * time.Millisecond,
	}
	req, err := http.NewRequest(http.MethodGet, "https://example.com", nil)
	if err != nil {
		log.Fatalf("build request: %v", err)
	}
	resp, err := cli.Do(ctx, req)
	if err != nil {
		log.Printf("request failed: %v", err)
	} else {
		io.Copy(io.Discard, resp.Body)
		resp.Body.Close()
		log.Printf("status=%d", resp.StatusCode)
	}
	log.Printf("metrics requests=%d failures=%d circuitOpens=%d",
		cli.Requests.Load(), cli.Failures.Load(), cli.Breaker.opens.Load())
}
