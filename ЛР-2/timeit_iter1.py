"""
Замеры времени выполнения функции integrate() — итерация 1.
Запуск: python timeit_iter1.py
"""

import math
import timeit

from integrate import integrate

args = math.cos, 0, math.pi / 2

configs = [
    {"n_iter": 10**4},
    {"n_iter": 10**5},
    {"n_iter": 10**6},
]

print("=" * 55)
print("Итерация 1 — чистый Python (метод левых прямоугольников)")
print("=" * 55)
print(f"{'n_iter':>10}  {'среднее, мс':>12}  {'± std, мс':>10}")
print("-" * 55)

for kwargs in configs:
    timer = timeit.Timer(
        stmt="integrate(*args, **kwargs)",
        globals={"integrate": integrate, "args": args, "kwargs": kwargs},
    )
    n_runs = 100
    times = timer.repeat(repeat=7, number=n_runs)
    times_ms = [t / n_runs * 1000 for t in times]
    mean = sum(times_ms) / len(times_ms)
    std = (sum((t - mean) ** 2 for t in times_ms) / len(times_ms)) ** 0.5
    print(f"{kwargs['n_iter']:>10}  {mean:>11.2f}  {std:>9.2f}")

print("=" * 55)
