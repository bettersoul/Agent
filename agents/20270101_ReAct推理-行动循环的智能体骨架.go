package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"os"
	"time"
)

// Step 表示一次 ReAct 迭代的输出：思考或行动。
type Step struct {
	Thought string
	Action  string
	Input   string
}

// Tool 是可被智能体调用的动作。
type Tool func(ctx context.Context, input string) (string, error)

// Agent 是 ReAct 循环骨架：Thought -> Action -> Observation。
type Agent struct {
	Tools    map[string]Tool
	MaxSteps int
	Log      *log.Logger
}

// newAgent 构造带默认工具集的智能体。
func newAgent(maxSteps int) *Agent {
	return &Agent{
		Tools: map[string]Tool{
			"echo": func(ctx context.Context, in string) (string, error) {
				select {
				case <-ctx.Done():
					return "", ctx.Err()
				default:
					return "echo:" + in, nil
				}
			},
		},
		MaxSteps: maxSteps,
		Log:      log.New(os.Stdout, "[agent] ", log.LstdFlags|log.Lmicroseconds),
	}
}

// Run 驱动推理-行动循环，thinking 提供下一步决策。
func (a *Agent) Run(ctx context.Context, question string, thinking func(ctx context.Context, history []Step) (Step, error)) (string, error) {
	var history []Step
	for i := 0; i < a.MaxSteps; i++ {
		select {
		case <-ctx.Done():
			return "", ctx.Err()
		default:
		}
		step, err := thinking(ctx, history)
		if err != nil {
			return "", fmt.Errorf("第 %d 步决策失败: %w", i, err)
		}
		a.Log.Printf("step=%d thought=%q action=%q", i, step.Thought, step.Action)
		if step.Action == "" { // 无动作即终止，Thought 为最终答案
			return step.Thought, nil
		}
		tool, ok := a.Tools[step.Action]
		if !ok {
			return "", fmt.Errorf("未知工具: %s", step.Action)
		}
		obs, err := tool(ctx, step.Input)
		if err != nil {
			return "", fmt.Errorf("工具 %s 执行失败: %w", step.Action, err)
		}
		history = append(history, Step{Thought: step.Thought, Action: step.Action, Input: step.Input + " => " + obs})
	}
	return "", errors.New("超过最大步数仍未得出结论")
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	agent := newAgent(4)
	// 简单脚本化策略：先回显问题，再给出结论。
	policy := func(ctx context.Context, history []Step) (Step, error) {
		if len(history) == 0 {
			return Step{Thought: "需要先记录问题", Action: "echo", Input: "问题已收到"}, nil
		}
		return Step{Thought: "结合观察结果，给出最终答案：" + history[len(history)-1].Input}, nil
	}
	answer, err := agent.Run(ctx, "ReAct 骨架可用吗？", policy)
	if err != nil {
		log.Fatalf("运行失败: %v", err)
	}
	fmt.Println("最终答案:", answer)
}
