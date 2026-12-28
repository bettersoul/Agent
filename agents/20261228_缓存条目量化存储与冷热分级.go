package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"sync"
	"time"
)

// Tier 表示缓存冷热等级。
type Tier int

const (
	Cold Tier = iota
	Warm
	Hot
)

// Entry 量化存储条目：值大小、访问次数与最近访问时间。
type Entry struct {
	Key       string
	Value     []byte
	Hits      int
	LastTouch time.Time
	Tier      Tier
}

// Store 为并发安全的量化缓存，按命中次数升降级。
type Store struct {
	mu        sync.RWMutex
	items     map[string]*Entry
	capacity  int
	totalSize int
	hotQuota  int // 热层容量占比
}

// NewStore 创建缓存并预热配额。
func NewStore(capacity, hotQuota int) (*Store, error) {
	if capacity <= 0 || hotQuota < 0 || hotQuota > capacity {
		return nil, errors.New("invalid store capacity or hot quota")
	}
	return &Store{items: make(map[string]*Entry), capacity: capacity, hotQuota: hotQuota}, nil
}

// Get 读取条目并提升热度；未命中返回 nil。
func (s *Store) Get(key string) *Entry {
	s.mu.Lock()
	defer s.mu.Unlock()
	e, ok := s.items[key]
	if !ok {
		return nil
	}
	e.Hits++
	e.LastTouch = time.Now()
	if e.Hits >= 5 {
		e.Tier = Hot
	} else if e.Hits >= 2 {
		e.Tier = Warm
	}
	return e
}

// Put 写入条目，超限时驱逐最冷条目，并返回被驱逐的键。
func (s *Store) Put(key string, value []byte) (string, error) {
	if len(value) > s.capacity {
		return "", fmt.Errorf("value size %d exceeds capacity %d", len(value), s.capacity)
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	if old, ok := s.items[key]; ok {
		s.totalSize -= len(old.Value)
	}
	s.items[key] = &Entry{Key: key, Value: append([]byte(nil), value...), LastTouch: time.Now(), Tier: Cold}
	s.totalSize += len(value)
	evicted := ""
	for s.totalSize > s.capacity {
		evicted = s.evictLocked()
		if evicted == "" {
			break
		}
	}
	return evicted, nil
}

// evictLocked 驱逐最冷条目，调用方须持锁。
func (s *Store) evictLocked() string {
	var victim *Entry
	for _, e := range s.items {
		if e.Tier == Hot && s.hotQuota > 0 {
			continue
		}
		if victim == nil || e.Tier < victim.Tier || (e.Tier == victim.Tier && e.LastTouch.Before(victim.LastTouch)) {
			victim = e
		}
	}
	if victim == nil {
		return ""
	}
	delete(s.items, victim.Key)
	s.totalSize -= len(victim.Value)
	return victim.Key
}

// Stats 输出分层指标，便于观测。
func (s *Store) Stats() (cold, warm, hot, size int) {
	s.mu.RLock()
	defer s.mu.RUnlock()
	for _, e := range s.items {
		switch e.Tier {
		case Cold:
			cold++
		case Warm:
			warm++
		case Hot:
			hot++
		}
	}
	return cold, warm, hot, s.totalSize
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	store, err := NewStore(64, 16)
	if err != nil {
		log.Fatalf("create store: %v", err)
	}
	done := make(chan struct{})
	go func() {
		defer close(done)
		for i := 0; i < 200; i++ {
			select {
			case <-ctx.Done():
				return
			default:
			}
			key := fmt.Sprintf("k%d", i%10)
			if _, err := store.Put(key, []byte(key)); err != nil {
				log.Printf("put %s: %v", key, err)
				continue
			}
			for j := 0; j < i%6; j++ {
				store.Get(key)
			}
		}
	}()
	<-done
	cold, warm, hot, size := store.Stats()
	log.Printf("cache stats: cold=%d warm=%d hot=%d totalSize=%d", cold, warm, hot, size)
}
