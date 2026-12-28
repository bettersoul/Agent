package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"sync"
	"sync/atomic"
	"time"
)

// Result 表示单个通道的聚合结果
type Result struct {
	Source string
	Value  int
	Err    error
}

// FanIn 将多个通道多路复用到同一输出通道，支持超时与取消，返回汇总结果
// sources 中任一通道产生值都会被转发；超时后停止接收并关闭输出。
func FanIn(ctx context.Context, timeout time.Duration, sources map[string]chan int) ([]Result, error) {
	ctx, cancel := context.WithTimeout(ctx, timeout)
	defer cancel()
	out := make(chan Result, len(sources))
	var wg sync.WaitGroup
	for name, ch := range sources {
		wg.Add(1)
		go func(name string, ch chan int) {
			defer wg.Done()
			defer func() { // panic 保护，转为错误结果
				if r := recover(); r != nil {
					select {
					case out <- Result{Source: name, Err: fmt.Errorf("panic: %v", r)}:
					case <-ctx.Done():
					}
				}
			}()
			select {
			case v, ok := <-ch:
				if !ok {
					out <- Result{Source: name, Err: errors.New("channel closed")}
					return
				}
				select {
				case out <- Result{Source: name, Value: v}:
				case <-ctx.Done():
				}
			case <-ctx.Done():
			}
		}(name, ch)
	}
	go func() { wg.Wait(); close(out) }()
	var results []Result
	var failed int64
	for r := range out {
		if r.Err != nil {
			atomic.AddInt64(&failed, 1)
			log.Printf("source=%s err=%v", r.Source, r.Err)
		}
		results = append(results, r)
	}
	if ctx.Err() != nil {
		return results, ctx.Err()
	}
	if n := atomic.LoadInt64(&failed); n > 0 {
		return results, fmt.Errorf("%d source(s) failed", n)
	}
	return results, nil
}

func main() {
	chA := make(chan int, 1)
	chB := make(chan int, 1)
	chC := make(chan int) // 永远阻塞，用于验证超时
	chA <- 1
	chB <- 2
	sources := map[string]chan int{"A": chA, "B": chB, "C": chC}

	start := time.Now()
	results, err := FanIn(context.Background(), 200*time.Millisecond, sources)
	close(chC) // 释放阻塞的 goroutine
	close(chA)
	close(chB)
	log.Printf("elapsed=%v results=%d err=%v", time.Since(start), len(results), err)
	for _, r := range results {
		log.Printf("result source=%s value=%d err=%v", r.Source, r.Value, r.Err)
	}
}
