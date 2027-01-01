package main

import (
	"context"
	"fmt"
	"log"
	"sync"
	"time"
)

// Segment 表示一个前缀 KV 缓存的连续分段
type Segment struct {
	Start int    // 起始位置（前缀长度）
	End   int    // 结束位置
	Data  string // 分段内容
}

// Compactor 负责分段压缩与相邻合并
type Compactor struct {
	mu     sync.Mutex
	segs   []Segment
	merged int // 指标：合并次数
}

// Compact 丢弃被后续分段完全覆盖的旧分段，并合并相邻分段
func (c *Compactor) Compact() {
	c.mu.Lock()
	defer c.mu.Unlock()
	if len(c.segs) < 2 {
		return
	}
	out := []Segment{c.segs[0]}
	for _, s := range c.segs[1:] {
		last := &out[len(out)-1]
		if s.Start <= last.End { // 覆盖或相邻，合并
			if s.End > last.End {
				last.Data += s.Data[len(last.Data)-(last.End-last.Start)-(s.Start-last.Start):]
				last.End = s.End
			}
			c.merged++
			continue
		}
		out = append(out, s)
	}
	c.segs = out
}

// Snapshot 返回当前分段副本，供外部只读
func (c *Compactor) Snapshot() []Segment {
	c.mu.Lock()
	defer c.mu.Unlock()
	return append([]Segment(nil), c.segs...)
}

// Add 并发安全地追加一个分段
func (c *Compactor) Add(s Segment) {
	c.mu.Lock()
	c.segs = append(c.segs, s)
	c.mu.Unlock()
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()

	c := &Compactor{}
	var wg sync.WaitGroup
	errCh := make(chan error, 1)

	// 模拟并发写入分段
	for i := 0; i < 4; i++ {
		wg.Add(1)
		go func(i int) {
			defer wg.Done()
			select {
			case <-ctx.Done():
				select {
				case errCh <- ctx.Err():
				default:
				}
				return
			default:
			}
			c.Add(Segment{Start: i * 2, End: i*2 + 2, Data: fmt.Sprintf("kv%d", i)})
		}(i)
	}
	wg.Wait()

	select {
	case err := <-errCh:
		log.Printf("写入中断: %v", err)
	default:
	}

	c.Compact()
	segs := c.Snapshot()
	log.Printf("压缩后分段数=%d 合并次数=%d", len(segs), c.merged)
	for _, s := range segs {
		fmt.Printf("[%d,%d) %s\n", s.Start, s.End, s.Data)
	}
}
