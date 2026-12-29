package main

import (
	"context"
	"fmt"
	"sort"
	"sync"
	"time"
)

// MemoryItem 表示一条记忆，带重要度与访问计数，用于短期/长期分层。
type MemoryItem struct {
	Key        string
	Value      string
	Importance float64
	Hits       int
	CreatedAt  time.Time
}

// Memory 是并发安全的短期+长期记忆管理接口。
type Memory interface {
	Put(ctx context.Context, key, value string, importance float64) error
	Get(ctx context.Context, key string) (string, bool)
	Promote(ctx context.Context)
	Snapshot() []MemoryItem
}

// MemStore 实现 Memory：短期容量有限，超出时按分数晋升到长期或淘汰。
type MemStore struct {
	mu       sync.RWMutex
	short    map[string]*MemoryItem
	long     map[string]*MemoryItem
	shortMax int
	promote  float64 // 晋升阈值
}

// NewMemStore 构造记忆仓库，shortMax 为短期容量上限。
func NewMemStore(shortMax int, promote float64) *MemStore {
	return &MemStore{short: map[string]*MemoryItem{}, long: map[string]*MemoryItem{}, shortMax: shortMax, promote: promote}
}

// score 计算记忆分数：重要度 + 访问热度，用于晋升/淘汰决策。
func (m *MemStore) score(it *MemoryItem) float64 { return it.Importance + 0.1*float64(it.Hits) }

// Put 写入记忆；优先更新已有条目，否则放入短期记忆。
func (m *MemStore) Put(ctx context.Context, key, value string, importance float64) error {
	if err := ctx.Err(); err != nil {
		return fmt.Errorf("put %q: %w", key, err)
	}
	if key == "" {
		return fmt.Errorf("put: empty key")
	}
	m.mu.Lock()
	defer m.mu.Unlock()
	if it, ok := m.short[key]; ok {
		it.Value, it.Importance = value, importance
		return nil
	}
	if it, ok := m.long[key]; ok {
		it.Value, it.Importance = value, importance
		return nil
	}
	m.short[key] = &MemoryItem{Key: key, Value: value, Importance: importance, CreatedAt: time.Now()}
	if len(m.short) > m.shortMax {
		m.promoteLocked()
	}
	return nil
}

// Get 读取记忆并累加访问计数（短期优先，其次长期）。
func (m *MemStore) Get(ctx context.Context, key string) (string, bool) {
	if ctx.Err() != nil {
		return "", false
	}
	m.mu.Lock()
	defer m.mu.Unlock()
	if it, ok := m.short[key]; ok {
		it.Hits++
		return it.Value, true
	}
	if it, ok := m.long[key]; ok {
		it.Hits++
		return it.Value, true
	}
	return "", false
}

// Promote 触发一次分层整理。
func (m *MemStore) Promote(ctx context.Context) {
	if ctx.Err() != nil {
		return
	}
	m.mu.Lock()
	defer m.mu.Unlock()
	m.promoteLocked()
}

// promoteLocked 将高分记忆晋升到长期，低分记忆淘汰，需持有写锁。
func (m *MemStore) promoteLocked() {
	items := make([]*MemoryItem, 0, len(m.short))
	for _, it := range m.short {
		items = append(items, it)
	}
	sort.Slice(items, func(i, j int) bool { return m.score(items[i]) > m.score(items[j]) })
	keep := m.shortMax
	for i, it := range items {
		if i < keep {
			continue
		}
		if m.score(it) >= m.promote {
			m.long[it.Key] = it
		}
		delete(m.short, it.Key)
	}
}

// Snapshot 返回短期与长期记忆的合并快照，供观测与测试。
func (m *MemStore) Snapshot() []MemoryItem {
	m.mu.RLock()
	defer m.mu.RUnlock()
	out := make([]MemoryItem, 0, len(m.short)+len(m.long))
	for _, it := range m.short {
		out = append(out, *it)
	}
	for _, it := range m.long {
		out = append(out, *it)
	}
	return out
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	store := NewMemStore(2, 0.8)
	for i := 0; i < 4; i++ {
		key := fmt.Sprintf("k%d", i)
		if err := store.Put(ctx, key, fmt.Sprintf("v%d", i), float64(i)/3); err != nil {
			fmt.Println("put error:", err)
		}
	}
	if v, ok := store.Get(ctx, "k3"); ok {
		fmt.Println("get k3:", v)
	}
	store.Promote(ctx)
	for _, it := range store.Snapshot() {
		fmt.Printf("item key=%s value=%s hits=%d score=%.2f\n", it.Key, it.Value, it.Hits, store.score(&it))
	}
}
