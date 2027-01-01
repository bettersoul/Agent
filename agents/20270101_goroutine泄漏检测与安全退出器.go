package main

import (
	"context"
	"fmt"
	"os"
	"sync"
	"sync/atomic"
	"time"
)

// Supervisor 统计并等待所有受管理的 goroutine 退出，用于检测泄漏与安全退出。
type Supervisor struct {
	wg       sync.WaitGroup
	active   int64
	leaked   int64
	stopOnce sync.Once
}

// Go 启动一个受管理的 goroutine，fn 内应响应 ctx 取消。
func (s *Supervisor) Go(ctx context.Context, name string, fn func(context.Context) error) {
	atomic.AddInt64(&s.active, 1)
	s.wg.Add(1)
	go func() {
		defer func() {
			atomic.AddInt64(&s.active, -1)
			s.wg.Done()
		}()
		if err := fn(ctx); err != nil {
			fmt.Fprintf(os.Stderr, "[supervisor] goroutine %s 退出错误: %v\n", name, err)
		}
	}()
}

// Wait 在超时内等待全部 goroutine 退出；超时则视为泄漏并返回错误。
func (s *Supervisor) Wait(ctx context.Context, timeout time.Duration) error {
	done := make(chan struct{})
	go func() {
		s.wg.Wait()
		close(done)
	}()
	timer := time.NewTimer(timeout)
	defer timer.Stop()
	select {
	case <-done:
		return nil
	case <-timer.C:
		leaked := atomic.LoadInt64(&s.active)
		atomic.StoreInt64(&s.leaked, leaked)
		return fmt.Errorf("检测到 %d 个 goroutine 泄漏(超时 %v)", leaked, timeout)
	case <-ctx.Done():
		return ctx.Err()
	}
}

// Shutdown 幂等地触发停止信号，等待退出并汇总泄漏数。
func (s *Supervisor) Shutdown(ctx context.Context, timeout time.Duration) error {
	s.stopOnce.Do(func() {})
	err := s.Wait(ctx, timeout)
	fmt.Printf("[supervisor] 退出汇总: active=%d leaked=%d err=%v\n",
		atomic.LoadInt64(&s.active), atomic.LoadInt64(&s.leaked), err)
	return err
}

func main() {
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	sup := &Supervisor{}
	// 正常工作协程：监听 ctx 并安全退出。
	sup.Go(ctx, "worker-ok", func(ctx context.Context) error {
		select {
		case <-ctx.Done():
			return nil
		case <-time.After(50 * time.Millisecond):
			return nil
		}
	})
	// 故意泄漏的协程：不响应 ctx，也不返回，用于演示检测。
	sup.Go(ctx, "worker-leak", func(ctx context.Context) error {
		block := make(chan struct{})
		<-block
		return nil
	})
	time.Sleep(20 * time.Millisecond)
	cancel()
	if err := sup.Shutdown(context.Background(), 200*time.Millisecond); err != nil {
		fmt.Fprintf(os.Stderr, "[main] 退出时发现泄漏: %v\n", err)
		os.Exit(1)
	}
}
