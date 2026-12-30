package main

import (
	"context"
	"fmt"
	"log"
	"os"
	"runtime"
	"sync"
	"time"
)

// Stopper 定义可安全退出的任务接口
type Stopper interface {
	Run(ctx context.Context) error
}

// LeakDetector 记录基线 goroutine 数量并检测泄漏
type LeakDetector struct {
	baseline int
	mu       sync.Mutex
}

// NewLeakDetector 在启动任务前记录基线
func NewLeakDetector() *LeakDetector {
	return &LeakDetector{baseline: runtime.NumGoroutine()}
}

// Check 等待后输出 goroutine 数量变化，若增长则警告泄漏
func (d *LeakDetector) Check(timeout time.Duration) {
	time.Sleep(timeout)
	current := runtime.NumGoroutine()
	d.mu.Lock()
	defer d.mu.Unlock()
	if current > d.baseline {
		log.Printf("LEAK WARNING: goroutines %d -> %d", d.baseline, current)
	} else {
		log.Printf("OK: goroutines %d -> %d", d.baseline, current)
	}
}

// Worker 模拟一个可取消的后台任务
type Worker struct {
	name string
	wg   *sync.WaitGroup
}

// Run 在 ctx 取消时退出，保证不泄漏
func (w *Worker) Run(ctx context.Context) error {
	defer w.wg.Done()
	ticker := time.NewTicker(50 * time.Millisecond)
	defer ticker.Stop()
	for {
		select {
		case <-ctx.Done():
			log.Printf("worker %s stopped: %v", w.name, ctx.Err())
			return ctx.Err()
		case <-ticker.C:
			log.Printf("worker %s tick", w.name)
		}
	}
}

// SafeShutdown 启动任务并在超时或信号后安全退出
func SafeShutdown(workers []Stopper, timeout time.Duration) error {
	ctx, cancel := context.WithTimeout(context.Background(), timeout)
	defer cancel()
	var wg sync.WaitGroup
	errCh := make(chan error, len(workers))
	for _, w := range workers {
		wg.Add(1)
		go func(s Stopper) {
			if err := s.Run(ctx); err != nil {
				errCh <- err
			}
		}(w)
	}
	wg.Wait()
	close(errCh)
	for err := range errCh {
		if err != nil {
			return err
		}
	}
	return nil
}

func main() {
	det := NewLeakDetector()
	var wg sync.WaitGroup
	workers := []Stopper{
		&Worker{name: "w1", wg: &wg},
		&Worker{name: "w2", wg: &wg},
	}
	// 预先 Add 以匹配 Worker 的 Done
	wg.Add(len(workers))
	log.Println("starting workers")
	if err := SafeShutdown(workers, 200*time.Millisecond); err != nil {
		log.Printf("shutdown error: %v", err)
	}
	det.Check(100 * time.Millisecond)
	log.Println("program exited cleanly")
	if err := os.Stdout.Sync(); err != nil {
		fmt.Fprintln(os.Stderr, err)
	}
}
