package main

import (
	"context"
	"fmt"
	"log"
	"sync"
	"time"
)

// Seg 表示一个前缀 KV 缓存分段。
type Seg struct {
	Key   string
	Data  []byte
	Ctime time.Time
}

// Store 定义分段存储接口，便于测试替换。
type Store interface {
	Put(ctx context.Context, s Seg) error
	Compact(ctx context.Context, prefix string) (int, error)
	Get(prefix string) []Seg
}

// MemStore 是线程安全的内存实现，读多写少使用 RWMutex。
type MemStore struct {
	mu   sync.RWMutex
	segs map[string][]Seg
}

// NewMemStore 创建内存存储。
func NewMemStore() *MemStore { return &MemStore{segs: make(map[string][]Seg)} }

// Put 写入一个分段，键相同则追加。
func (m *MemStore) Put(ctx context.Context, s Seg) error {
	select {
	case <-ctx.Done():
		return ctx.Err()
	default:
	}
	if s.Key == "" {
		return fmt.Errorf("empty key")
	}
	m.mu.Lock()
	defer m.mu.Unlock()
	m.segs[s.Key] = append(m.segs[s.Key], s)
	return nil
}

// Compact 将指定前缀下相邻分段合并为一个，返回合并减少的数量。
func (m *MemStore) Compact(ctx context.Context, prefix string) (int, error) {
	m.mu.Lock()
	defer m.mu.Unlock()
	select {
	case <-ctx.Done():
		return 0, ctx.Err()
	default:
	}
	list := m.segs[prefix]
	if len(list) <= 1 {
		return 0, nil
	}
	merged := Seg{Key: prefix, Ctime: time.Now()}
	for _, s := range list {
		merged.Data = append(merged.Data, s.Data...)
	}
	removed := len(list) - 1
	m.segs[prefix] = []Seg{merged}
	return removed, nil
}

// Get 返回前缀下的分段快照副本。
func (m *MemStore) Get(prefix string) []Seg {
	m.mu.RLock()
	defer m.mu.RUnlock()
	src := m.segs[prefix]
	out := make([]Seg, len(src))
	copy(out, src)
	return out
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	store := NewMemStore()

	// 并发写入分段，收集错误。
	var wg sync.WaitGroup
	errCh := make(chan error, 4)
	for i := 0; i < 4; i++ {
		wg.Add(1)
		go func(i int) {
			defer wg.Done()
			errCh <- store.Put(ctx, Seg{Key: "p:", Data: []byte{byte(i)}, Ctime: time.Now()})
		}(i)
	}
	wg.Wait()
	close(errCh)
	for err := range errCh {
		if err != nil {
			log.Fatalf("put failed: %v", err)
		}
	}

	// 合并前计数。
	before := len(store.Get("p:"))
	removed, err := store.Compact(ctx, "p:")
	if err != nil {
		log.Fatalf("compact failed: %v", err)
	}
	after := store.Get("p:")
	fmt.Printf("before=%d removed=%d after=%d bytes=%d\n", before, removed, len(after), len(after[0].Data))
}
