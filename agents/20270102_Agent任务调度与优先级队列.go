package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"sync"
	"time"
)

// Task 表示一个带优先级的任务；Priority 越大越先执行，Seq 用于稳定 FIFO。
type Task struct {
	ID       string `json:"id"`
	Priority int    `json:"priority"`
	Seq      int64  `json:"seq"`
	Work     func(context.Context) error
}

// Scheduler 基于优先级队列调度任务，显式并发控制与错误传播。
type Scheduler struct {
	mu       sync.Mutex
	queue    []*Task
	seq      int64
	wg       sync.WaitGroup
	ctx      context.Context
	cancel   context.CancelFunc
	metrics  Metrics
	closed   bool
}

// Metrics 记录调度指标，便于可观测性。
type Metrics struct {
	Submitted  int64 `json:"submitted"`
	Executed   int64 `json:"executed"`
	Failed     int64 `json:"failed"`
	Dropped    int64 `json:"dropped"`
}

// NewScheduler 创建调度器并启动固定数量的工作协程。
func NewScheduler(workers int) *Scheduler {
	ctx, cancel := context.WithCancel(context.Background())
	s := &Scheduler{ctx: ctx, cancel: cancel}
	for i := 0; i < workers; i++ {
		s.wg.Add(1)
		go s.worker(i)
	}
	return s
}

// Submit 将任务加入优先级队列；关闭后返回错误。
func (s *Scheduler) Submit(id string, priority int, work func(context.Context) error) error {
	s.mu.Lock()
	defer s.mu.Unlock()
	if s.closed {
		return errors.New("scheduler closed")
	}
	s.seq++
	s.queue = append(s.queue, &Task{ID: id, Priority: priority, Seq: s.seq, Work: work})
	s.metrics.Submitted++
	// 简单插入排序维护最大优先堆序，任务量小场景足够。
	for i := len(s.queue) - 1; i > 0; i-- {
		if s.before(s.queue[i], s.queue[i-1]) {
			s.queue[i], s.queue[i-1] = s.queue[i-1], s.queue[i]
		} else {
			break
		}
	}
	return nil
}

// before 优先级高先出，同优先级按 Seq 升序。
func (s *Scheduler) before(a, b *Task) bool {
	if a.Priority != b.Priority {
		return a.Priority > b.Priority
	}
	return a.Seq < b.Seq
}

// pop 取出最高优先级任务；队列为空返回 nil。
func (s *Scheduler) pop() *Task {
	if len(s.queue) == 0 {
		return nil
	}
	t := s.queue[0]
	s.queue = s.queue[1:]
	return t
}

// worker 循环取任务并执行，错误通过日志与指标传播。
func (s *Scheduler) worker(id int) {
	defer s.wg.Done()
	for {
		s.mu.Lock()
		t := s.pop()
		s.mu.Unlock()
		if t == nil {
			select {
			case <-s.ctx.Done():
				return
			case <-time.After(5 * time.Millisecond):
				continue
			}
		}
		err := t.Work(s.ctx)
		s.mu.Lock()
		s.metrics.Executed++
		if err != nil {
			s.metrics.Failed++
			s.mu.Unlock()
			fmt.Printf("worker=%d task=%s error=%v\n", id, t.ID, err)
			continue
		}
		s.mu.Unlock()
		fmt.Printf("worker=%d task=%s priority=%d done\n", id, t.ID, t.Priority)
	}
}

// Close 取消上下文并等待所有工作协程退出，返回结构化指标。
func (s *Scheduler) Close() Metrics {
	s.mu.Lock()
	s.closed = true
	s.mu.Unlock()
	s.cancel()
	s.wg.Wait()
	s.mu.Lock()
	m := s.metrics
	s.mu.Unlock()
	return m
}

func main() {
	s := NewScheduler(2)
	tasks := []struct {
		id  string
		pri int
		err error
	}{
		{"low", 1, nil},
		{"high", 9, nil},
		{"mid", 5, errors.New("boom")},
	}
	for _, t := range tasks {
		t := t
		if err := s.Submit(t.id, t.pri, func(ctx context.Context) error {
			select {
			case <-ctx.Done():
				return ctx.Err()
			case <-time.After(20 * time.Millisecond):
				return t.err
			}
		}); err != nil {
			fmt.Println("submit failed:", err)
		}
	}
	m := s.Close()
	_ = json.NewEncoder(os.Stdout).Encode(m)
}
