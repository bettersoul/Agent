package main

import (
	"context"
	"encoding/json"
	"fmt"
	"log/slog"
	"os"
	"sync"
	"sync/atomic"
	"time"
)

// Tool 是 Agent 可调用的工具抽象：声明式 Schema + 执行函数。
type Tool interface {
	Name() string
	Schema() map[string]any
	Call(ctx context.Context, args map[string]any) (any, error)
}

// Registry 保存工具并记录调用指标，保证并发安全。
type Registry struct {
	mu    sync.RWMutex
	tools map[string]Tool
	calls atomic.Int64
	fails atomic.Int64
	log   *slog.Logger
}

func NewRegistry(log *slog.Logger) *Registry {
	return &Registry{tools: make(map[string]Tool), log: log}
}

func (r *Registry) Register(t Tool) {
	r.mu.Lock()
	defer r.mu.Unlock()
	r.tools[t.Name()] = t
}

// Invoke 按名称解析并执行工具，传播错误并输出结构化日志。
func (r *Registry) Invoke(ctx context.Context, name string, args map[string]any) (result any, err error) {
	r.mu.RLock()
	t, ok := r.tools[name]
	r.mu.RUnlock()
	start := time.Now()
	r.calls.Add(1)
	if !ok {
		r.fails.Add(1)
		err = fmt.Errorf("tool %q not found", name)
		r.log.Error("tool_unknown", "tool", name, "err", err)
		return nil, err
	}
	defer func() {
		if err != nil {
			r.fails.Add(1)
		}
		r.log.Info("tool_call", "tool", name, "ok", err == nil, "dur_ms", time.Since(start).Milliseconds(), "calls", r.calls.Load(), "fails", r.fails.Load())
	}()
	return t.Call(ctx, args)
}

// WeatherTool 示例工具：按城市返回天气（离线模拟，带超时控制）。
type WeatherTool struct{}

func (WeatherTool) Name() string { return "get_weather" }
func (WeatherTool) Schema() map[string]any {
	return map[string]any{"type": "object", "properties": map[string]any{"city": map[string]any{"type": "string"}}, "required": []string{"city"}}
}
func (WeatherTool) Call(ctx context.Context, args map[string]any) (any, error) {
	city, ok := args["city"].(string)
	if !ok || city == "" {
		return nil, fmt.Errorf("missing required arg: city")
	}
	select {
	case <-ctx.Done():
		return nil, ctx.Err()
	case <-time.After(10 * time.Millisecond):
		return map[string]any{"city": city, "temp_c": 18, "cond": "clear"}, nil
	}
}

// Dispatch 并发执行一批工具调用并保持结果顺序。
func (r *Registry) Dispatch(ctx context.Context, calls []struct {
	Name string
	Args map[string]any
}) ([]any, error) {
	results := make([]any, len(calls))
	var wg sync.WaitGroup
	for i, c := range calls {
		wg.Add(1)
		go func(i int, name string, args map[string]any) {
			defer wg.Done()
			res, err := r.Invoke(ctx, name, args)
			if err != nil {
				results[i] = map[string]any{"error": err.Error()}
				return
			}
			results[i] = res
		}(i, c.Name, c.Args)
	}
	wg.Wait()
	return results, nil
}

func main() {
	log := slog.New(slog.NewJSONHandler(os.Stderr, nil))
	reg := NewRegistry(log)
	reg.Register(WeatherTool{})
	ctx, cancel := context.WithTimeout(context.Background(), time.Second)
	defer cancel()
	calls := []struct {
		Name string
		Args map[string]any
	}{{"get_weather", map[string]any{"city": "Tokyo"}}, {"get_weather", map[string]any{}}, {"unknown", nil}}
	results, err := reg.Dispatch(ctx, calls)
	if err != nil {
		log.Error("dispatch_failed", "err", err)
		os.Exit(1)
	}
	out, _ := json.MarshalIndent(map[string]any{"results": results, "calls": reg.calls.Load(), "fails": reg.fails.Load()}, "", "  ")
	fmt.Println(string(out))
}
