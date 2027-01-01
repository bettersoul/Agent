package main

import (
	"context"
	"errors"
	"fmt"
	"sync"
	"time"
)

// Message 表示智能体间传递的消息
type Message struct {
	From, To string
	Body     string
}

// Bus 是带缓冲的多智能体消息总线，支持优雅关闭
type Bus struct {
	mu     sync.Mutex
	chans  map[string]chan Message
	closed bool
}

func NewBus() *Bus { return &Bus{chans: make(map[string]chan Message)} }

func (b *Bus) Register(name string, buf int) chan Message {
	b.mu.Lock()
	defer b.mu.Unlock()
	if ch, ok := b.chans[name]; ok {
		return ch
	}
	ch := make(chan Message, buf)
	b.chans[name] = ch
	return ch
}

func (b *Bus) Send(ctx context.Context, m Message) error {
	b.mu.Lock()
	ch, ok := b.chans[m.To]
	closed := b.closed
	b.mu.Unlock()
	if closed {
		return errors.New("bus closed")
	}
	if !ok {
		return fmt.Errorf("unknown agent %q", m.To)
	}
	select {
	case ch <- m:
		return nil
	case <-ctx.Done():
		return ctx.Err()
	}
}

func (b *Bus) Close() {
	b.mu.Lock()
	defer b.mu.Unlock()
	if b.closed {
		return
	}
	b.closed = true
	for _, ch := range b.chans {
		close(ch)
	}
}

// Agent 执行循环：从自身通道消费并按规则回复
func Agent(ctx context.Context, b *Bus, name string, fn func(Message) (Message, bool), wg *sync.WaitGroup) {
	defer wg.Done()
	ch := b.Register(name, 8)
	for {
		select {
		case <-ctx.Done():
			return
		case m, ok := <-ch:
			if !ok {
				return
			}
			if reply, send := fn(m); send && reply.To != "" {
				if err := b.Send(ctx, reply); err != nil {
					fmt.Printf("[%s] send err: %v\n", name, err)
				}
			}
		}
	}
}

func main() {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	bus := NewBus()
	var wg sync.WaitGroup

	wg.Add(2)
	// 调度专家：收到任务后转给执行专家
	go Agent(ctx, bus, "planner", func(m Message) (Message, bool) {
		if m.Body == "done" {
			return Message{}, false
		}
		fmt.Printf("[planner] got %q from %s\n", m.Body, m.From)
		return Message{From: "planner", To: "worker", Body: "work:" + m.Body}, true
	}, &wg)
	// 执行专家：完成后回报 planner
	go Agent(ctx, bus, "worker", func(m Message) (Message, bool) {
		fmt.Printf("[worker] got %q from %s\n", m.Body, m.From)
		return Message{From: "worker", To: "planner", Body: "done"}, true
	}, &wg)

	bus.Register("planner", 8)
	if err := bus.Send(ctx, Message{From: "user", To: "planner", Body: "analyze"}); err != nil {
		fmt.Println("send error:", err)
	}
	time.AfterFunc(300*time.Millisecond, func() { bus.Close() })
	wg.Wait()
	fmt.Println("bus shut down cleanly")
}
