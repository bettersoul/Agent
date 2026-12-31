package main

import (
	"context"
	"encoding/json"
	"fmt"
	"log"
	"net/http"
	"sync"
	"sync/atomic"
	"time"
)

// 追踪上下文键
type traceKey struct{}

// 请求追踪中间件：注入 traceID 并记录耗时
func tracing(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		traceID := fmt.Sprintf("req-%d", time.Now().UnixNano())
		ctx := context.WithValue(r.Context(), traceKey{}, traceID)
		start := time.Now()
		next.ServeHTTP(w, r.WithContext(ctx))
		log.Printf("trace=%s method=%s path=%s cost=%s", traceID, r.Method, r.URL.Path, time.Since(start))
	})
}

// 令牌桶限流器，显式并发安全
type limiter struct {
	mu       sync.Mutex
	tokens   float64
	rate     float64 // 每秒补充令牌数
	burst    float64 // 桶容量
	lastRef  time.Time
}

func newLimiter(rate, burst float64) *limiter {
	return &limiter{tokens: burst, rate: rate, burst: burst, lastRef: time.Now()}
}

func (l *limiter) allow() bool {
	l.mu.Lock()
	defer l.mu.Unlock()
	now := time.Now()
	l.tokens += now.Sub(l.lastRef).Seconds() * l.rate
	if l.tokens > l.burst {
		l.tokens = l.burst
	}
	l.lastRef = now
	if l.tokens < 1 {
		return false
	}
	l.tokens--
	return true
}

// 限流中间件：超限返回 429
func rateLimit(l *limiter, next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if !l.allow() {
			w.Header().Set("Content-Type", "application/json")
			w.WriteHeader(http.StatusTooManyRequests)
			_ = json.NewEncoder(w).Encode(map[string]string{"error": "rate limit exceeded"})
			return
		}
		next.ServeHTTP(w, r)
	})
}

// 指标：总请求数与限流拒绝数
var totalReq, rejected atomic.Int64

// 业务处理器
func handler(w http.ResponseWriter, r *http.Request) {
	totalReq.Add(1)
	w.Header().Set("Content-Type", "application/json")
	_ = json.NewEncoder(w).Encode(map[string]any{
		"trace_id": r.Context().Value(traceKey{}),
		"ok":       true,
		"date":     "2027-01-01",
	})
}

func main() {
	mux := http.NewServeMux()
	mux.Handle("/api", rateLimit(newLimiter(5, 10), http.HandlerFunc(handler)))
	root := tracing(mux)
	srv := &http.Server{Addr: ":8080", Handler: root, ReadHeaderTimeout: 5 * time.Second}

	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	go func() {
		<-ctx.Done()
		_ = srv.Shutdown(context.Background())
	}()

	log.Println("listening on :8080")
	if err := srv.ListenAndServe(); err != nil && err != http.ErrServerClosed {
		log.Fatalf("server error: %v", err)
	}
	log.Printf("stats total=%d rejected=%d", totalReq.Load(), rejected.Load())
}
