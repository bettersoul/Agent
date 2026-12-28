package main

import (
	"context"
	"errors"
	"fmt"
	"sync"
	"sync/atomic"
	"time"
)

// ErrRateLimited 表示任务因限流被拒绝。
var ErrRateLimited = errors.New("rate limited")

// RateLimiter 基于令牌桶的并发限流器。
type RateLimiter struct {
	mu       sync.Mutex
	tokens   float64
	capacity float64
	rate     float64
	last     time.Time
}

func NewRateLimiter(capacity, rate float64) *RateLimiter {
	return &RateLimiter{tokens: capacity, capacity: capacity, rate: rate, last: time.Now()}
}

// Allow 尝试消耗一个令牌，不阻塞。
func (r *RateLimiter) Allow(now time.Time) bool {
	r.mu.Lock()
	defer r.mu.Unlock()
	elapsed := now.Sub(r.last).Seconds()
	r.last = now
	r.tokens = min(r.capacity, r.tokens+elapsed*r.rate)
	if r.tokens < 1 {
		return false
	}
	r.tokens--
	return true
}

// Pool 并发工作池，支持限流、context 取消与指标统计。
type Pool struct {
	limiter *RateLimiter
	workers int
	jobs    chan func()
	wg      sync.WaitGroup
	done    atomic.Int64
	failed  atomic.Int64
}

func NewPool(workers int, limiter *RateLimiter) *Pool {
	p := &Pool{limiter: limiter, workers: workers, jobs: make(chan func(), workers)}
	for i := 0; i < workers; i++ {
		p.wg.Add(1)
		go func() {
			defer p.wg.Done()
			for job := range p.jobs {
				job()
			}
		}()
	}
	return p
}

// Submit 提交任务；若限流或 context 取消则返回错误。
func (p *Pool) Submit(ctx context.Context, job func()) error {
	if !p.limiter.Allow(time.Now()) {
		p.failed.Add(1)
		return ErrRateLimited
	}
	select {
	case p.jobs <- func() { job(); p.done.Add(1) }:
		return nil
	case <-ctx.Done():
		p.failed.Add(1)
		return ctx.Err()
	}
}

func (p *Pool) Close() { close(p.jobs); p.wg.Wait() }

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), time.Second)
	defer cancel()
	pool := NewPool(2, NewRateLimiter(3, 3))
	var ok, rejected int
	for i := 0; i < 10; i++ {
		if err := pool.Submit(ctx, func() { time.Sleep(10 * time.Millisecond) }); err != nil {
			rejected++
			fmt.Printf("task %d rejected: %v\n", i, err)
		} else {
			ok++
		}
	}
	pool.Close()
	fmt.Printf("submitted=%d rejected=%d done=%d failed=%d\n", ok, rejected, pool.done.Load(), pool.failed.Load())
}
