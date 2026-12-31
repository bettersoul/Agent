package main

import (
	"context"
	"fmt"
	"log"
	"net/http"
	"sync/atomic"
	"time"
)

type ctxKey string

const traceKey ctxKey = "trace_id"

type limiter interface{ Allow() bool }

type tokenBucket struct {
	rate   int64
	cap    int64
	tokens int64
	last   time.Time
}

func newBucket(rate, cap int64) *tokenBucket {
	return &tokenBucket{rate: rate, cap: cap, tokens: cap, last: time.Now()}
}

func (b *tokenBucket) Allow() bool {
	now := time.Now()
	b.tokens += int64(now.Sub(b.last).Seconds() * float64(b.rate))
	if b.tokens > b.cap {
		b.tokens = b.cap
	}
	b.last = now
	if b.tokens > 0 {
		b.tokens--
		return true
	}
	return false
}

var reqCount int64

func wrap(next http.Handler, lim limiter) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		id := time.Now().Format("150405.000000")
		ctx := context.WithValue(r.Context(), traceKey, id)
		start := time.Now()
		if !lim.Allow() {
			atomic.AddInt64(&reqCount, 1)
			w.WriteHeader(http.StatusTooManyRequests)
			fmt.Fprintf(w, "trace=%s limited\n", id)
			log.Printf("trace=%s status=429 cost=%s", id, time.Since(start))
			return
		}
		atomic.AddInt64(&reqCount, 1)
		next.ServeHTTP(w, r.WithContext(ctx))
		log.Printf("trace=%s status=200 cost=%s", id, time.Since(start))
	})
}

func main() {
	mux := http.NewServeMux()
	mux.HandleFunc("/hello", func(w http.ResponseWriter, r *http.Request) {
		id, _ := r.Context().Value(traceKey).(string)
		fmt.Fprintf(w, "hi trace=%s\n", id)
	})
	lim := newBucket(5, 5)
	srv := &http.Server{Addr: ":8080", Handler: wrap(mux, lim)}
	go func() {
		time.Sleep(1200 * time.Millisecond)
		ctx, cancel := context.WithTimeout(context.Background(), time.Second)
		defer cancel()
		if err := srv.Shutdown(ctx); err != nil {
			log.Printf("shutdown: %v", err)
		}
	}()
	if err := srv.ListenAndServe(); err != nil && err != http.ErrServerClosed {
		log.Fatalf("listen: %v", err)
	}
	log.Printf("done requests=%d", atomic.LoadInt64(&reqCount))
}
