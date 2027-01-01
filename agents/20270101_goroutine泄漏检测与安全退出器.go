package main

import (
	"context"
	"fmt"
	"runtime"
	"sync"
	"sync/atomic"
	"time"
)

// Task 表示一个可执行任务，返回错误用于错误传播。
type Task func(ctx context.Context) error

// LeakDetector 记录活跃 goroutine，用于泄漏检测与安全退出。
type LeakDetector struct {
	base     int
	active   atomic.Int64
	wg       sync.WaitGroup
	mu       sync.Mutex
	finished chan struct{}
}

// NewLeakDetector 创建检测器并记录基线 goroutine 数。
func NewLeakDetector() *LeakDetector {
	runtime.GC()
	return &LeakDetector{base: runtime.NumGoroutine(), finished: make(chan struct{})}
}

// Go 启动受控 goroutine，统一登记与清理。
func (d *LeakDetector) Go(task Task) {
	d.wg.Add(1)
	d.active.Add(1)
	go func() {
		defer func() {
			if r := recover(); r != nil {
				fmt.Printf("[panic] %v\n", r)
			}
			d.active.Add(-1)
			d.wg.Done()
		}()
		if err := task(context.Background()); err != nil {
			fmt.Printf("[error] %v\n", err)
		}
	}()
}

// Wait 等待所有受控 goroutine 退出，带超时保护。
func (d *LeakDetector) Wait(timeout time.Duration) bool {
	done := make(chan struct{})
	go func() {
		d.wg.Wait()
		close(done)
	}()
	select {
	case <-done:
		return true
	case <-time.After(timeout):
		return false
	}
}

// Report 输出泄漏报告：活跃计数与运行时 goroutine 差值。
func (d *LeakDetector) Report() {
	runtime.GC()
	time.Sleep(10 * time.Millisecond)
	cur := runtime.NumGoroutine()
	fmt.Printf("[report] active=%d baseline=%d current=%d delta=%d\n",
		d.active.Load(), d.base, cur, cur-d.base)
}

func main() {
	d := NewLeakDetector()
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()

	// 启动若干正常任务与一个可取消任务。
	for i := 0; i < 3; i++ {
		id := i
		d.Go(func(_ context.Context) error {
			time.Sleep(time.Duration(id+1) * 50 * time.Millisecond)
			return nil
		})
	}
	d.Go(func(_ context.Context) error {
		<-ctx.Done()
		return fmt.Errorf("worker canceled: %w", ctx.Err())
	})

	if !d.Wait(3 * time.Second) {
		fmt.Println("[warn] wait timeout, possible leak")
	}
	d.Report()
	fmt.Println("[exit] safe shutdown complete")
}
