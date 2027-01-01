package main

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"os"
	"sync"
	"time"
)

// Tool 抽象：带名称、描述与执行函数，便于 Agent 做 function calling 路由。
type Tool struct {
	Name        string
	Description string
	Run         func(ctx context.Context, args map[string]any) (any, error)
}

// Registry 并发安全的工具注册表，支持注册、查找与统一调度。
type Registry struct {
	mu    sync.RWMutex
	tools map[string]Tool
}

func NewRegistry() *Registry { return &Registry{tools: make(map[string]Tool)} }

func (r *Registry) Register(t Tool) error {
	if t.Name == "" || t.Run == nil {
		return errors.New("tool requires name and Run")
	}
	r.mu.Lock()
	defer r.mu.Unlock()
	if _, ok := r.tools[t.Name]; ok {
		return fmt.Errorf("tool %q already registered", t.Name)
	}
	r.tools[t.Name] = t
	return nil
}

// Call 依据 function-calling 名称调度工具，并传播 context 取消与错误。
func (r *Registry) Call(ctx context.Context, name string, args map[string]any) (any, error) {
	r.mu.RLock()
	t, ok := r.tools[name]
	r.mu.RUnlock()
	if !ok {
		return nil, fmt.Errorf("unknown tool %q", name)
	}
	start := time.Now()
	out, err := t.Run(ctx, args)
	slog.Info("tool call", "name", name, "dur", time.Since(start).String(), "err", err)
	return out, err
}

func main() {
	slog.SetDefault(slog.New(slog.NewTextHandler(os.Stdout, &slog.HandlerOptions{Level: slog.LevelInfo})))
	reg := NewRegistry()
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	reg.Register(Tool{Name: "add", Description: "sum two ints", Run: func(ctx context.Context, a map[string]any) (any, error) {
		select {
		case <-ctx.Done():
			return nil, ctx.Err()
		default:
			x, _ := a["x"].(int)
			y, _ := a["y"].(int)
			return x + y, nil
		}
	}})
	res, err := reg.Call(ctx, "add", map[string]any{"x": 2, "y": 3})
	if err != nil {
		slog.Error("call failed", "err", err)
		os.Exit(1)
	}
	fmt.Println("result:", res)
}
