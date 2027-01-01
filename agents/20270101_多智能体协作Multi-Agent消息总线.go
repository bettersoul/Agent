package main

import (
	"context"
	"errors"
	"fmt"
	"log/slog"
	"os"
	"sync"
	"sync/atomic"
	"time"
)

// Message 是智能体之间传递的消息。
type Message struct {
	From, To string
	Payload  string
	Seq      uint64
}

// Bus 提供多智能体之间的消息路由与订阅。
type Bus struct {
	mu       sync.RWMutex
	subs     map[string]chan Message
	seq      atomic.Uint64
	metrics  atomic.Uint64 // 已投递消息数
	log      *slog.Logger
}

// NewBus 创建总线。
func NewBus(log *slog.Logger) *Bus {
	return &Bus{subs: make(map[string]chan Message), log: log}
}

// Subscribe 为智能体注册收件通道，容量固定避免阻塞发送者。
func (b *Bus) Subscribe(agent string, cap int) (<-chan Message, error) {
	b.mu.Lock()
	defer b.mu.Unlock()
	if _, ok := b.subs[agent]; ok {
		return nil, fmt.Errorf("agent %q already subscribed", agent)
	}
	ch := make(chan Message, cap)
	b.subs[agent] = ch
	return ch, nil
}

// Publish 将消息投递至目标智能体，非阻塞，队列满则丢弃并记录。
func (b *Bus) Publish(ctx context.Context, m Message) error {
	b.mu.RLock()
	ch, ok := b.subs[m.To]
	b.mu.RUnlock()
	if !ok {
		return fmt.Errorf("unknown agent %q", m.To)
	}
	m.Seq = b.seq.Add(1)
	select {
	case ch <- m:
		b.metrics.Add(1)
	case <-ctx.Done():
		return ctx.Err()
	default:
		b.log.Warn("queue full, dropping message", "to", m.To, "seq", m.Seq)
	}
	return nil
}

// Close 关闭所有订阅通道，供给 goroutine 退出。
func (b *Bus) Close() {
	b.mu.Lock()
	defer b.mu.Unlock()
	for name, ch := range b.subs {
		close(ch)
		delete(b.subs, name)
	}
}

// RunAgent 启动智能体循环，收到消息后回显给 coordinator，ctx 取消即退出。
func RunAgent(ctx context.Context, b *Bus, name string, wg *sync.WaitGroup) error {
	in, err := b.Subscribe(name, 8)
	if err != nil {
		return err
	}
	wg.Add(1)
	go func() {
		defer wg.Done()
		for {
			select {
			case <-ctx.Done():
				return
			case m, ok := <-in:
				if !ok {
					return
				}
				b.log.Info("agent received", "agent", name, "from", m.From, "seq", m.Seq)
				if m.From != "coordinator" {
					continue
				}
				_ = b.Publish(ctx, Message{From: name, To: "coordinator", Payload: "ack:" + m.Payload})
			}
		}
	}()
	return nil
}

func main() {
	log := slog.New(slog.NewJSONHandler(os.Stdout, &slog.HandlerOptions{Level: slog.LevelInfo}))
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	bus := NewBus(log)
	defer bus.Close()
	var wg sync.WaitGroup
	coord, _ := bus.Subscribe("coordinator", 16)
	for _, a := range []string{"planner", "coder", "reviewer"} {
		if err := RunAgent(ctx, bus, a, &wg); err != nil {
			log.Error("subscribe failed", "agent", a, "err", err)
			os.Exit(1)
		}
	}
	for _, target := range []string{"planner", "coder", "reviewer"} {
		if err := bus.Publish(ctx, Message{From: "coordinator", To: target, Payload: "task"}); err != nil {
			log.Error("publish failed", "to", target, "err", err)
		}
	}
	received := 0
	for received < 3 {
		select {
		case m, ok := <-coord:
			if !ok {
				log.Warn("coordinator channel closed")
				goto done
			}
			log.Info("coordinator got", "from", m.From, "payload", m.Payload)
			received++
		case <-ctx.Done():
			if !errors.Is(ctx.Err(), context.DeadlineExceeded) {
				log.Error("context error", "err", ctx.Err())
			}
			goto done
		}
	}
done:
	cancel()
	wg.Wait()
	log.Info("bus summary", "delivered", bus.metrics.Load())
}
