package main

import (
	"context"
	"fmt"
	"sync"
	"sync/atomic"
	"time"
)

// Metrics 记录缓存的命中与未命中计数，使用原子操作保证并发安全。
type Metrics struct {
	hits, misses atomic.Int64
	mu           sync.Mutex
	lastReport   time.Time
}

// Hit 记录一次命中。
func (m *Metrics) Hit() { m.hits.Add(1) }

// Miss 记录一次未命中。
func (m *Metrics) Miss() { m.misses.Add(1) }

// Snapshot 返回当前命中、未命中与命中率快照。
func (m *Metrics) Snapshot() (hits, misses int64, rate float64) {
	hits, misses = m.hits.Load(), m.misses.Load()
	if total := hits + misses; total > 0 {
		rate = float64(hits) / float64(total)
	}
	return
}

// Reporter 周期性输出命中率指标，支持 context 取消与优雅退出。
type Reporter struct {
	m       *Metrics
	interval time.Duration
}

// Run 启动周期上报，直到 ctx 结束；返回时已清理资源。
func (r *Reporter) Run(ctx context.Context) error {
	ticker := time.NewTicker(r.interval)
	defer ticker.Stop()
	for {
		select {
		case <-ctx.Done():
			return ctx.Err()
		case <-ticker.C:
			h, ms, rate := r.m.Snapshot()
			fmt.Printf("cache stats: hits=%d misses=%d hit_rate=%.2f%%\n", h, ms, rate*100)
		}
	}
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 3500*time.Millisecond)
	defer cancel()
	m := &Metrics{}
	rep := &Reporter{m: m, interval: time.Second}
	done := make(chan error, 1)
	go func() { done <- rep.Run(ctx) }()
	// 模拟并发访问缓存的命中与未命中
	var wg sync.WaitGroup
	for i := 0; i < 10; i++ {
		wg.Add(1)
		go func(i int) {
			defer wg.Done()
			for j := 0; j < 100; j++ {
				if (i+j)%3 == 0 {
					m.Miss()
				} else {
					m.Hit()
				}
				time.Sleep(time.Millisecond)
			}
		}(i)
	}
	wg.Wait()
	if err := <-done; err != nil && err != context.DeadlineExceeded {
		fmt.Println("reporter error:", err)
	}
	h, ms, rate := m.Snapshot()
	fmt.Printf("final: hits=%d misses=%d hit_rate=%.2f%%\n", h, ms, rate*100)
}
