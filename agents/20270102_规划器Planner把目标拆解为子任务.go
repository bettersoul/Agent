package main

import (
	"context"
	"fmt"
	"log/slog"
	"os"
	"strings"
	"sync"
	"time"
)

// Task 表示规划器拆解出的一个子任务。
type Task struct {
	ID       string
	Goal     string
	Depends  []string // 依赖的子任务 ID
	Duration time.Duration
}

// Planner 将目标拆解为子任务并显式并发执行，支持依赖与取消。
type Planner struct {
	log      *slog.Logger
	mu       sync.Mutex
	tasks    map[string]Task
	done     map[string]chan struct{}
	metrics  map[string]int
	onPlan   func(ctx context.Context, goal string) ([]Task, error)
}

// NewPlanner 创建规划器实例。
func NewPlanner(log *slog.Logger) *Planner {
	return &Planner{
		log:     log,
		tasks:   make(map[string]Task),
		done:    make(map[string]chan struct{}),
		metrics: map[string]int{"planned": 0, "completed": 0, "failed": 0},
	}
}

// Plan 调用拆解函数生成子任务并注册依赖关系图。
func (p *Planner) Plan(ctx context.Context, goal string) error {
	tasks, err := p.onPlan(ctx, goal)
	if err != nil {
		return fmt.Errorf("拆解目标失败: %w", err)
	}
	p.mu.Lock()
	defer p.mu.Unlock()
	for _, t := range tasks {
		if _, ok := p.tasks[t.ID]; ok {
			return fmt.Errorf("子任务 ID 重复: %s", t.ID)
		}
		p.tasks[t.ID] = t
		p.done[t.ID] = make(chan struct{})
	}
	p.metrics["planned"] = len(tasks)
	p.log.Info("目标已拆解", "goal", goal, "subtasks", len(tasks))
	return nil
}

// Execute 并发执行所有子任务，按依赖顺序等待，使用上下文控制取消。
func (p *Planner) Execute(ctx context.Context) error {
	var wg sync.WaitGroup
	errs := make(chan error, len(p.tasks))
	for _, t := range p.tasks {
		wg.Add(1)
		go func(t Task) {
			defer wg.Done()
			for _, dep := range t.Depends {
				ch, ok := p.done[dep]
				if !ok {
					errs <- fmt.Errorf("任务 %s 依赖不存在: %s", t.ID, dep)
					return
				}
				select {
				case <-ch:
				case <-ctx.Done():
					errs <- ctx.Err()
					return
				}
			}
			select {
			case <-time.After(t.Duration):
				close(p.done[t.ID])
				p.mu.Lock()
				p.metrics["completed"]++
				p.mu.Unlock()
				p.log.Info("子任务完成", "id", t.ID, "goal", t.Goal)
			case <-ctx.Done():
				errs <- ctx.Err()
			}
		}(t)
	}
	wg.Wait()
	close(errs)
	p.mu.Lock()
	defer p.mu.Unlock()
	for err := range errs {
		p.metrics["failed"]++
		return err
	}
	return nil
}

// Snapshot 返回可观测指标快照。
func (p *Planner) Snapshot() map[string]int {
	p.mu.Lock()
	defer p.mu.Unlock()
	out := make(map[string]int, len(p.metrics))
	for k, v := range p.metrics {
		out[k] = v
	}
	return out
}

func main() {
	log := slog.New(slog.NewJSONHandler(os.Stdout, nil))
	p := NewPlanner(log)
	p.onPlan = func(_ context.Context, goal string) ([]Task, error) {
		if strings.TrimSpace(goal) == "" {
			return nil, fmt.Errorf("目标为空")
		}
		return []Task{
			{ID: "t1", Goal: "分析需求", Duration: 10 * time.Millisecond},
			{ID: "t2", Goal: "设计架构", Depends: []string{"t1"}, Duration: 10 * time.Millisecond},
			{ID: "t3", Goal: "实现编码", Depends: []string{"t2"}, Duration: 10 * time.Millisecond},
		}, nil
	}
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	if err := p.Plan(ctx, "构建规划器"); err != nil {
		log.Error("规划失败", "err", err)
		os.Exit(1)
	}
	if err := p.Execute(ctx); err != nil {
		log.Error("执行失败", "err", err)
		os.Exit(1)
	}
	log.Info("规划执行完成", "metrics", p.Snapshot())
}
