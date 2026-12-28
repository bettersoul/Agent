"""
Go 并发工作池限流器的调度控制
Auto-generated module skeleton.
"""

"""Go 并发工作池限流器的调度控制（Python 参考实现），日期标记 2026-12-28。"""

from __future__ import annotations

import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Callable, Iterable, List, Optional


@dataclass(frozen=True)
class Metrics:
    """调度指标快照。"""

    submitted: int = 0
    completed: int = 0
    failed: int = 0
    rejected: int = 0
    inflight: int = 0


class ConcurrentPool:
    """带并发上限与失败计数的限流调度池。

    通过信号量控制同时执行的任务数，超过 worker 上限的提交会被拒绝，
    异常任务计入 failed 但不阻塞其余任务。
    """

    def __init__(self, workers: int = 4, max_inflight: Optional[int] = None) -> None:
        if workers <= 0:
            raise ValueError("workers must be positive")
        self._workers = workers
        self._sem = threading.Semaphore(max_inflight or workers)
        self._lock = threading.Lock()
        self._metrics = Metrics()
        self._pool = ThreadPoolExecutor(max_workers=workers)

    def submit(self, fn: Callable[[], object]) -> bool:
        """非阻塞提交任务；超出限流上限时返回 False 并计入 rejected。"""
        if not self._sem.acquire(blocking=False):
            with self._lock:
                self._metrics = self._replace(self._metrics, rejected=self._metrics.rejected + 1)
            return False
        with self._lock:
            self._metrics = self._replace(
                self._metrics,
                submitted=self._metrics.submitted + 1,
                inflight=self._metrics.inflight + 1,
            )
        self._pool.submit(self._run, fn)
        return True

    def _run(self, fn: Callable[[], object]) -> None:
        try:
            fn()
            ok = True
        except Exception:  # noqa: BLE001 - 调度器需隔离任务异常
            ok = False
        finally:
            self._sem.release()
            with self._lock:
                m = self._metrics
                self._metrics = self._replace(
                    m,
                    completed=m.completed + (1 if ok else 0),
                    failed=m.failed + (0 if ok else 1),
                    inflight=m.inflight - 1,
                )

    @staticmethod
    def _replace(m: Metrics, **kw: int) -> Metrics:
        return Metrics(**{**m.__dict__, **kw})

    def shutdown(self, wait: bool = True) -> None:
        """关闭线程池并等待在途任务结束。"""
        self._pool.shutdown(wait=wait)

    def snapshot(self) -> Metrics:
        """返回当前指标快照（线程安全）。"""
        with self._lock:
            return self._metrics


if __name__ == "__main__":
    pool = ConcurrentPool(workers=3, max_inflight=3)
    tasks: List[Callable[[], object]] = [
        (lambda i=i: time.sleep(0.05) or print(f"task {i} done")) for i in range(8)
    ]
    accepted = sum(pool.submit(t) for t in tasks)
    pool.shutdown()
    print(f"accepted={accepted} metrics={pool.snapshot()}")
