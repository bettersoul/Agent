package main

// 2026-12-29 channel 多路复用与超时汇总模块

import (
	"context"
	"errors"
	"fmt"
	"sync"
	"time"
)

// Result 表示单路输入的结果。
type Result struct {
	Source string
	Value  int
	Err    error
}

// Source 定义一个输入源，Send 负责向通道推送数据。
type Source struct {
	Name string
	Fn   func(ctx context.Context, out chan<- Result) error
}

// Mux 多路复用所有输入源，返回汇总后的结果列表。
// 任一源出错立即取消其余源并返回汇总错误；超时返回 context.DeadlineExceeded。
func Mux(ctx context.Context, timeout time.Duration, srcs []Source) ([]Result, error) {
	ctx, cancel := context.WithTimeout(ctx, timeout)
	defer cancel()

	merged := make(chan Result, len(srcs))
	var wg sync.WaitGroup
	for _, s := range srcs {
		wg.Add(1)
		go func(s Source) {
			defer wg.Done()
			// 单源缓冲为 1，避免源阻塞在发送上
			ch := make(chan Result, 1)
			if err := s.Fn(ctx, ch); err != nil {
				select {
				case merged <- Result{Source: s.Name, Err: err}:
				case <-ctx.Done():
				}
				return
			}
			select {
			case r, ok := <-ch:
				if ok {
					r.Source = s.Name
					select {
					case merged <- r:
					case <-ctx.Done():
					}
				}
			case <-ctx.Done():
			}
		}(s)
	}

	go func() { wg.Wait(); close(merged) }()

	var out []Result
	var errs []error
	for {
		select {
		case r, ok := <-merged:
			if !ok {
				if len(errs) > 0 {
					return out, fmt.Errorf("mux: %w", errors.Join(errs...))
				}
				return out, nil
			}
			if r.Err != nil {
				errs = append(errs, fmt.Errorf("%s: %w", r.Source, r.Err))
				cancel() // 快速失败，取消其余源
				continue
			}
			out = append(out, r)
		case <-ctx.Done():
			return out, fmt.Errorf("mux: %w", ctx.Err())
		}
	}
}

func main() {
	srcs := []Source{
		{Name: "fast", Fn: func(ctx context.Context, out chan<- Result) error {
			out <- Result{Value: 1}
			return nil
		}},
		{Name: "slow", Fn: func(ctx context.Context, out chan<- Result) error {
			select {
			case out <- Result{Value: 2}:
				return nil
			case <-ctx.Done():
				return ctx.Err()
			}
		}},
		{Name: "bad", Fn: func(ctx context.Context, out chan<- Result) error {
			return errors.New("simulated failure")
		}},
	}
	res, err := Mux(context.Background(), 50*time.Millisecond, srcs)
	fmt.Printf("results=%v err=%v\n", res, err)
}
