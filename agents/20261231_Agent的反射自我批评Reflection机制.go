package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"sync"
	"time"
)

// Critique 表示一次自我批评的结果。
type Critique struct {
	Score   int    // 0-10，越低越需要修正
	Reason  string // 批评理由
	Attempt int    // 第几轮
}

// Reflector 定义可自我批评的 Agent。
type Reflector interface {
	Act(ctx context.Context, attempt int) (string, error)
	Critique(ctx context.Context, output string, attempt int) (Critique, error)
}

// ReflectorAgent 模拟一个带反射机制的简单 Agent。
type ReflectorAgent struct{ maxAttempt int }

// Act 生成一次候选输出。
func (a *ReflectorAgent) Act(ctx context.Context, attempt int) (string, error) {
	select {
	case <-ctx.Done():
		return "", ctx.Err()
	default:
	}
	// 前两轮输出刻意不完善，便于展示反射修正。
	if attempt < 2 {
		return fmt.Sprintf("draft-%d: answer may miss edge cases", attempt), nil
	}
	return fmt.Sprintf("final-%d: answer covers edge cases", attempt), nil
}

// Critique 对输出打分并给出理由。
func (a *ReflectorAgent) Critique(_ context.Context, output string, attempt int) (Critique, error) {
	if output == "" {
		return Critique{}, errors.New("empty output")
	}
	score := 5
	reason := "incomplete reasoning"
	if attempt >= 2 {
		score, reason = 9, "covers edge cases"
	}
	return Critique{Score: score, Reason: reason, Attempt: attempt}, nil
}

// Run 执行 行动-批评-修正 循环，直到分数达标或达到上限。
func Run(ctx context.Context, r Reflector, maxAttempt int, threshold int) (string, error) {
	var last string
	for i := 1; i <= maxAttempt; i++ {
		out, err := r.Act(ctx, i)
		if err != nil {
			return "", fmt.Errorf("act attempt %d: %w", i, err)
		}
		last = out
		c, err := r.Critique(ctx, out, i)
		if err != nil {
			return "", fmt.Errorf("critique attempt %d: %w", i, err)
		}
		log.Printf(`{"event":"reflection","attempt":%d,"score":%d,"reason":%q}`, i, c.Score, c.Reason)
		if c.Score >= threshold {
			return out, nil
		}
		select {
		case <-ctx.Done():
			return "", ctx.Err()
		case <-time.After(10 * time.Millisecond): // 模拟反思间隔
		}
	}
	return last, fmt.Errorf("score below threshold %d after %d attempts", threshold, maxAttempt)
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	agent := &ReflectorAgent{maxAttempt: 3}
	var wg sync.WaitGroup
	resultCh := make(chan string, 1)
	errCh := make(chan error, 1)
	wg.Add(1)
	go func() {
		defer wg.Done()
		out, err := Run(ctx, agent, agent.maxAttempt, 8)
		if err != nil {
			errCh <- err
			return
		}
		resultCh <- out
	}()
	wg.Wait()
	select {
	case err := <-errCh:
		log.Fatalf("reflection failed: %v", err)
	case out := <-resultCh:
		log.Printf(`{"event":"done","output":%q}`, out)
	}
}
