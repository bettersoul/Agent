package main

import (
	"context"
	"errors"
	"fmt"
	"io"
	"log"
	"net/http"
	"sync/atomic"
	"time"
)

// RetryBreaker 封装带重试与熔断的 HTTP 客户端。
type RetryBreaker struct {
	client    *http.Client
	maxTries  int
	backoff   time.Duration
	threshold int32
	openUntil atomic.Int64 // UnixNano，0 表示关闭
	failures  atomic.Int32
}

// NewRetryBreaker 创建封装器，threshold 为连续失败触发熔断的阈值。
func NewRetryBreaker(c *http.Client, maxTries int, backoff time.Duration, threshold int32) *RetryBreaker {
	return &RetryBreaker{client: c, maxTries: maxTries, backoff: backoff, threshold: threshold}
}

// Do 执行请求：熔断开启时快速失败，失败按指数退避重试，连续失败达到阈值后熔断。
func (rb *RetryBreaker) Do(ctx context.Context, req *http.Request) (*http.Response, error) {
	if until := rb.openUntil.Load(); until > 0 && time.Now().UnixNano() < until {
		return nil, errors.New("circuit open: fast fail")
	}
	var lastErr error
	for i := 0; i < rb.maxTries; i++ {
		if err := ctx.Err(); err != nil {
			return nil, err
		}
		resp, err := rb.client.Do(req.Clone(ctx))
		if err == nil && resp.StatusCode < 500 {
			rb.failures.Store(0)
			return resp, nil
		}
		if resp != nil {
			io.Copy(io.Discard, resp.Body) // 显式释放连接资源
			resp.Body.Close()
		}
		if err == nil {
			err = fmt.Errorf("status %d", resp.StatusCode)
		}
		lastErr = err
		if rb.failures.Add(1) >= rb.threshold {
			rb.openUntil.Store(time.Now().Add(rb.backoff * 4).UnixNano())
			rb.failures.Store(0)
			log.Printf("circuit opened after %d failures", rb.threshold)
			break
		}
		select {
		case <-ctx.Done():
			return nil, ctx.Err()
		case <-time.After(rb.backoff << i):
		}
	}
	return nil, lastErr
}

func main() {
	rb := NewRetryBreaker(&http.Client{Timeout: 2 * time.Second}, 3, 200*time.Millisecond, 3)
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	req, err := http.NewRequestWithContext(ctx, http.MethodGet, "https://example.com", nil)
	if err != nil {
		log.Fatalf("build request: %v", err)
	}
	resp, err := rb.Do(ctx, req)
	if err != nil {
		log.Printf("request failed: %v", err)
		return
	}
	defer resp.Body.Close()
	body, _ := io.ReadAll(resp.Body)
	log.Printf("status=%d bytes=%d", resp.StatusCode, len(body))
}
