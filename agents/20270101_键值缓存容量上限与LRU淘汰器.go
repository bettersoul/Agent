package main

import (
	"container/list"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"sync"
	"time"
)

// Stats 记录缓存可观测指标（命中、未命中、淘汰次数）。
type Stats struct {
	Hits      int64 `json:"hits"`
	Misses    int64 `json:"misses"`
	Evictions int64 `json:"evictions"`
	Entries   int   `json:"entries"`
}

// Cache 是带容量上限的并发安全 LRU 键值缓存。
type Cache struct {
	mu       sync.Mutex
	cap      int
	ll       *list.List               // 头部为最近使用
	items    map[string]*list.Element // 键 -> 元素
	stats    Stats
}

type entry struct {
	key   string
	value any
}

// NewCache 创建容量为 capacity 的 LRU 缓存。
func NewCache(capacity int) (*Cache, error) {
	if capacity <= 0 {
		return nil, errors.New("capacity must be positive")
	}
	return &Cache{cap: capacity, ll: list.New(), items: make(map[string]*list.Element)}, nil
}

// Get 查询键值，命中时把条目提升为最近使用。
func (c *Cache) Get(key string) (any, bool) {
	c.mu.Lock()
	defer c.mu.Unlock()
	if el, ok := c.items[key]; ok {
		c.ll.MoveToFront(el)
		c.stats.Hits++
		return el.Value.(*entry).value, true
	}
	c.stats.Misses++
	return nil, false
}

// Put 写入键值，超容量时淘汰最久未使用的条目。
func (c *Cache) Put(key string, value any) {
	c.mu.Lock()
	defer c.mu.Unlock()
	if el, ok := c.items[key]; ok {
		el.Value.(*entry).value = value
		c.ll.MoveToFront(el)
		return
	}
	el := c.ll.PushFront(&entry{key: key, value: value})
	c.items[key] = el
	if c.ll.Len() > c.cap {
		oldest := c.ll.Back()
		if oldest != nil {
			c.ll.Remove(oldest)
			delete(c.items, oldest.Value.(*entry).key)
			c.stats.Evictions++
		}
	}
}

// Snapshot 返回当前统计信息的副本。
func (c *Cache) Snapshot() Stats {
	c.mu.Lock()
	defer c.mu.Unlock()
	s := c.stats
	s.Entries = c.ll.Len()
	return s
}

// runWorkers 启动并发写入/读取任务，并在 context 取消时安全退出。
func runWorkers(ctx context.Context, c *Cache, n int) <-chan struct{} {
	done := make(chan struct{})
	var wg sync.WaitGroup
	for i := 0; i < n; i++ {
		wg.Add(1)
		go func(id int) {
			defer wg.Done()
			for j := 0; ; j++ {
				select {
				case <-ctx.Done():
					return
				default:
				}
				k := fmt.Sprintf("k-%d-%d", id, j%10)
				c.Put(k, id*100+j)
				_, _ = c.Get(k)
				time.Sleep(5 * time.Millisecond)
			}
		}(i)
	}
	go func() { wg.Wait(); close(done) }()
	return done
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 200*time.Millisecond)
	defer cancel()

	c, err := NewCache(16)
	if err != nil {
		fmt.Fprintln(os.Stderr, "init cache:", err)
		os.Exit(1)
	}
	<-runWorkers(ctx, c, 4)

	// 结构化输出可观测指标。
	out, err := json.MarshalIndent(c.Snapshot(), "", "  ")
	if err != nil {
		fmt.Fprintln(os.Stderr, "marshal stats:", err)
		os.Exit(1)
	}
	fmt.Println(string(out))
}
