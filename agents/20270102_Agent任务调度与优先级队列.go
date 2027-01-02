package main

import (
	"container/heap"
	"context"
	"errors"
	"fmt"
	"log/slog"
	"os"
	"sync"
	"sync/atomic"
	"time"
)

type Task struct {
	ID       int64
	Priority int
	Run      func(ctx context.Context) error
}

type taskHeap []Task

func (h taskHeap) Len() int { return len(h) }
func (h taskHeap) Less(i, j int) bool {
	if h[i].Priority == h[j].Priority {
		return h[i].ID < h[j].ID
	}
	return h[i].Priority > h[j].Priority
}
func (h taskHeap) Swap(i, j int)       { h[i], h[j] = h[j], h[i] }
func (h *taskHeap) Push(x any)         { *h = append(*h, x.(Task)) }
func (h *taskHeap) Pop() any {
	old := *h
	n := len(old)
	item := old[n-1]
	*h = old[:n-1]
	return item
}

type Scheduler struct {
	mu      sync.Mutex
	cond    *sync.Cond
	queue   taskHeap
	closed  bool
	workers int
	seq     atomic.Int64
	done    atomic.Int64
	failed  atomic.Int64
}

func New(workers int) *Scheduler {
	s := &Scheduler{workers: workers}
	s.cond = sync.NewCond(&s.mu)
	return s
}

func (s *Scheduler) Submit(p int, fn func(context.Context) error) int64 {
	id := s.seq.Add(1)
	s.mu.Lock()
	s.queue = append(s.queue, Task{ID: id, Priority: p, Run: fn})
	heap.Init(&s.queue)
	s.cond.Signal()
	s.mu.Unlock()
	return id
}

func (s *Scheduler) pop(ctx context.Context) (Task, bool) {
	s.mu.Lock()
	defer s.mu.Unlock()
	for len(s.queue) == 0 && !s.closed {
		if ctx.Err() != nil {
			return Task{}, false
		}
		s.cond.Wait()
	}
	if s.closed && len(s.queue) == 0 {
		return Task{}, false
	}
	if ctx.Err() != nil {
		return Task{}, false
	}
	return heap.Pop(&s.queue).(Task), true
}

func (s *Scheduler) Close() {
	s.mu.Lock()
	s.closed = true
	s.cond.Broadcast()
	s.mu.Unlock()
}

func (s *Scheduler) Run(ctx context.Context) {
	var wg sync.WaitGroup
	for i := 0; i < s.workers; i++ {
		wg.Add(1)
		go func(w int) {
			defer wg.Done()
			for {
				t, ok := s.pop(ctx)
				if !ok {
					return
				}
				if err := t.Run(ctx); err != nil {
					s.failed.Add(1)
					slog.Error("task failed", "worker", w, "id", t.ID, "err", err)
				} else {
					s.done.Add(1)
				}
			}
		}(i)
	}
	wg.Wait()
}

func main() {
	slog.SetDefault(slog.New(slog.NewTextHandler(os.Stdout, nil)))
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()

	s := New(3)
	for i := 0; i < 12; i++ {
		n := i
		prio := n % 4
		s.Submit(prio, func(c context.Context) error {
			if n == 5 {
				return errors.New("boom")
			}
			time.Sleep(10 * time.Millisecond)
			fmt.Fprintf(os.Stdout, "task=%d prio=%d done\n", n, prio)
			return nil
		})
	}
	s.Close()
	s.Run(ctx)
	slog.Info("scheduler finished", "done", s.done.Load(), "failed", s.failed.Load())
}
