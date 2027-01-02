package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"os"
	"runtime"
	"runtime/pprof"
	"sync"
	"time"
)

// sampler 封装 pprof 内存采样的启动与优雅停止。
type sampler struct {
	path    string
	f       *os.File
	mu      sync.Mutex
	started bool
}

// newSampler 创建内存采样器，path 为空时禁止启动。
func newSampler(path string) *sampler { return &sampler{path: path} }

// start 开启内存剖析并写文件，重复启动返回错误。
func (s *sampler) start() error {
	s.mu.Lock()
	defer s.mu.Unlock()
	if s.started {
		return errors.New("sampler already started")
	}
	if s.path == "" {
		return errors.New("empty profile path")
	}
	f, err := os.Create(s.path)
	if err != nil {
		return fmt.Errorf("create profile: %w", err)
	}
	if err := pprof.WriteHeapProfile(f); err != nil {
		f.Close()
		return fmt.Errorf("write heap profile: %w", err)
	}
	s.f, s.started = f, true
	log.Printf("heap profile written: %s", s.path)
	return nil
}

// stop 关闭采样文件，保证资源释放。
func (s *sampler) stop() error {
	s.mu.Lock()
	defer s.mu.Unlock()
	if !s.started {
		return nil
	}
	s.started = false
	err := s.f.Close()
	s.f = nil
	return err
}

// allocWorker 模拟持续分配与释放，向 stats 通道汇报堆指标。
func allocWorker(ctx context.Context, id int, stats chan<- string, wg *sync.WaitGroup) {
	defer wg.Done()
	ticker := time.NewTicker(10 * time.Millisecond)
	defer ticker.Stop()
	for {
		select {
		case <-ctx.Done():
			log.Printf("worker %d stopped", id)
			return
		case <-ticker.C:
			buf := make([]byte, 1024)
			buf[0] = byte(id)
			var m runtime.MemStats
			runtime.ReadMemStats(&m)
			select {
			case stats <- fmt.Sprintf("w%d alloc=%dKB heap=%dKB", id, m.Alloc/1024, m.HeapAlloc/1024):
			default:
			}
		}
	}
}

func main() {
	s := newSampler("mem.prof")
	if err := s.start(); err != nil {
		log.Fatalf("start sampler: %v", err)
	}
	defer func() {
		if err := s.stop(); err != nil {
			log.Printf("stop sampler: %v", err)
		}
	}()

	ctx, cancel := context.WithTimeout(context.Background(), 300*time.Millisecond)
	defer cancel()

	stats := make(chan string, 16)
	var wg sync.WaitGroup
	for i := 0; i < 4; i++ {
		wg.Add(1)
		go allocWorker(ctx, i, stats, &wg)
	}

	// 汇聚指标并结构化输出，避免阻塞生产者。
	go func() { wg.Wait(); close(stats) }()
	for line := range stats {
		log.Printf("metric: %s", line)
	}
	log.Printf("sampling finished, goroutines=%d", runtime.NumGoroutine())
}
