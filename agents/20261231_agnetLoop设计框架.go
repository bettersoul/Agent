package main

// Agent Loop 设计框架（2026-12-31）
// 结构：LLM 接口 -> 工具注册表 -> 循环控制（context 取消、并发、指标、结构化日志）
import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"os"
	"sync/atomic"
	"time"
)

// LLM 推理接口，返回下一步动作。
type LLM interface {
	Next(ctx context.Context, step int, history []string) (Action, error)
}

// Tool 工具接口。
type Tool interface {
	Name() string
	Run(ctx context.Context, input string) (string, error)
}

type Action struct {
	Tool  string
	Input string
	Done  bool
}

type Registry struct{ tools map[string]Tool }

func NewRegistry() *Registry { return &Registry{tools: map[string]Tool{}} }
func (r *Registry) Register(t Tool) {
	r.tools[t.Name()] = t
}
func (r *Registry) Get(name string) (Tool, bool) {
	t, ok := r.tools[name]
	return t, ok
}

type Metrics struct {
	Steps    atomic.Int64
	ToolCall atomic.Int64
	ErrCount atomic.Int64
}

type Loop struct {
	llm       LLM
	reg       *Registry
	maxSteps  int
	timeout   time.Duration
	log       *slog.Logger
	metrics   *Metrics
}

func NewLoop(llm LLM, reg *Registry, log *slog.Logger) *Loop {
	return &Loop{llm: llm, reg: reg, maxSteps: 8, timeout: 5 * time.Second, log: log, metrics: &Metrics{}}
}

// Run 执行 agent 循环，支持 context 取消与错误传播。
func (l *Loop) Run(ctx context.Context) error {
	ctx, cancel := context.WithTimeout(ctx, l.timeout)
	defer cancel()
	history := make([]string, 0, l.maxSteps)
	for step := 0; step < l.maxSteps; step++ {
		select {
		case <-ctx.Done():
			return ctx.Err()
		default:
		}
		l.metrics.Steps.Add(1)
		act, err := l.llm.Next(ctx, step, history)
		if err != nil {
			l.metrics.ErrCount.Add(1)
			return fmt.Errorf("step %d llm: %w", step, err)
		}
		if act.Done {
			l.log.Info("loop done", "step", step)
			return nil
		}
		tool, ok := l.reg.Get(act.Tool)
		if !ok {
			l.metrics.ErrCount.Add(1)
			return fmt.Errorf("step %d unknown tool %q", step, act.Tool)
		}
		out, err := tool.Run(ctx, act.Input)
		l.metrics.ToolCall.Add(1)
		if err != nil {
			l.metrics.ErrCount.Add(1)
			history = append(history, fmt.Sprintf("%s: error %v", act.Tool, err))
			l.log.Warn("tool failed", "tool", act.Tool, "err", err)
			continue
		}
		history = append(history, fmt.Sprintf("%s: %s", act.Tool, out))
		l.log.Info("tool result", "tool", act.Tool, "steps", l.metrics.Steps.Load())
	}
	return errors.New("max steps exceeded")
}

type echoTool struct{}

func (echoTool) Name() string                                { return "echo" }
func (e echoTool) Run(_ context.Context, in string) (string, error) { return "echo:" + in, nil }

// fakeLLM 模拟一个两步后结束的决策器。
type fakeLLM struct{}

func (fakeLLM) Next(_ context.Context, step int, h []string) (Action, error) {
	if step == 0 {
		return Action{Tool: "echo", Input: "hello"}, nil
	}
	return Action{Done: true}, nil
}

func main() {
	log := slog.New(slog.NewJSONHandler(os.Stdout, &slog.HandlerOptions{Level: slog.LevelInfo}))
	reg := NewRegistry()
	reg.Register(echoTool{})
	loop := NewLoop(fakeLLM{}, reg, log)
	if err := loop.Run(context.Background()); err != nil {
		log.Error("loop failed", "err", err)
		os.Exit(1)
	}
	log.Info("metrics", "steps", loop.metrics.Steps.Load(), "tools", loop.metrics.ToolCall.Load())
}
