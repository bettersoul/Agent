package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"sync"
	"time"
)

// MemoryItem 表示一条记忆：短期记忆用于会话内，长期记忆用于跨会话。
type MemoryItem struct {
	ID        string    `json:"id"`
	Content   string    `json:"content"`
	CreatedAt time.Time `json:"created_at"`
	TTL       time.Duration `json:"ttl,omitempty"`
	LongTerm  bool      `json:"long_term"`
}

// MemoryStore 是线程安全的记忆存储接口。
type MemoryStore interface {
	Put(ctx context.Context, item MemoryItem) error
	Query(ctx context.Context, longTerm bool) ([]MemoryItem, error)
	Promote(ctx context.Context, id string) error
	Close() error
}

// InMemoryStore 是一个带短期过期回收与长期保存的内存实现。
type InMemoryStore struct {
	mu     sync.RWMutex
	short  map[string]MemoryItem
	long   map[string]MemoryItem
	hits   int64 // 可观测性：查询命中计数
	closed bool
}

func NewInMemoryStore() *InMemoryStore {
	return &InMemoryStore{short: map[string]MemoryItem{}, long: map[string]MemoryItem{}}
}

func (s *InMemoryStore) Put(ctx context.Context, it MemoryItem) error {
	if err := ctx.Err(); err != nil {
		return err
	}
	if it.ID == "" {
		return errors.New("memory id is required")
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	if s.closed {
		return errors.New("store closed")
	}
	if it.LongTerm {
		s.long[it.ID] = it
	} else {
		s.short[it.ID] = it
	}
	return nil
}

func (s *InMemoryStore) Query(ctx context.Context, longTerm bool) ([]MemoryItem, error) {
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	s.mu.RLock()
	defer s.mu.RUnlock()
	src := s.short
	now := time.Now()
	if longTerm {
		src = s.long
	}
	out := make([]MemoryItem, 0, len(src))
	for _, it := range src {
		if !longTerm && it.TTL > 0 && now.After(it.CreatedAt.Add(it.TTL)) {
			continue // 短期记忆已过期
		}
		out = append(out, it)
	}
	return out, nil
}

// Promote 将一条短期记忆提升为长期记忆。
func (s *InMemoryStore) Promote(ctx context.Context, id string) error {
	s.mu.Lock()
	defer s.mu.Unlock()
	it, ok := s.short[id]
	if !ok {
		return fmt.Errorf("short memory %q not found", id)
	}
	it.LongTerm = true
	s.long[id] = it
	delete(s.short, id)
	s.hits++
	return nil
}

func (s *InMemoryStore) Close() error {
	s.mu.Lock()
	defer s.mu.Unlock()
	s.closed = true
	return nil
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()

	store := NewInMemoryStore()
	defer func() { _ = store.Close() }()

	items := []MemoryItem{
		{ID: "s1", Content: "user prefers dark mode", CreatedAt: time.Now(), TTL: time.Hour},
		{ID: "s2", Content: "temporary scratch note", CreatedAt: time.Now(), TTL: time.Millisecond},
		{ID: "l1", Content: "project uses Go 1.22", CreatedAt: time.Now(), LongTerm: true},
	}
	for _, it := range items {
		if err := store.Put(ctx, it); err != nil {
			fmt.Fprintln(os.Stderr, "put error:", err)
			os.Exit(1)
		}
	}

	if err := store.Promote(ctx, "s1"); err != nil {
		fmt.Fprintln(os.Stderr, "promote error:", err)
		os.Exit(1)
	}

	short, err := store.Query(ctx, false)
	if err != nil {
		fmt.Fprintln(os.Stderr, "query error:", err)
		os.Exit(1)
	}
	long, err := store.Query(ctx, true)
	if err != nil {
		fmt.Fprintln(os.Stderr, "query error:", err)
		os.Exit(1)
	}

	report := map[string]any{
		"short_memory_count": len(short),
		"long_memory_count":  len(long),
		"long_entries":       long,
	}
	enc := json.NewEncoder(os.Stdout)
	enc.SetIndent("", "  ")
	if err := enc.Encode(report); err != nil {
		fmt.Fprintln(os.Stderr, "encode error:", err)
		os.Exit(1)
	}
}
