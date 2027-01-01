package main

import (
	"container/list"
	"context"
	"errors"
	"fmt"
	"log"
	"sync"
	"time"
)

// ErrNotFound 表示键不存在。
var ErrNotFound = errors.New("key not found")

// entry 是 LRU 链表中的节点值。
type entry struct {
	key string
	val any
}

// LRUCache 是带容量上限的线程安全键值缓存，淘汰策略为最近最少使用。
type LRUCache struct {
	mu       sync.Mutex
	cap      int
	ll       *list.List               // 头部为最近使用
	items    map[string]*list.Element // key -> 链表节点
	hits     int64
	misses   int64
	evicts   int64
}

// NewLRUCache 构造容量为 capacity 的缓存，capacity 必须为正。
func NewLRUCache(capacity int) (*LRUCache, error) {
	if capacity <= 0 {
		return nil, fmt.Errorf("invalid capacity: %d", capacity)
	}
	return &LRUCache{cap: capacity, ll: list.New(), items: make(map[string]*list.Element)}, nil
}

// Get 读取键值，命中时将其提升为最近使用。
func (c *LRUCache) Get(ctx context.Context, key string) (any, error) {
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	c.mu.Lock()
	defer c.mu.Unlock()
	if el, ok := c.items[key]; ok {
		c.ll.MoveToFront(el)
		c.hits++
		return el.Value.(*entry).val, nil
	}
	c.misses++
	return nil, ErrNotFound
}

// Put 写入键值，超出容量时淘汰最久未使用的条目。
func (c *LRUCache) Put(ctx context.Context, key string, val any) error {
	if err := ctx.Err(); err != nil {
		return err
	}
	c.mu.Lock()
	defer c.mu.Unlock()
	if el, ok := c.items[key]; ok {
		el.Value.(*entry).val = val
		c.ll.MoveToFront(el)
		return nil
	}
	el := c.ll.PushFront(&entry{key: key, val: val})
	c.items[key] = el
	if c.ll.Len() > c.cap {
		oldest := c.ll.Back()
		if oldest != nil {
			c.ll.Remove(oldest)
			delete(c.items, oldest.Value.(*entry).key)
			c.evicts++
		}
	}
	return nil
}

// Stats 返回命中、未命中与淘汰次数的快照。
func (c *LRUCache) Stats() (hits, misses, evicts int64, size int) {
	c.mu.Lock()
	defer c.mu.Unlock()
	return c.hits, c.misses, c.evicts, c.ll.Len()
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()

	cache, err := NewLRUCache(2)
	if err != nil {
		log.Fatalf("init cache: %v", err)
	}
	for _, k := range []string{"a", "b", "a", "c"} {
		if err := cache.Put(ctx, k, k+"-val"); err != nil {
			log.Fatalf("put %s: %v", k, err)
		}
	}
	for _, k := range []string{"a", "b", "c"} {
		v, err := cache.Get(ctx, k)
		if errors.Is(err, ErrNotFound) {
			log.Printf("get %s: miss", k)
			continue
		}
		if err != nil {
			log.Fatalf("get %s: %v", k, err)
		}
		log.Printf("get %s: %v", k, v)
	}
	hits, misses, evicts, size := cache.Stats()
	log.Printf("stats: hits=%d misses=%d evicts=%d size=%d", hits, misses, evicts, size)
}
