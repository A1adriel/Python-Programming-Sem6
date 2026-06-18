"""
Tornado REST API — асинхронный фреймворк (собственный event loop / asyncio).

/cpu        — блокирующий CPU-расчёт в coroutine-обработчике (ПЛОХО).
/cpu_fixed  — задача вынесена в ThreadPoolExecutor через asyncio.to_thread
              (Tornado 6+ работает поверх asyncio).
"""

import asyncio
import time
from concurrent.futures import ProcessPoolExecutor

import tornado.ioloop
import tornado.web

N = 10_000_000
_executor = ProcessPoolExecutor(max_workers=1)


def _cpu_task(n: int) -> int:
    """Чистая CPU-задача — суммирование чисел от 0 до n-1."""
    return sum(range(n))


# ──────────────────────────────────────────
# Блокирующий обработчик
# ──────────────────────────────────────────
class CpuHandler(tornado.web.RequestHandler):
    async def get(self):
        """
        Блокирующий вызов: sum(range(N)) выполняется в asyncio event loop,
        замораживая его на время вычисления.
        """
        t0 = time.perf_counter()
        result = _cpu_task(N)
        elapsed = time.perf_counter() - t0
        self.set_header("Content-Type", "application/json")
        import json
        self.write(json.dumps({
            "framework": "tornado",
            "endpoint": "/cpu",
            "result": result,
            "elapsed_ms": round(elapsed * 1000, 2),
            "warning": "Event loop was BLOCKED during computation.",
        }))


# ──────────────────────────────────────────
# Неблокирующий обработчик
# ──────────────────────────────────────────
class CpuFixedHandler(tornado.web.RequestHandler):
    async def get(self):
        """
        Правильный подход: задача передаётся в ProcessPoolExecutor через
        loop.run_in_executor. Event loop свободен — Tornado продолжает
        обрабатывать входящие соединения.
        """
        loop = asyncio.get_event_loop()
        t0 = time.perf_counter()
        result = await loop.run_in_executor(_executor, _cpu_task, N)
        elapsed = time.perf_counter() - t0
        self.set_header("Content-Type", "application/json")
        import json
        self.write(json.dumps({
            "framework": "tornado",
            "endpoint": "/cpu_fixed",
            "result": result,
            "elapsed_ms": round(elapsed * 1000, 2),
            "note": "Task offloaded via loop.run_in_executor (ProcessPoolExecutor).",
        }))


def make_app():
    return tornado.web.Application([
        (r"/cpu", CpuHandler),
        (r"/cpu_fixed", CpuFixedHandler),
    ])


if __name__ == "__main__":
    app = make_app()
    app.listen(5002)
    print("Tornado listening on :5002")
    tornado.ioloop.IOLoop.current().start()
