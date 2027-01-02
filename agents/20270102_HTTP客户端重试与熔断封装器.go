package main

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"net/http"
	"os"
	"sync"
	"time"
)

// CircuitState 熔断器状态
type CircuitState int

const (
	StateClosed CircuitState = iota
	StateOpen
	StateHalfOpen
)

// RetryPolicy 重试策略
type RetryPolicy struct {
	MaxAttempts int
	BaseDelay   time.Duration
}

// CircuitBreaker 简单熔断器，基于连续失败次数
type CircuitBreaker struct {
	mu        sync.Mutex
	state     CircuitState
	failures  int
	threshold int
	openUntil time.Time
}

// Allow 判断当前是否允许请求通过
func (b *CircuitBreaker) Allow() bool {
	b.mu.Lock()
	defer b.mu.Unlock()
	switch b.state {
	case StateOpen:
		if time.Now().After(b.openUntil) {
			b.state = StateHalfOpen
			return true
		}
		return false
	default:
		return true
	}
}

// Record 记录一次请求结果
func (b *CircuitBreaker) Record(err error) {
	b.mu.Lock()
	defer b.mu.Unlock()
	if err == nil {
		b.state = StateClosed
		b.failures = 0
		return
	}
	b.failures++
	if b.failures >= b.threshold {
		b.state = StateOpen
		b.openUntil = time.Now().Add(5 * time.Second)
	}
}

// Client 封装 HTTP 客户端，提供重试与熔断
type Client struct {
	http    *http.Client
	policy  RetryPolicy
	breaker *CircuitBreaker
	log     *slog.Logger
}

// Do 执行请求，带重试与熔断
func (c *Client) Do(ctx context.Context, req *http.Request) (*http.Response, error) {
	if !c.breaker.Allow() {
		return nil, errors.New("circuit breaker open")
	}
	var lastErr error
	for attempt := 1; attempt <= c.policy.MaxAttempts; attempt++ {
		resp, err := c.http.Do(req.WithContext(ctx))
		if err == nil && resp.StatusCode < 500 {
			c.breaker.Record(nil)
			return resp, nil
		}
		if err != nil {
			lastErr = err
		} else {
			lastErr = fmt.Errorf("status %d", resp.StatusCode)
			resp.Body.Close()
		}
		c.log.Warn("request failed", "attempt", attempt, "err", lastErr)
		select {
		case <-ctx.Done():
			c.breaker.Record(lastErr)
			return nil, ctx.Err()
		case <-time.After(c.policy.BaseDelay * time.Duration(attempt)):
		}
	}
	c.breaker.Record(lastErr)
	return nil, lastErr
}

func main() {
	log := slog.New(slog.NewJSONHandler(os.Stdout, nil))
	c := &Client{
		http:    &http.Client{Timeout: 2 * time.Second},
		policy:  RetryPolicy{MaxAttempts: 3, BaseDelay: 100 * time.Millisecond},
		breaker: &CircuitBreaker{threshold: 2},
		log:     log,
	}
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	req, _ := http.NewRequest(http.MethodGet, "https://example.com", nil)
	resp, err := c.Do(ctx, req)
	if err != nil {
		log.Error("final failure", "err", err)
		return
	}
	defer resp.Body.Close()
	log.Info("success", "status", resp.StatusCode)
}
