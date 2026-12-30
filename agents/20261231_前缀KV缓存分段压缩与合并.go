package main

import (
	"context"
	"fmt"
	"log"
	"sort"
	"sync"
)

// Segment 表示一个前缀 KV 缓存分段。
type Segment struct {
	Key    string // 前缀键
	Size   int    // 数据大小（字节）
	Weight int    // 权重，用于合并决策
}

// KVStore 提供分段压缩与合并能力，接口便于测试与替换。
type KVStore interface {
	Put(seg Segment) error
	Compact() (removed, merged int, err error)
	Snapshot() []Segment
}

// MemStore 是基于内存的 KV 分段存储，带互斥保护。
type MemStore struct {
	mu       sync.Mutex
	segments map[string]Segment
	threshold int // 超过该大小触发压缩
}

// NewMemStore 构造内存存储，threshold 为压缩阈值。
func NewMemStore(threshold int) *MemStore {
	return &MemStore{segments: make(map[string]Segment), threshold: threshold}
}

// Put 写入分段，并按需触发压缩。
func (m *MemStore) Put(seg Segment) error {
	if seg.Key == "" {
		return fmt.Errorf("segment key is empty")
	}
	m.mu.Lock()
	m.segments[seg.Key] = seg
	m.mu.Unlock()
	return nil
}

// Compact 删除过期/超大分段并合并同权重前缀，返回删除与合并数量。
func (m *MemStore) Compact() (int, int, error) {
	m.mu.Lock()
	defer m.mu.Unlock()
	removed, merged := 0, 0
	// 合并：按权重归并同权重的多个分段为单个分段。
	byWeight := make(map[int][]string)
	for k, s := range m.segments {
		if s.Size > m.threshold { // 超大分段直接删除
			delete(m.segments, k)
			removed++
			continue
		}
		byWeight[s.Weight] = append(byWeight[s.Weight], k)
	}
	for w, keys := range byWeight {
		if len(keys) < 2 {
			continue
		}
		sort.Strings(keys)
		base := m.segments[keys[0]]
		for _, k := range keys[1:] {
			base.Size += m.segments[k].Size
			delete(m.segments, k)
			merged++
		}
		base.Weight = w
		m.segments[base.Key] = base
	}
	return removed, merged, nil
}

// Snapshot 返回当前分段快照，便于观测。
func (m *MemStore) Snapshot() []Segment {
	m.mu.Lock()
	defer m.mu.Unlock()
	out := make([]Segment, 0, len(m.segments))
	for _, s := range m.segments {
		out = append(out, s)
	}
	sort.Slice(out, func(i, j int) bool { return out[i].Key < out[j].Key })
	return out
}

// compactWorker 周期性执行压缩，显式并发与取消控制。
func compactWorker(ctx context.Context, store KVStore, done chan<- struct{}) {
	defer close(done)
	for {
		select {
		case <-ctx.Done():
			return
		default:
		}
		removed, merged, err := store.Compact()
		if err != nil {
			log.Printf("compact error: %v", err)
		} else if removed > 0 || merged > 0 {
			log.Printf("compact removed=%d merged=%d", removed, merged)
		}
		select {
		case <-ctx.Done():
			return
		}
	}
}

func main() {
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()

	store := NewMemStore(1024)
	segs := []Segment{
		{Key: "a", Size: 200, Weight: 1},
		{Key: "b", Size: 300, Weight: 1},
		{Key: "c", Size: 2048, Weight: 2},
		{Key: "d", Size: 100, Weight: 3},
	}
	for _, s := range segs {
		if err := store.Put(s); err != nil {
			log.Fatalf("put error: %v", err)
		}
	}

	done := make(chan struct{})
	go compactWorker(ctx, store, done)
	// 立即执行一次压缩以演示效果。
	if removed, merged, err := store.Compact(); err != nil {
		log.Fatalf("compact error: %v", err)
	} else {
		log.Printf("initial compact removed=%d merged=%d", removed, merged)
	}
	for _, s := range store.Snapshot() {
		fmt.Printf("key=%s size=%d weight=%d\n", s.Key, s.Size, s.Weight)
	}
	cancel()
	<-done
}
