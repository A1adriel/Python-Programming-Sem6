"""
Sanic REST API — асинхронный фреймворк (asyncio).

/cpu        — блокирующий CPU-расчёт выполняется прямо в event loop (ПЛОХО).
/cpu_fixed  — задача вынесена в ProcessPoolExecutor через loop.run_in_executor
              (event loop НЕ блокируется → сервер продолжает обрабатывать запросы).
"""

import asyncio
import time
from concurrent.futures import ProcessPoolExecutor

from sanic import Sanic
from sanic.response import json as sanic_json

app = Sanic("sanic_benchmark")

N = 10_000_000
_executor = ProcessPoolExecutor(max_workers=1)


def _cpu_task(n: int) -> int:
    """Чистая CPU-задача — суммирование чисел от 0 до n-1."""
    return sum(range(n))


# ──────────────────────────────────────────
# Блокирующий эндпоинт
# ──────────────────────────────────────────
@app.route("/cpu")
async def cpu(request):
    """
    Вычисление выполняется синхронно внутри корутины.
    Пока идёт sum(range(N)), event loop ЗАМОРОЖЕН — все остальные
    запросы ждут. Это антипаттерн для asyncio-фреймворков.
    """
    t0 = time.perf_counter()
    result = _cpu_task(N)          # блокирует event loop!
    elapsed = time.perf_counter() - t0
    return sanic_json({
        "framework": "sanic",
        "endpoint": "/cpu",
        "result": result,
        "elapsed_ms": round(elapsed * 1000, 2),
        "warning": "Event loop was BLOCKED during computation.",
    })


# ──────────────────────────────────────────
# Неблокирующий эндпоинт (правильный подход)
# ──────────────────────────────────────────
@app.route("/cpu_fixed")
async def cpu_fixed(request):
    """
    Вычисление передаётся в ProcessPoolExecutor.
    loop.run_in_executor возвращает awaitable — event loop НЕ блокируется,
    сервер продолжает принимать другие запросы во время вычисления.
    """
    loop = asyncio.get_event_loop()
    t0 = time.perf_counter()
    result = await loop.run_in_executor(_executor, _cpu_task, N)
    elapsed = time.perf_counter() - t0
    return sanic_json({
        "framework": "sanic",
        "endpoint": "/cpu_fixed",
        "result": result,
        "elapsed_ms": round(elapsed * 1000, 2),
        "note": "Task offloaded via loop.run_in_executor (ProcessPoolExecutor).",
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, workers=1, access_log=False)
