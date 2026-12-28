package main

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"os"
	"sync/atomic"
	"time"
)

// State 表示工作流状态机的状态。
type State string

const (
	StateInit    State = "init"
	StatePlan    State = "plan"
	StateExecute State = "execute"
	StateReview  State = "review"
	StateDone    State = "done"
	StateFailed  State = "failed"
)

// Step 是状态机的一个处理步骤。
type Step func(ctx context.Context, wf *Workflow) (State, error)

// Workflow 是基于状态机的 Agent 工作流。
type Workflow struct {
	state    State
	steps    map[State]Step
	metrics  atomic.Int64
	log      *slog.Logger
}

// NewWorkflow 创建状态机工作流并注册转换步骤。
func NewWorkflow(log *slog.Logger, steps map[State]Step) *Workflow {
	return &Workflow{state: StateInit, steps: steps, log: log}
}

// Run 驱动状态机直至终态，支持 context 取消。
func (w *Workflow) Run(ctx context.Context) error {
	for {
		select {
		case <-ctx.Done():
			return ctx.Err()
		default:
		}
		w.metrics.Add(1)
		w.log.Info("state transition", "state", w.state)
		if w.state == StateDone {
			return nil
		}
		if w.state == StateFailed {
			return errors.New("workflow failed")
		}
		step, ok := w.steps[w.state]
		if !ok {
			return fmt.Errorf("no step registered for state %s", w.state)
		}
		next, err := step(ctx, w)
		if err != nil {
			w.state = StateFailed
			return fmt.Errorf("step %s failed: %w", w.state, err)
		}
		w.state = next
	}
}

// Metrics 返回状态转换次数。
func (w *Workflow) Metrics() int64 { return w.metrics.Load() }

// main 演示一个最小的计划-执行-评审状态机。
func main() {
	log := slog.New(slog.NewJSONHandler(os.Stdout, &slog.HandlerOptions{Level: slog.LevelInfo}))
	steps := map[State]Step{
		StateInit: func(_ context.Context, _ *Workflow) (State, error) {
			time.Sleep(10 * time.Millisecond)
			return StatePlan, nil
		},
		StatePlan: func(_ context.Context, _ *Workflow) (State, error) {
			time.Sleep(10 * time.Millisecond)
			return StateExecute, nil
		},
		StateExecute: func(_ context.Context, _ *Workflow) (State, error) {
			time.Sleep(10 * time.Millisecond)
			return StateReview, nil
		},
		StateReview: func(_ context.Context, _ *Workflow) (State, error) {
			time.Sleep(10 * time.Millisecond)
			return StateDone, nil
		},
	}
	wf := NewWorkflow(log, steps)
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	if err := wf.Run(ctx); err != nil {
		log.Error("workflow run failed", "err", err)
		os.Exit(1)
	}
	log.Info("workflow completed", "transitions", wf.Metrics())
}
