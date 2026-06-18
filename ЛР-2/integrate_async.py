"""
Итерации 2 и 3 — потоки и процессы.
Запуск: python integrate_async.py
"""

import math
import timeit
import concurrent.futures as ftres
from functools import partial
from typing import Callable

from integrate import integrate


def integrate_threads(
    f: Callable[[float], float],
    a: float,
    b: float,
    *,
    n_jobs: int = 2,
    n_iter: int = 1000,
) -> float:
    """Интеграл через потоки (ThreadPoolExecutor).

    Args:
        f: Интегрируемая функция.
        a: Левая граница.
        b: Правая граница.
        n_jobs: Количество потоков.
        n_iter: Суммарное число итераций.

    Returns:
        Приближённое значение интеграла.

    Note:
        Из-за GIL потоки не дают ускорения для CPU-bound задач.
    """
    with ftres.ThreadPoolExecutor(max_workers=n_jobs) as executor:
        spawn = partial(executor.submit, integrate, f, n_iter=n_iter // n_jobs)
        step = (b - a) / n_jobs
        fs = [spawn(a + i * step, a + (i + 1) * step) for i in range(n_jobs)]
        return sum(f.result() for f in ftres.as_completed(fs))


def integrate_processes(
    f: Callable[[float], float],
    a: float,
    b: float,
    *,
    n_jobs: int = 2,
    n_iter: int = 1000,
) -> float:
    """Интеграл через процессы (ProcessPoolExecutor).

    Args:
        f: Интегрируемая функция (должна быть picklable).
        a: Левая граница.
        b: Правая граница.
        n_jobs: Количество процессов.
        n_iter: Суммарное число итераций.

    Returns:
        Приближённое значение интеграла.
    """
    with ftres.ProcessPoolExecutor(max_workers=n_jobs) as executor:
        spawn = partial(executor.submit, integrate, f, n_iter=n_iter // n_jobs)
        step = (b - a) / n_jobs
        fs = [spawn(a + i * step, a + (i + 1) * step) for i in range(n_jobs)]
        return sum(f.result() for f in ftres.as_completed(fs))


def benchmark(func, args, kwargs, n_runs=100, repeat=7):
    timer = timeit.Timer(
        stmt="func(*args, **kwargs)",
        globals={"func": func, "args": args, "kwargs": kwargs},
    )
    times = timer.repeat(repeat=repeat, number=n_runs)
    times_ms = [t / n_runs * 1000 for t in times]
    mean = sum(times_ms) / len(times_ms)
    std = (sum((t - mean) ** 2 for t in times_ms) / len(times_ms)) ** 0.5
    return mean, std


# ──────────────────────────────────────────────────────────
# ВАЖНО для Windows: весь код запуска — внутри if __name__
# ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    args = (math.cos, 0, math.pi / 2)
    n_iter = 10**5
    jobs_list = [1, 2, 4, 6, 8]

    print("=" * 60)
    print("Итерация 2 — потоки (ThreadPoolExecutor), n_iter=10^5")
    print("=" * 60)
    print(f"{'n_jobs':>8}  {'среднее, мс':>12}  {'± std, мс':>10}")
    print("-" * 60)
    for n_jobs in jobs_list:
        mean, std = benchmark(
            integrate_threads, args,
            {"n_jobs": n_jobs, "n_iter": n_iter},
        )
        print(f"{n_jobs:>8}  {mean:>11.2f}  {std:>9.2f}")

    print()
    print("⚠  Ускорения нет — GIL блокирует CPU-bound код в потоках.")

    print()
    print("=" * 60)
    print("Итерация 3 — процессы (ProcessPoolExecutor), n_iter=10^5")
    print("=" * 60)
    print(f"{'n_jobs':>8}  {'среднее, мс':>12}  {'± std, мс':>10}")
    print("-" * 60)
    for n_jobs in jobs_list:
        mean, std = benchmark(
            integrate_processes, args,
            {"n_jobs": n_jobs, "n_iter": n_iter},
        )
        print(f"{n_jobs:>8}  {mean:>11.2f}  {std:>9.2f}")

    print()
    print("✅ Процессы обходят GIL — ускорение на многоядерных CPU.")
