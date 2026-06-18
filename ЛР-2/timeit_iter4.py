"""
Итерация 4 — замеры Cython vs чистый Python.
Запуск: python timeit_iter4.py  (из папки ЛР-2)
"""

import math
import sys
import timeit

from integrate import integrate
from integrate_async import integrate_threads, integrate_processes

# Cython-модуль — пропускаем если не скомпилирован
try:
    sys.path.insert(0, "cython_ext")
    from cython_ext.integrate_cython import integrate_cython  # type: ignore
    HAS_CYTHON = True
except ImportError:
    HAS_CYTHON = False
    print("⚠  Cython-модуль не найден, запускаем только Python/потоки/процессы.")

N_ITER = 10**5
N_RUNS = 7       # меньше повторов — быстрее на Windows
REPEAT = 5


def benchmark(func, args, kwargs):
    timer = timeit.Timer(
        stmt="func(*args, **kwargs)",
        globals={"func": func, "args": args, "kwargs": kwargs},
    )
    times = timer.repeat(repeat=REPEAT, number=N_RUNS)
    times_ms = [t / N_RUNS * 1000 for t in times]
    mean = sum(times_ms) / len(times_ms)
    std = (sum((t - mean) ** 2 for t in times_ms) / len(times_ms)) ** 0.5
    return mean, std


def main():
    args = (math.cos, 0, math.pi / 2)

    print("=" * 65)
    print(f"Итерация 4 — Cython vs Python, n_iter={N_ITER:.0e}")
    print("=" * 65)
    print(f"{'Реализация':30}  {'мс':>8}  {'±':>8}  {'ускорение':>10}")
    print("-" * 65)

    base_mean, base_std = benchmark(integrate, args, {"n_iter": N_ITER})
    print(f"{'Pure Python':30}  {base_mean:>8.2f}  {base_std:>8.2f}  {'1.00x':>10}")

    if HAS_CYTHON:
        cy_mean, cy_std = benchmark(integrate_cython, args, {"n_iter": N_ITER})
        speedup = base_mean / cy_mean
        print(f"{'Cython':30}  {cy_mean:>8.2f}  {cy_std:>8.2f}  {speedup:>9.2f}x")

    print()
    print("=" * 65)
    print("Потоки и процессы (n_jobs=2, 4)")
    print("=" * 65)
    print(f"{'Реализация':30}  {'мс':>8}  {'±':>8}  {'ускорение':>10}")
    print("-" * 65)

    for n_jobs in [2, 4]:
        mean, std = benchmark(
            integrate_threads, args,
            {"n_jobs": n_jobs, "n_iter": N_ITER},
        )
        sp = base_mean / mean
        print(f"{'Потоки n_jobs=' + str(n_jobs):30}  {mean:>8.2f}  {std:>8.2f}  {sp:>9.2f}x")

        mean, std = benchmark(
            integrate_processes, args,
            {"n_jobs": n_jobs, "n_iter": N_ITER},
        )
        sp = base_mean / mean
        print(f"{'Процессы n_jobs=' + str(n_jobs):30}  {mean:>8.2f}  {std:>8.2f}  {sp:>9.2f}x")

    print("=" * 65)


# ── ВАЖНО для Windows ─────────────────────────────────────
if __name__ == "__main__":
    main()
