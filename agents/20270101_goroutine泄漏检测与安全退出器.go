package main

import (
	"context"
	"fmt"
	"log"
	"runtime"
	"sync"
	"time"
)

// Task 表示一个可能阻塞或泄漏的并发任务。
type Task func(ctx context.Context) error

// Supervisor 负责追踪 goroutine 数量并在退出时执行有界等待与安全关闭。
type Supervisor struct {
	ctx    context.Context
	cancel context.CancelFunc
	wg     sync.WaitGroup
}

// NewSupervisor 创建一个带取消能力的监控器。
func NewSupervisor() *Supervisor {
	ctx, cancel := context.WithCancel(context.Background())
	return &Supervisor{ctx: ctx, cancel: cancel}
}

// Go 启动一个受控 goroutine，并把错误通过 channel 回传。
func (s *Supervisor) Go(t Task) <-chan error {
	errc := make(chan error, 1)
	s.wg.Add(1)
	go func() {
		defer s.wg.Done()
		errc <- t(s.ctx)
	}()
	return errc
}

// Shutdown 取消所有任务并在超时内等待，超时则报告泄漏。
func (s *Supervisor) Shutdown(timeout time.Duration) error {
	s.cancel()
	done := make(chan struct{})
	go func() {
		s.wg.Wait()
		close(done)
	}()
	select {
	case <-done:
		return nil
	case <-time.After(timeout):
		return fmt.Errorf("goroutine leak detected: still running=%d", runtime.NumGoroutine())
	}
}

func main() {
	log.Printf("start goroutines=%d", runtime.NumGoroutine())
	sup := NewSupervisor()

	// 正常任务：响应取消后退出。
	sup.Go(func(ctx context.Context) error {
		select {
		case <-time.After(100 * time.Millisecond):
			return nil
		case <-ctx.Done():
			return ctx.Err()
		}
	})

	// 模拟泄漏任务：忽略 ctx，永不退出。
	sup.Go(func(ctx context.Context) error {
		select {} // 故意阻塞，用于演示泄漏检测
	})

	if err := sup.Shutdown(500 * time.Millisecond); err != nil {
		log.Printf("shutdown error: %v", err)
	} else {
		log.Printf("clean shutdown goroutines=%d", runtime.NumGoroutine())
	}
}
