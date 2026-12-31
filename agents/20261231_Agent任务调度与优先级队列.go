// 2026-12-31 Agent 任务调度与优先级队列：最小可运行实现
package main

import (
	"container/heap"
	"context"
	"fmt"
	"sync"
	"time"
)

// Task 表示一个待调度的 Agent 任务
type Task struct {
	ID       int
	Priority int // 数值越大优先级越高
	Cost     time.Duration
}

// taskHeap 基于 container/heap 实现的最大堆（按 Priority 降序）
type taskHeap []*Task

func (h taskHeap) Len() int            { return len(h) }
func (h taskHeap) Less(i, j int) bool  { return h[i].Priority > h[j].Priority }
func (h taskHeap) Swap(i, j int)       { h[i], h[j] = h[j], h[i] }
func (h *taskHeap) Push(x interface{}) { *h = append(*h, x.(*Task)) }
func (h *taskHeap) Pop() interface{} {
	old := *h
	n := len(old)
	t := old[n-1]
	*h = old[:n-1]
	return t
}

// Scheduler 管理优先级队列与并发消费
type Scheduler struct {
	mu    sync.Mutex
	hp    taskHeap
	cond  *sync.Cond
	done  chan int
	stats int64
}

// NewScheduler 创建调度器
func NewScheduler() *Scheduler {
	s := &Scheduler{done: make(chan int, 64)}
	s.cond = sync.NewCond(&s.mu)
	return s
}

// Push 入队任务，通知等待的消费者
func (s *Scheduler) Push(t *Task) {
	s.mu.Lock()
	heap.Push(&s.hp, t)
	s.mu.Unlock()
	s.cond.Signal()
}

// Pop 阻塞取最高优先级任务，ctx 取消时返回 (nil, false)
func (s *Scheduler) Pop(ctx context.Context) (*Task, bool) {
	// 用 goroutine 监听 ctx，避免 cond.Wait 不可中断
	go func() {
		<-ctx.Done()
		s.cond.Broadcast()
	}()
	s.mu.Lock()
	defer s.mu.Unlock()
	for s.hp.Len() == 0 {
		if ctx.Err() != nil {
			return nil, false
		}
		s.cond.Wait()
	}
	if ctx.Err() != nil {
		return nil, false
	}
	return heap.Pop(&s.hp).(*Task), true
}

// Run 启动固定数量 worker 消费任务
func (s *Scheduler) Run(ctx context.Context, workers int) {
	var wg sync.WaitGroup
	for i := 0; i < workers; i++ {
		wg.Add(1)
		go func(id int) {
			defer wg.Done()
			for {
				t, ok := s.Pop(ctx)
				if !ok {
					return
				}
				select {
				case <-time.After(t.Cost):
					s.done <- t.ID
					fmt.Printf("worker=%d done task=%d prio=%d\n", id, t.ID, t.Priority)
				case <-ctx.Done():
					return
				}
			}
		}(i)
	}
	wg.Wait()
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 200*time.Millisecond)
	defer cancel()
	s := NewScheduler()
	for i := 1; i <= 8; i++ {
		s.Push(&Task{ID: i, Priority: i % 3 * 10, Cost: 5 * time.Millisecond})
	}
	s.Run(ctx, 2)
	close(s.done)
	for id := range s.done {
		fmt.Println("completed:", id)
	}
}
