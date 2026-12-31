package main

import (
	"context"
	"fmt"
	"log/slog"
	"os"
	"runtime"
	"runtime/pprof"
	"sync"
	"sync/atomic"
	"time"
)

// sampleCfg 描述一次内存分配剖析采样任务。
type sampleCfg struct {
	Workers  int
	Allocs   int
	Duration time.Duration
}

// sampler 封装 pprof 内存剖析的启动、停止与指标采集。
type sampler struct {
	cfg    sampleCfg
	labels map[string]string
	log    *slog.Logger
	buf    *pprof.Profile
	mu     sync.Mutex
}

// newSampler 构造采样器，注册运行时内存剖析 profile。
func newSampler(cfg sampleCfg, log *slog.Logger) *sampler {
	return &sampler{cfg: cfg, labels: map[string]string{"task": "mem-alloc"}, log: log, buf: pprof.Lookup("allocs")}
}

// start 开始按固定间隔采集分配指标，返回停止函数用于资源清理。
func (s *sampler) start(ctx context.Context) func() {
	stop := make(chan struct{})
	var stopped sync.Once
	var goroutines int64
	go func() {
		ticker := time.NewTicker(s.cfg.Duration)
		defer ticker.Stop()
		for {
			select {
			case <-ctx.Done():
				return
			case <-stop:
				return
			case <-ticker.C:
				var ms runtime.MemStats
				runtime.ReadMemStats(&ms)
				atomic.AddInt64(&goroutines, int64(runtime.NumGoroutine()))
				s.log.Info("mem sample",
					"alloc_bytes", ms.TotalAlloc,
					"heap_objects", ms.HeapObjects,
					"gc_cycles", ms.NumGC,
					"goroutines", atomic.LoadInt64(&goroutines),
					"labels", s.labels,
				)
			}
		}
	}()
	return func() {
		stopped.Do(func() { close(stop) })
	}
}

// dump 将当前分配剖析写入文件，调用方负责删除文件。
func (s *sampler) dump(path string) error {
	s.mu.Lock()
	defer s.mu.Unlock()
	f, err := os.Create(path)
	if err != nil {
		return fmt.Errorf("create profile: %w", err)
	}
	defer f.Close()
	runtime.GC()
	if err := s.buf.WriteTo(f, 0); err != nil {
		return fmt.Errorf("write profile: %w", err)
	}
	return nil
}

// allocWork 执行受控分配负载，返回分配的总字节数。
func allocWork(workers, allocs int) int64 {
	var total int64
	var wg sync.WaitGroup
	wg.Add(workers)
	for i := 0; i < workers; i++ {
		go func(id int) {
			defer wg.Done()
			for j := 0; j < allocs; j++ {
				b := make([]byte, 1024)
				b[0] = byte(id + j)
				atomic.AddInt64(&total, int64(len(b)))
			}
		}(i)
	}
	wg.Wait()
	return total
}

func main() {
	log := slog.New(slog.NewTextHandler(os.Stdout, &slog.HandlerOptions{Level: slog.LevelInfo}))
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()

	cfg := sampleCfg{Workers: 8, Allocs: 2000, Duration: 200 * time.Millisecond}
	s := newSampler(cfg, log)
	stop := s.start(ctx)
	defer stop()

	bytes := allocWork(cfg.Workers, cfg.Allocs)
	log.Info("work done", "allocated_bytes", bytes)

	if err := s.dump("allocs.pprof"); err != nil {
		log.Error("dump profile failed", "err", err)
		os.Exit(1)
	}
	log.Info("profile written", "path", "allocs.pprof")
}
