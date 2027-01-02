package main

import (
	"context"
	"fmt"
	"sort"
	"sync"
	"time"
)

// Doc 表示知识库中的一条文本片段。
type Doc struct {
	ID    string
	Title string
	Text  string
}

// Retriever 是检索器的核心接口，便于替换与测试。
type Retriever interface {
	Retrieve(ctx context.Context, query string, topK int) ([]Doc, error)
}

// RAGRetriever 基于词频重叠的轻量检索实现（模拟向量召回）。
type RAGRetriever struct {
	docs  []Doc
	mu    sync.RWMutex
	score map[string]int // 可观测性：累计查询次数
}

// NewRAGRetriever 构造检索器并预索引关键词。
func NewRAGRetriever(docs []Doc) *RAGRetriever {
	return &RAGRetriever{docs: docs, score: make(map[string]int)}
}

// Retrieve 并发计算分片得分并按分数返回 TopK，支持 context 取消。
func (r *RAGRetriever) Retrieve(ctx context.Context, query string, topK int) ([]Doc, error) {
	r.mu.Lock()
	r.score[query]++
	r.mu.Unlock()
	type scored struct {
		doc Doc
		sel int
	}
	ch := make(chan scored, len(r.docs))
	var wg sync.WaitGroup
	for _, d := range r.docs {
		wg.Add(1)
		go func(d Doc) {
			defer wg.Done()
			select {
			case <-ctx.Done():
				return
			default:
				ch <- scored{doc: d, sel: overlap(query, d.Title+d.Text)}
			}
		}(d)
	}
	wg.Wait()
	close(ch)
	out := make([]scored, 0, len(r.docs))
	for s := range ch {
		out = append(out, s)
	}
	if err := ctx.Err(); err != nil {
		return nil, fmt.Errorf("retrieve canceled: %w", err)
	}
	sort.Slice(out, func(i, j int) bool { return out[i].sel > out[j].sel })
	if topK > len(out) {
		topK = len(out)
	}
	res := make([]Doc, 0, topK)
	for i := 0; i < topK; i++ {
		res = append(res, out[i].doc)
	}
	return res, nil
}

// overlap 计算查询词与文档内容的字符级重叠度（简化相似度）。
func overlap(q, text string) int {
	set := map[rune]bool{}
	for _, c := range text {
		set[c] = true
	}
	n := 0
	for _, c := range q {
		if set[c] {
			n++
		}
	}
	return n
}

func main() {
	docs := []Doc{
		{ID: "1", Title: "Go 并发", Text: "goroutine channel context 并发控制"},
		{ID: "2", Title: "RAG", Text: "检索增强生成 向量召回 知识库"},
		{ID: "3", Title: "资源清理", Text: "defer 关闭 连接 泄漏"},
	}
	r := NewRAGRetriever(docs)
	ctx, cancel := context.WithTimeout(context.Background(), time.Second)
	defer cancel()
	res, err := r.Retrieve(ctx, "检索增强 知识库", 2)
	if err != nil {
		fmt.Println("error:", err)
		return
	}
	for _, d := range res {
		fmt.Printf("[%s] %s -> %s\n", d.ID, d.Title, d.Text)
	}
}
