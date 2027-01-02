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

// Step 记录 ReAct 循环的完整推理轨迹，便于可观测性与回放。
type Step struct {
	Thought string
	Action  string
	Args    string
	Observe string
}

// Tool 是可调用的外部能力，返回观测文本或错误。
type Tool interface {
	Name() string
	Run(ctx context.Context, args string) (string, error)
}

// Agent 持有工具表与最大步数，Run 执行 Thought-Action-Observation 循环。
type Agent struct {
	Tools   map[string]Tool
	MaxStep int
	Log     *slog.Logger
	mu      sync.Mutex
	steps   int
}

// Register 注册工具，重复名称直接覆盖，保证接口简单。
func (a *Agent) Register(t Tool) {
	a.mu.Lock()
	defer a.mu.Unlock()
	if a.Tools == nil {
		a.Tools = map[string]Tool{}
	}
	a.Tools[t.Name()] = t
}

// Run 通过 channel 接收问题，逐轮调用 LLM 生成动作并派发工具，直至输出最终答案。
func (a *Agent) Run(ctx context.Context, question string, llm func(context.Context, string, []Step) (string, error)) (string, error) {
	history := make([]Step, 0, a.MaxStep)
	for i := 0; i < a.MaxStep; i++ {
		if err := ctx.Err(); err != nil {
			return "", fmt.Errorf("agent canceled at step %d: %w", i, err)
		}
		raw, err := llm(ctx, question, history)
		if err != nil {
			return "", fmt.Errorf("llm error: %w", err)
		}
		step := parseAction(raw)
		if step.Action == "" {
			a.Log.Info("final answer", "step", i, "answer", step.Thought)
			return step.Thought, nil
		}
		t, ok := a.Tools[step.Action]
		if !ok {
			return "", fmt.Errorf("unknown tool %q", step.Action)
		}
		obs, err := t.Run(ctx, step.Args)
		if err != nil {
			obs = "ERROR: " + err.Error()
		}
		step.Observe = obs
		history = append(history, step)
		a.Log.Info("react step", "step", i, "action", step.Action, "args", step.Args)
	}
	return "", fmt.Errorf("exceeded max steps %d", a.MaxStep)
}

// parseAction 解析 "Thought: ... Action: tool(args)" 形式，无 Action 即为最终答案。
func parseAction(s string) Step {
	st := Step{Thought: s}
	if i := strings.Index(s, "Action:"); i >= 0 {
		st.Thought = strings.TrimSpace(s[:i])
		act := strings.TrimSpace(s[i+7:])
		if j := strings.Index(act, "("); j >= 0 {
			st.Action = act[:j]
			st.Args = strings.Trim(act[j:], "()")
		}
	}
	return st
}

type echoTool struct{}

func (echoTool) Name() string                                         { return "echo" }
func (echoTool) Run(_ context.Context, a string) (string, error) { return "echo:" + a, nil }

func main() {
	log := slog.New(slog.NewTextHandler(os.Stdout, nil))
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	ag := &Agent{MaxStep: 4, Log: log}
	ag.Register(echoTool{})
	fakeLLM := func(_ context.Context, q string, h []Step) (string, error) {
		if len(h) == 0 {
			return "Thought: need echo Action: echo(" + q + ")", nil
		}
		return "Thought: done -> " + h[len(h)-1].Observe, nil
	}
	ans, err := ag.Run(ctx, "hello", fakeLLM)
	if err != nil {
		log.Error("run failed", "err", err)
		os.Exit(1)
	}
	fmt.Println("ANSWER:", ans)
}
