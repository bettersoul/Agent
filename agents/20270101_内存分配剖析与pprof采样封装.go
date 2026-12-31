// 内存分配剖析与 pprof 采样封装，日期标记 2027-01-01
package main

import (
	"context"
	"log"
	"os"
	"runtime"
	"runtime/pprof"
	"sync"
	"time"
)

// Profiler 封装 cpu/heap profile 的启动与停止，支持显式并发控制与资源清理。
type Profiler struct {
	mu     sync.Mutex
	cpuF   *os.File
	heapFn string
	stopCh chan struct{}
	wg     sync.WaitGroup
}

// NewProfiler 创建剖析器，heapFn 为堆剖析输出路径。
func NewProfiler(heapFn string) *Profiler {
	return &Profiler{heapFn: heapFn, stopCh: make(chan struct{})}
}

// Start 启动 CPU 采样与后台堆采样协程，返回错误便于传播。
func (p *Profiler) Start(ctx context.Context) error {
	p.mu.Lock()
	defer p.mu.Unlock()
	f, err := os.Create("cpu.pprof")
	if err != nil {
		return err
	}
	if err := pprof.StartCPUProfile(f); err != nil {
		f.Close()
		return err
	}
	p.cpuF = f
	p.wg.Add(1)
	go p.heapLoop(ctx)
	log.Printf("profiler started")
	return nil
}

// heapLoop 周期性采集堆快照，直至 ctx 取消或 Stop 调用。
func (p *Profiler) heapLoop(ctx context.Context) {
	defer p.wg.Done()
	t := time.NewTicker(500 * time.Millisecond)
	defer t.Stop()
	for {
		select {
		case <-ctx.Done():
			return
		case <-p.stopCh:
			return
		case <-t.C:
			if err := p.writeHeap(); err != nil {
				log.Printf("heap profile error: %v", err)
			}
		}
	}
}

// writeHeap 将当前堆剖析写入文件。
func (p *Profiler) writeHeap() error {
	f, err := os.Create(p.heapFn)
	if err != nil {
		return err
	}
	defer f.Close()
	runtime.GC()
	return pprof.WriteHeapProfile(f)
}

// Stop 停止采样并回收资源，确保 goroutine 退出。
func (p *Profiler) Stop() {
	p.mu.Lock()
	if p.cpuF != nil {
		pprof.StopCPUProfile()
		p.cpuF.Close()
		p.cpuF = nil
	}
	close(p.stopCh)
	p.mu.Unlock()
	p.wg.Wait()
	if err := p.writeHeap(); err != nil {
		log.Printf("final heap profile error: %v", err)
	}
	log.Printf("profiler stopped")
}

// allocWork 模拟分配密集负载用于采样。
func allocWork() {
	var keep [][]byte
	for i := 0; i < 2000; i++ {
		keep = append(keep, make([]byte, 1<<12))
		if i%500 == 0 {
			runtime.GC()
		}
	}
	runtime.KeepAlive(keep)
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
	defer cancel()
	p := NewProfiler("heap.pprof")
	if err := p.Start(ctx); err != nil {
		log.Fatalf("start profiler: %v", err)
	}
	defer p.Stop()
	for i := 0; i < 5; i++ {
		allocWork()
		time.Sleep(200 * time.Millisecond)
	}
	log.Printf("work done, goroutines=%d", runtime.NumGoroutine())
}
