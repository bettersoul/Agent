package main

import (
	"context"
	"fmt"
	"log"
	"sync"
	"time"
)

// MemoryRecord 表示一条记忆，带时间戳与重要度评分。
type MemoryRecord struct {
	Key       string
	Value     string
	CreatedAt time.Time
	Weight    float64
}

// MemoryStore 定义短期/长期记忆的存储接口，便于替换实现与测试。
type MemoryStore interface {
	Put(ctx context.Context, rec MemoryRecord) error
	Get(ctx context.Context, key string) (MemoryRecord, bool, error)
}

// ShortTermMemory 为带 TTL 的并发安全内存缓存。
type ShortTermMemory struct {
	mu   sync.RWMutex
	data map[string]MemoryRecord
	ttl  time.Duration
}

func NewShortTermMemory(ttl time.Duration) *ShortTermMemory {
	return &ShortTermMemory{data: make(map[string]MemoryRecord), ttl: ttl}
}

func (m *ShortTermMemory) Put(ctx context.Context, rec MemoryRecord) error {
	if err := ctx.Err(); err != nil {
		return fmt.Errorf("short-term put canceled: %w", err)
	}
	m.mu.Lock()
	defer m.mu.Unlock()
	m.data[rec.Key] = rec
	return nil
}

func (m *ShortTermMemory) Get(ctx context.Context, key string) (MemoryRecord, bool, error) {
	if err := ctx.Err(); err != nil {
		return MemoryRecord{}, false, fmt.Errorf("short-term get canceled: %w", err)
	}
	m.mu.RLock()
	rec, ok := m.data[key]
	m.mu.RUnlock()
	if !ok {
		return MemoryRecord{}, false, nil
	}
	if time.Since(rec.CreatedAt) > m.ttl { // 过期即淘汰，模拟短期遗忘
		m.mu.Lock()
		delete(m.data, key)
		m.mu.Unlock()
		return MemoryRecord{}, false, nil
	}
	return rec, true, nil
}

// LongTermMemory 为永久保存的记忆存储，仅保留高重要度记录。
type LongTermMemory struct {
	mu          sync.RWMutex
	data        map[string]MemoryRecord
	minWeight   float64
	evictedKeys int
}

func NewLongTermMemory(minWeight float64) *LongTermMemory {
	return &LongTermMemory{data: make(map[string]MemoryRecord), minWeight: minWeight}
}

func (m *LongTermMemory) Put(ctx context.Context, rec MemoryRecord) error {
	if err := ctx.Err(); err != nil {
		return fmt.Errorf("long-term put canceled: %w", err)
	}
	if rec.Weight < m.minWeight { // 低权重记忆不进入长期存储
		return nil
	}
	m.mu.Lock()
	defer m.mu.Unlock()
	m.data[rec.Key] = rec
	return nil
}

func (m *LongTermMemory) Get(ctx context.Context, key string) (MemoryRecord, bool, error) {
	if err := ctx.Err(); err != nil {
		return MemoryRecord{}, false, fmt.Errorf("long-term get canceled: %w", err)
	}
	m.mu.RLock()
	defer m.mu.RUnlock()
	rec, ok := m.data[key]
	return rec, ok, nil
}

// AgentMemory 协调短期与长期记忆：写入两者，读取时先短期后长期。
type AgentMemory struct {
	short ShortTermMemory
	long  *LongTermMemory
	hits  int
	miss  int
	mu    sync.Mutex
}

func NewAgentMemory(ttl time.Duration, minWeight float64) *AgentMemory {
	return &AgentMemory{short: *NewShortTermMemory(ttl), long: NewLongTermMemory(minWeight)}
}

func (a *AgentMemory) Remember(ctx context.Context, rec MemoryRecord) error {
	if err := a.short.Put(ctx, rec); err != nil {
		return err
	}
	return a.long.Put(ctx, rec)
}

func (a *AgentMemory) Recall(ctx context.Context, key string) (MemoryRecord, bool) {
	if rec, ok, err := a.short.Get(ctx, key); err == nil && ok {
		a.mu.Lock()
		a.hits++
		a.mu.Unlock()
		return rec, true
	}
	if rec, ok, err := a.long.Get(ctx, key); err == nil && ok {
		a.mu.Lock()
		a.hits++
		a.mu.Unlock()
		return rec, true
	}
	a.mu.Lock()
	a.miss++
	a.mu.Unlock()
	return MemoryRecord{}, false
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	mem := NewAgentMemory(100*time.Millisecond, 0.5)
	records := []MemoryRecord{
		{Key: "user_name", Value: "Alice", CreatedAt: time.Now(), Weight: 0.9},
		{Key: "temp_note", Value: "临时上下文", CreatedAt: time.Now(), Weight: 0.2},
	}
	for _, r := range records {
		if err := mem.Remember(ctx, r); err != nil {
			log.Printf("remember %s failed: %v", r.Key, err)
			continue
		}
		log.Printf("stored key=%s weight=%.2f", r.Key, r.Weight)
	}
	time.Sleep(150 * time.Millisecond) // 等待短期记忆过期
	if rec, ok := mem.Recall(ctx, "user_name"); ok {
		log.Printf("recall hit: %s=%s", rec.Key, rec.Value)
	} else {
		log.Printf("recall user_name missed")
	}
	if _, ok := mem.Recall(ctx, "temp_note"); !ok {
		log.Printf("recall temp_note missed (expired and low weight)")
	}
	mem.mu.Lock()
	hits, miss := mem.hits, mem.miss
	mem.mu.Unlock()
	fmt.Printf("metrics hits=%d miss=%d evicted=%d\n", hits, miss, mem.long.evictedKeys)
}
