package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"log"
	"time"
)

// 2027-01-02 工具结果结构化解析与重试策略
// 结果信封: {"ok":bool,"data":json.RawMessage,"err":string}
type Result struct {
	OK   bool            `json:"ok"`
	Data json.RawMessage `json:"data"`
	Err  string          `json:"err"`
}

// RetryPolicy 显式重试配置
type RetryPolicy struct {
	MaxAttempts int
	BaseDelay   time.Duration
}

var errRetry = errors.New("retryable failure")

// Parse 解析工具结果信封，空数据或失败信封返回错误
func Parse(raw []byte) (json.RawMessage, error) {
	var r Result
	if err := json.Unmarshal(raw, &r); err != nil {
		return nil, fmt.Errorf("decode envelope: %w", err)
	}
	if !r.OK {
		return nil, fmt.Errorf("tool failed: %s", r.Err)
	}
	if len(r.Data) == 0 {
		return nil, errors.New("empty data")
	}
	return r.Data, nil
}

// DoWithRetry 以 context 控制重试，指数退避；返回最后一次错误
func DoWithRetry(ctx context.Context, p RetryPolicy, fn func(context.Context) ([]byte, error)) (json.RawMessage, error) {
	var lastErr error
	for attempt := 1; attempt <= p.MaxAttempts; attempt++ {
		raw, err := fn(ctx)
		if err == nil {
			data, perr := Parse(raw)
			if perr == nil {
				log.Printf("tool ok attempt=%d", attempt)
				return data, nil
			}
			err = fmt.Errorf("parse: %w", perr)
		}
		lastErr = err
		log.Printf("attempt=%d err=%v", attempt, err)
		if attempt == p.MaxAttempts || ctx.Err() != nil {
			break
		}
		delay := p.BaseDelay << (attempt - 1)
		select {
		case <-ctx.Done():
			return nil, fmt.Errorf("canceled after %d attempts: %w", attempt, ctx.Err())
		case <-time.After(delay):
		}
	}
	return nil, lastErr
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
	defer cancel()

	calls := 0
	fn := func(ctx context.Context) ([]byte, error) {
		calls++
		if calls < 3 {
			return []byte(`{"ok":false,"err":"busy"}`), nil
		}
		return []byte(`{"ok":true,"data":{"value":42}}`), nil
	}
	data, err := DoWithRetry(ctx, RetryPolicy{MaxAttempts: 4, BaseDelay: 50 * time.Millisecond}, fn)
	if err != nil {
		log.Printf("final error: %v", err)
		return
	}
	fmt.Printf("result=%s calls=%d\n", data, calls)
}
