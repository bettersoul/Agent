package main

import (
	"context"
	"errors"
	"fmt"
	"sync"
	"time"
)

// Result 表示单个通道事件的汇总结果。
type Result struct {
	Source string
	Value  int
	Err    error
}

// Mux 并发聚合多个带超时的通道，返回结果与统计。
func Mux(ctx context.Context, timeout time.Duration, chans map[string]<-chan int) ([]Result, error) {
	ctx, cancel := context.WithTimeout(ctx, timeout)
	defer cancel()
	var (
		mu      sync.Mutex
		wg      sync.WaitGroup
		results []Result
		done    = make(chan struct{}, len(chans))
	)
	for name, ch := range chans {
		wg.Add(1)
		go func(name string, ch <-chan int) {
			defer wg.Done()
			select {
			case v, ok := <-ch:
				if !ok {
					mu.Lock()
					results = append(results, Result{Source: name, Err: errors.New("channel closed")})
					mu.Unlock()
					return
				}
				mu.Lock()
				results = append(results, Result{Source: name, Value: v})
				mu.Unlock()
			case <-ctx.Done():
				mu.Lock()
				results = append(results, Result{Source: name, Err: ctx.Err()})
				mu.Unlock()
			}
			done <- struct{}{}
		}(name, ch)
	}
	wg.Wait()
	close(done)
	// 统计完成情况，便于可观测性。
	var okCount, errCount int
	for _, r := range results {
		if r.Err != nil {
			errCount++
		} else {
			okCount++
		}
	}
	fmt.Printf("mux finished: total=%d ok=%d err=%d\n", len(results), okCount, errCount)
	if errCount > 0 {
		return results, ctx.Err()
	}
	return results, nil
}

func main() {
	ctx := context.Background()
	a, b := make(chan int, 1), make(chan int, 1)
	a <- 42 // b 保持空闲以模拟超时
	start := time.Now()
	res, err := Mux(ctx, 200*time.Millisecond, map[string]<-chan int{"a": a, "b": b})
	fmt.Printf("elapsed=%v err=%v results=%+v\n", time.Since(start), err, res)
}
