"""
Flask REST API — синхронный фреймворк (WSGI).

/cpu        — блокирующий CPU-расчёт (суммирование 10 млн чисел).
/cpu_fixed  — «исправленный» вариант: вынос задачи в ProcessPoolExecutor.
              Flask работает в WSGI-потоке, поэтому async-цикл запускать нельзя
              напрямую; вместо этого мы используем concurrent.futures.
              В production это решается через Celery / RQ, но для демонстрации
              принципа ProcessPoolExecutor достаточен.
"""

from flask import Flask, jsonify
from concurrent.futures import ProcessPoolExecutor
import time

app = Flask(__name__)

# Один глобальный пул — создаётся при старте воркера
_executor = ProcessPoolExecutor(max_workers=1)

N = 10_000_000  # число итераций (одинаково во всех фреймворках)


def _cpu_task(n: int) -> int:
    """Чистая CPU-задача без I/O — суммирование чисел от 0 до n-1."""
    return sum(range(n))


# ──────────────────────────────────────────
# Блокирующий эндпоинт
# ──────────────────────────────────────────
@app.route("/cpu")
def cpu():
    t0 = time.perf_counter()
    result = _cpu_task(N)
    elapsed = time.perf_counter() - t0
    return jsonify({"result": result, "elapsed_ms": round(elapsed * 1000, 2)})


# ──────────────────────────────────────────
# «Исправленный» эндпоинт
# ──────────────────────────────────────────
@app.route("/cpu_fixed")
def cpu_fixed():
    """
    Для синхронного Flask истинный неблокирующий вызов недостижим в рамках
    одного WSGI-потока, однако мы можем передать задачу в отдельный процесс
    и дождаться Future.result() — это освобождает GIL и не нагружает
    текущий поток вычислениями.

    Практическое ограничение: .result() всё равно блокирует WSGI-поток,
    поэтому выигрыш виден лишь при использовании нескольких воркеров Gunicorn.
    Полноценная асинхронность требует асинхронного фреймворка (Sanic / Tornado).
    """
    t0 = time.perf_counter()
    future = _executor.submit(_cpu_task, N)
    result = future.result()          # ждём завершения в пуле процессов
    elapsed = time.perf_counter() - t0
    return jsonify({
        "result": result,
        "elapsed_ms": round(elapsed * 1000, 2),
        "note": "Task offloaded to ProcessPoolExecutor (separate process).",
    })


if __name__ == "__main__":
    # Для ручного запуска без gunicorn (однопоточный dev-сервер)
    app.run(host="0.0.0.0", port=5000, threaded=False)
