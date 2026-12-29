package main

import (
	"container/heap"
	"context"
	"fmt"
	"log/slog"
	"os"
	"sync"
	"time"
)

// Task 表示一个待调度的 Agent 任务。
type Task struct {
	ID       string
	Priority int
	Run      func(ctx context.Context) error
}

// taskHeap 基于 container/heap 实现最大堆：优先级越高越先执行。
type taskHeap []*Task

func (h taskHeap) Len() int           { return len(h) }
func (h taskHeap) Less(i, j int) bool { return h[i].Priority > h[j].Priority }
func (h taskHeap) Swap(i, j int)      { h[i], h[j] = h[j], h[i] }
func (h *taskHeap) Push(x any)        { *h = append(*h, x.(*Task)) }
func (h *taskHeap) Pop() any {
	old := *h
	n := len(old)
	t := old[n-1]
	*h = old[:n-1]
	return t
}

// Scheduler 管理优先级队列与工作 goroutine 池。
type Scheduler struct {
	mu      sync.Mutex
	cond    *sync.Cond
	queue   taskHeap
	closed  bool
	wg      sync.WaitGroup
	metrics sync.Map // 任务状态计数
	done    int64
	failed  int64
}

// NewScheduler 创建一个调度器。
func NewScheduler() *Scheduler {
	s := &Scheduler{}
	s.cond = sync.NewCond(&s.mu)
	return s
}

// Submit 向队列提交任务，优先级高的任务会被优先取出。
func (s *Scheduler) Submit(t *Task) error {
	s.mu.Lock()
	if s.closed {
		s.mu.Unlock()
		return fmt.Errorf("scheduler closed")
	}
	heap.Push(&s.queue, t)
	s.mu.Unlock()
	s.cond.Signal()
	return nil
}

// Start 启动 n 个工作 goroutine 消费队列。
func (s *Scheduler) Start(ctx context.Context, n int) {
	for i := 0; i < n; i++ {
		s.wg.Add(1)
		go s.worker(ctx, i)
	}
}

func (s *Scheduler) worker(ctx context.Context, id int) {
	defer s.wg.Done()
	for {
		s.mu.Lock()
		for s.queue.Len() == 0 && !s.closed {
			s.cond.Wait()
		}
		if s.closed && s.queue.Len() == 0 {
			s.mu.Unlock()
			return
		}
		t := heap.Pop(&s.queue).(*Task)
		s.mu.Unlock()

		start := time.Now()
		err := runWithContext(ctx, t.Run)
		elapsed := time.Since(start)
		if err != nil {
			s.metrics.Store(t.ID, "failed")
			s.mu.Lock()
			s.failed++
			s.mu.Unlock()
			slog.Error("task failed", "id", t.ID, "priority", t.Priority, "worker", id, "err", err, "ms", elapsed.Milliseconds())
			continue
		}
		s.metrics.Store(t.ID, "done")
		s.mu.Lock()
		s.done++
		s.mu.Unlock()
		slog.Info("task done", "id", t.ID, "priority", t.Priority, "worker", id, "ms", elapsed.Milliseconds())
	}
}

// runWithContext 在 ctx 取消时中断任务执行。
func runWithContext(ctx context.Context, fn func(context.Context) error) error {
	if ctx.Err() != nil {
		return ctx.Err()
	}
	return fn(ctx)
}

// Close 关闭调度器并等待所有 worker 退出。
func (s *Scheduler) Close() {
	s.mu.Lock()
	s.closed = true
	s.mu.Unlock()
	s.cond.Broadcast()
	s.wg.Wait()
}

func main() {
	slog.SetDefault(slog.New(slog.NewTextHandler(os.Stdout, &slog.HandlerOptions{Level: slog.LevelInfo})))
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()

	s := NewScheduler()
	s.Start(ctx, 2)

	for i := 1; i <= 6; i++ {
		prio := i % 3
		id := fmt.Sprintf("task-%d", i)
		task := &Task{ID: id, Priority: prio, Run: func(ctx context.Context) error {
			time.Sleep(10 * time.Millisecond)
			if i == 4 {
				return fmt.Errorf("injected failure")
			}
			return nil
		}}
		if err := s.Submit(task); err != nil {
			slog.Error("submit failed", "id", id, "err", err)
		}
	}
	s.Close()
	slog.Info("all tasks processed", "done", s.done, "failed", s.failed)
}
