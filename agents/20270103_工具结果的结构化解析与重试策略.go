package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"log/slog"
	"os"
	"strings"
	"time"
)

// ToolResult 表示工具调用的结构化结果。
type ToolResult struct {
	OK    bool            `json:"ok"`
	Data  json.RawMessage `json:"data"`
	Error string          `json:"error"`
}

// Parse 解析工具返回的原始字节，失败时返回明确错误。
func (r *ToolResult) Parse(raw []byte) error {
	if len(raw) == 0 {
		return errors.New("empty tool result")
	}
	if err := json.Unmarshal(raw, r); err != nil {
		return fmt.Errorf("decode tool result: %w", err)
	}
	if !r.OK && strings.TrimSpace(r.Error) == "" {
		return errors.New("tool reported failure without error message")
	}
	return nil
}

// 可重试错误类型，便于调用方区分。
type retryableError struct{ cause error }

func (e *retryableError) Error() string { return e.cause.Error() }
func (e *retryableError) Unwrap() error { return e.cause }

// Retry 以指数退避执行 fn，直到成功、上下文结束或重试耗尽。
func Retry(ctx context.Context, attempts int, base time.Duration, fn func() error) error {
	var last error
	for i := 0; i < attempts; i++ {
		if err := ctx.Err(); err != nil {
			return err
		}
		last = fn()
		if last == nil {
			return nil
		}
		var re *retryableError
		if !errors.As(last, &re) {
			return last
		}
		delay := base << uint(i)
		slog.Warn("retry scheduled", "attempt", i+1, "delay", delay, "err", last)
		select {
		case <-ctx.Done():
			return ctx.Err()
		case <-time.After(delay):
		}
	}
	return fmt.Errorf("retries exhausted after %d attempts: %w", attempts, last)
}

func main() {
	slog.SetDefault(slog.New(slog.NewJSONHandler(os.Stdout, &slog.HandlerOptions{Level: slog.LevelInfo})))
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()

	var flaky int
	err := Retry(ctx, 4, 10*time.Millisecond, func() error {
		flaky++
		if flaky < 3 {
			return &retryableError{cause: errors.New("temporary backend unavailability")}
		}
		var res ToolResult
		if err := res.Parse([]byte(`{"ok":true,"data":{"rows":42}}`)); err != nil {
			return err
		}
		slog.Info("tool result parsed", "rows", string(res.Data))
		return nil
	})
	if err != nil {
		slog.Error("tool invocation failed", "err", err)
		os.Exit(1)
	}
}
