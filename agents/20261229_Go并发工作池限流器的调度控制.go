package main

import (
	"context"
	"fmt"
	"log/slog"
	"os"
	"sync"
	"sync/atomic"
	"time"
)

// Task 表示一个待执行的作业，返回错误以便向上传播。
type Task func(ctx context.Context) error

// Pool 是带并发上限与速率限制的工作池。
type Pool struct {
	workers int
	rate    time.Duration // 每个任务启动的最小间隔
	tasks   chan Task
	ctx     context.Context
	cancel  context.CancelFunc
	wg      sync.WaitGroup
	done    atomic.Int64
	failed  atomic.Int64
}

// NewPool 构造工作池，workers 为并发上限，rate 为启动间隔。
func NewPool(parent context.Context, workers int, rate time.Duration) *Pool {
	ctx, cancel := context.WithCancel(parent)
	p := &Pool{workers: workers, rate: rate, tasks: make(chan Task, workers*2), ctx: ctx, cancel: cancel}
	p.wg.Add(workers)
	for i := 0; i < workers; i++ {
		go p.worker(i)
	}
	return p
}

// worker 从任务队列取任务，并通过 ticker 实现全局限流调度。
func (p *Pool) worker(id int) {
	defer p.wg.Done()
	for task := range p.tasks {
		select {
		case <-p.ctx.Done():
			return
		default:
		}
		if err := task(p.ctx); err != nil {
			p.failed.Add(1)
			slog.Warn("task failed", "worker", id, "err", err)
		} else {
			p.done.Add(1)
		}
	}
}

// Submit 提交任务，遵守限流间隔；ctx 取消时返回错误。
func (p *Pool) Submit(ctx context.Context, task Task) error {
	if p.rate > 0 {
		select {
		case <-time.After(p.rate):
		case <-ctx.Done():
			return ctx.Err()
		case <-p.ctx.Done():
			return p.ctx.Err()
		}
	}
	select {
	case p.tasks <- task:
		return nil
	case <-ctx.Done():
		return ctx.Err()
	case <-p.ctx.Done():
		return p.ctx.Err()
	}
}

// Shutdown 关闭任务队列并等待所有 worker 退出。
func (p *Pool) Shutdown() {
	close(p.tasks)
	p.wg.Wait()
	p.cancel()
}

func main() {
	slog.SetDefault(slog.New(slog.NewTextHandler(os.Stdout, &slog.HandlerOptions{Level: slog.LevelInfo})))
	ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
	defer cancel()

	pool := NewPool(ctx, 3, 50*time.Millisecond)
	for i := 0; i < 10; i++ {
		i := i
		if err := pool.Submit(ctx, func(ctx context.Context) error {
			time.Sleep(20 * time.Millisecond)
			if i == 7 {
				return fmt.Errorf("simulated failure on task %d", i)
			}
			return nil
		}); err != nil {
			slog.Error("submit failed", "task", i, "err", err)
		}
	}
	pool.Shutdown()
	slog.Info("pool finished", "done", pool.done.Load(), "failed", pool.failed.Load())
}
