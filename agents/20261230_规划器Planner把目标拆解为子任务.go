package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"sync"
	"time"
)

// Goal 表示待拆解的目标
type Goal struct {
	ID string
	Text string
}

// SubTask 表示拆解出的子任务
type SubTask struct {
	GoalID string
	Index  int
	Text   string
}

// Planner 定义规划器接口：把目标拆解为子任务
type Planner interface {
	Plan(ctx context.Context, g Goal) ([]SubTask, error)
}

// SimplePlanner 基于分隔符的简单规划器实现
type SimplePlanner struct {
	Delimiter string
	Timeout   time.Duration
}

// Plan 按分隔符切分目标文本为子任务，显式检查上下文与超时
func (p *SimplePlanner) Plan(ctx context.Context, g Goal) ([]SubTask, error) {
	if g.Text == "" {
		return nil, errors.New("goal text is empty")
	}
	sub, cancel := context.WithTimeout(ctx, p.Timeout)
	defer cancel()
	select {
	case <-sub.Done():
		return nil, fmt.Errorf("plan timeout: %w", sub.Err())
	default:
	}
	parts := splitNonEmpty(g.Text, p.Delimiter)
	if len(parts) == 0 {
		return nil, fmt.Errorf("no subtasks produced for goal %s", g.ID)
	}
	out := make([]SubTask, 0, len(parts))
	for i, s := range parts {
		out = append(out, SubTask{GoalID: g.ID, Index: i, Text: s})
	}
	return out, nil
}

// splitNonEmpty 按分隔符切分并过滤空白片段
func splitNonEmpty(s, delim string) []string {
	var res []string
	cur := ""
	for _, r := range s {
		if string(r) == delim {
			if cur != "" {
				res = append(res, cur)
			}
			cur = ""
			continue
		}
		cur += string(r)
	}
	if cur != "" {
		res = append(res, cur)
	}
	return res
}

func main() {
	// 2026-12-30 演示：将多个目标并发交给规划器拆解
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	planner := &SimplePlanner{Delimiter: ";", Timeout: 2 * time.Second}
	goals := []Goal{{"g1", "读取配置;校验参数;启动服务"}, {"g2", "构建镜像;推送仓库;部署"}}
	var wg sync.WaitGroup
	results := make(chan []SubTask, len(goals))
	errs := make(chan error, len(goals))
	for _, g := range goals {
		wg.Add(1)
		go func(g Goal) {
			defer wg.Done()
			tasks, err := planner.Plan(ctx, g)
			if err != nil {
				errs <- fmt.Errorf("plan %s: %w", g.ID, err)
				return
			}
			results <- tasks
		}(g)
	}
	wg.Wait()
	close(results)
	close(errs)
	for err := range errs {
		log.Printf("ERROR: %v", err)
	}
	for tasks := range results {
		for _, t := range tasks {
			log.Printf("SUBTASK goal=%s index=%d text=%q", t.GoalID, t.Index, t.Text)
		}
	}
}
