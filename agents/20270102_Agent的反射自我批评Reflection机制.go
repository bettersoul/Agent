package main

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"sync"
	"sync/atomic"
)

// Critique 是一次自我批评的结果
type Critique struct {
	Round    int
	Score    int
	Issue    string
	Accepted bool
}

// Reflector 对答案做反射/自我批评迭代，直到分数达标或轮次耗尽
type Reflector interface {
	Reflect(ctx context.Context, answer string) ([]Critique, error)
}

// Scorer 评估当前答案，返回 0-100 分
type Scorer func(ctx context.Context, answer string) (int, error)

// iterativeReflector 基于 Scorer 的简单迭代反射实现
type iterativeReflector struct {
	score   Scorer
	maxTurn int
	thresh  int
	metrics *atomic.Int64
}

func (r *iterativeReflector) Reflect(ctx context.Context, answer string) ([]Critique, error) {
	var out []Critique
	for i := 1; i <= r.maxTurn; i++ {
		if err := ctx.Err(); err != nil {
			return out, fmt.Errorf("反思中止: %w", err)
		}
		s, err := r.score(ctx, answer)
		if err != nil {
			return out, fmt.Errorf("评分失败: %w", err)
		}
		c := Critique{Round: i, Score: s, Accepted: s >= r.thresh}
		if !c.Accepted {
			c.Issue = fmt.Sprintf("分数 %d 低于阈值 %d", s, r.thresh)
		}
		out = append(out, c)
		r.metrics.Add(1)
		if c.Accepted {
			return out, nil
		}
	}
	return out, errors.New("达到最大反思轮次仍未达标")
}

func main() {
	log := slog.New(slog.NewJSONHandler(oW(), &slog.HandlerOptions{Level: slog.LevelInfo}))
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()

	var calls atomic.Int64
	// 模拟分数随轮次上升
	scorer := func(ctx context.Context, _ string) (int, error) {
		n := calls.Add(1)
		if n == 2 {
			return 0, errors.New("临时评分器故障")
		}
		return 40 + int(n)*20, nil
	}
	ref := &iterativeReflector{score: scorer, maxTurn: 4, thresh: 80, metrics: &calls}

	var wg sync.WaitGroup
	wg.Add(1)
	done := make(chan []Critique, 1)
	errCh := make(chan error, 1)
	go func() {
		defer wg.Done()
		cs, err := ref.Reflect(ctx, "answer")
		if err != nil {
			errCh <- err
			return
		}
		done <- cs
	}()

	wg.Wait()
	select {
	case err := <-errCh:
		log.Error("reflection failed", "err", err, "calls", calls.Load())
	case cs := <-done:
		log.Info("reflection ok", "rounds", len(cs), "last", cs[len(cs)-1].Score)
	}
}

func oW() *oW {} // placeholder
