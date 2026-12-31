package main

import (
	"context"
	"fmt"
	"log"
	"os"
	"os/signal"
	"sync"
	"syscall"
	"time"
)

// Task 表示一个待调度的 Agent 任务。
type Task struct {
	ID       string
	Priority int
	Run      func(ctx context.Context) error
}

// Dispatcher 基于优先级通道调度任务，保证显式并发与优雅退出。
type Dispatcher struct {
	queues  map[int]chan Task
	levels  []int
	workers int
	wg      sync.WaitGroup
	done    chan struct{}
}

// NewDispatcher 创建调度器，按优先级从高到低消费任务。
func NewDispatcher(workers int, levels ...int) *Dispatcher {
	d := &Dispatcher{queues: map[int]chan Task{}, levels: levels, workers: workers, done: make(chan struct{})}
	for _, l := range levels {
		d.queues[l] = make(chan Task, 128)
	}
	return d
}

// Submit 将任务投递到对应优先级队列，队列满时阻塞直至可写入或上下文取消。
func (d *Dispatcher) Submit(ctx context.Context, t Task) error {
	ch, ok := d.queues[t.Priority]
	if !ok {
		return fmt.Errorf("unknown priority %d for task %s", t.Priority, t.ID)
	}
	select {
	case ch <- t:
		return nil
	case <-ctx.Done():
		return fmt.Errorf("submit task %s: %w", t.ID, ctx.Err())
	case <-d.done:
		return fmt.Errorf("submit task %s: dispatcher closed", t.ID)
	}
}

// Start 启动固定数量的 worker，按优先级轮询消费队列。
func (d *Dispatcher) Start(ctx context.Context) {
	for i := 0; i < d.workers; i++ {
		d.wg.Add(1)
		go func(id int) {
			defer d.wg.Done()
			for {
				var task Task
				select {
				case <-ctx.Done():
					return
				case <-d.done:
					return
				default:
				}
				// 优先级从高到低非阻塞探测，避免低优先级饿死高优先级。
				selectTask := false
				for _, l := range d.levels {
					select {
					case task = <-d.queues[l]:
						selectTask = true
					default:
					}
					if selectTask {
						break
					}
				}
				if !selectTask {
					time.Sleep(5 * time.Millisecond)
					continue
				}
				if err := task.Run(ctx); err != nil {
					log.Printf("worker=%d task=%s priority=%d err=%v", id, task.ID, task.Priority, err)
				} else {
					log.Printf("worker=%d task=%s priority=%d ok", id, task.ID, task.Priority)
				}
			}
		}(i)
	}
}

// Shutdown 关闭调度器并等待所有 worker 退出。
func (d *Dispatcher) Shutdown() {
	close(d.done)
	d.wg.Wait()
}

func main() {
	ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer stop()

	d := NewDispatcher(2, 10, 5, 1)
	d.Start(ctx)

	var submitted sync.WaitGroup
	for i := 0; i < 12; i++ {
		submitted.Add(1)
		go func(i int) {
			defer submitted.Done()
			prio := []int{10, 5, 1}[i%3]
			t := Task{
				ID:       fmt.Sprintf("task-%02d", i),
				Priority: prio,
				Run: func(c context.Context) error {
					select {
					case <-time.After(50 * time.Millisecond):
						return nil
					case <-c.Done():
						return c.Err()
					}
				},
			}
			if err := d.Submit(ctx, t); err != nil {
				log.Printf("submit failed: %v", err)
			}
		}(i)
	}
	submitted.Wait()
	time.Sleep(300 * time.Millisecond)
	d.Shutdown()
	fmt.Fprintln(os.Stdout, "dispatcher stopped")
}
