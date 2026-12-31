package main

import (
	"context"
	"fmt"
	"log"
	"os"
	"time"
)

// Segment 表示前缀 KV 缓存的一个分段，Key 为物理区间标识。
type Segment struct {
	Key  string
	Data []byte
}

// Compactor 以显式并发的方式对分段执行压缩与相邻合并。
// 输入段经压缩 goroutine 处理，由合并 goroutine 按区间聚合并输出。
type Compactor struct {
	conc int // 并发压缩 worker 数
}

func NewCompactor(conc int) *Compactor {
	if conc <= 0 {
		conc = 1
	}
	return &Compactor{conc: conc}
}

// Compress 并发压缩所有分段，返回与输入等长的结果切片，错误通过 channel 传播。
func (c *Compactor) Compress(ctx context.Context, in []Segment) ([]Segment, error) {
	out := make([]Segment, len(in))
	jobs := make(chan int)
	errCh := make(chan error, len(in))
	var wg = make(chan struct{}, len(in))
	for w := 0; w < c.conc; w++ {
		go func() {
			for i := range jobs {
				select {
				case <-ctx.Done():
					errCh <- ctx.Err() // 取消时快速返回
				default:
					// 简化压缩：保留前 8 字节作为热点前缀
					d := in[i].Data
					if len(d) > 8 {
						d = d[:8]
					}
					out[i] = Segment{Key: in[i].Key, Data: append([]byte(nil), d...)}
					errCh <- nil
				}
				wg <- struct{}{}
			}
		}()
	}
	go func() {
		defer close(jobs)
		for i := range in {
			jobs <- i
		}
	}()
	for range in {
		<-wg
	}
	close(errCh)
	for err := range errCh {
		if err != nil {
			return nil, err
		}
	}
	return out, nil
}

// Merge 将同名相邻分段拼接为一个段，保持首次出现顺序。
func Merge(segs []Segment) []Segment {
	res := make([]Segment, 0, len(segs))
	idx := make(map[string]int, len(segs))
	for _, s := range segs {
		if p, ok := idx[s.Key]; ok {
			res[p].Data = append(res[p].Data, s.Data...)
			continue
		}
		idx[s.Key] = len(res)
		res = append(res, Segment{Key: s.Key, Data: append([]byte(nil), s.Data...)})
	}
	return res
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	c := NewCompactor(4)
	in := []Segment{
		{Key: "a", Data: []byte("prefix-000000")},
		{Key: "a", Data: []byte("prefix-111111")},
		{Key: "b", Data: []byte("prefix-222222")},
	}
	t0 := time.Now()
	comp, err := c.Compress(ctx, in)
	if err != nil {
		log.Printf("compress failed: %v", err)
		os.Exit(1)
	}
	merged := Merge(comp)
	fmt.Printf("merged=%d cost=%v\n", len(merged), time.Since(t0))
	for _, s := range merged {
		fmt.Printf("%s:%d\n", s.Key, len(s.Data))
	}
}
