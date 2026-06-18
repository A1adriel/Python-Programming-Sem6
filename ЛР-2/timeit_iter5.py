"""
Итерация 5 — замеры nogil-версии с потоками.
Запуск: python timeit_iter5.py  (из папки ЛР-2)
"""

import math
import sys
import timeit
import concurrent.futures as ftres
from functools import partial

sys.path.insert(0, "cython_ext")

from integrate import integrate
from integrate_async import integrate_processes

try:
    from cython_ext.integrate_nogil import integrate_cos_nogil  # type: ignore
    HAS_NOGIL = True
except ImportError:
    HAS_NOGIL = False
    print("⚠  nogil-модуль не найден. Скомпилируйте cython_ext/setup_nogil.py")

N_ITER = 10**5
N_RUNS = 100
REPEAT = 7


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


def integrate_nogil_threads(a, b, *, n_jobs=2, n_iter=1000):
    """Запускает integrate_cos_nogil в нескольких потоках."""
    with ftres.ThreadPoolExecutor(max_workers=n_jobs) as executor:
        step = (b - a) / n_jobs
        spawn = partial(executor.submit, integrate_cos_nogil,
                        n_iter=n_iter // n_jobs)
        fs = [spawn(a + i * step, a + (i + 1) * step)
              for i in range(n_jobs)]
        return sum(f.result() for f in ftres.as_completed(fs))


# ── ВАЖНО для Windows ─────────────────────────────────────
if __name__ == "__main__":
    base_mean, _ = benchmark(
        integrate, (math.cos, 0, math.pi / 2), {"n_iter": N_ITER}
    )

    print("=" * 70)
    print(f"Итерация 5 — nogil потоки vs процессы, n_iter={N_ITER:.0e}")
    print("=" * 70)
    print(f"{'Реализация':35}  {'мс':>7}  {'±':>7}  {'vs Python':>10}")
    print("-" * 70)

    if HAS_NOGIL:
        # Однопоточный nogil
        mean, std = benchmark(
            integrate_cos_nogil, (0, math.pi / 2), {"n_iter": N_ITER}
        )
        print(f"{'nogil (1 поток)':35}  {mean:>7.2f}  {std:>7.2f}"
              f"  {base_mean/mean:>9.2f}x")

        # Потоки nogil
        for n_jobs in [2, 4, 6]:
            mean, std = benchmark(
                integrate_nogil_threads, (0, math.pi / 2),
                {"n_jobs": n_jobs, "n_iter": N_ITER},
            )
            label = f"nogil потоки n_jobs={n_jobs}"
            print(f"{label:35}  {mean:>7.2f}  {std:>7.2f}"
                  f"  {base_mean/mean:>9.2f}x")

        print()

    # Процессы для сравнения
    for n_jobs in [2, 4]:
        mean, std = benchmark(
            integrate_processes,
            (math.cos, 0, math.pi / 2),
            {"n_jobs": n_jobs, "n_iter": N_ITER},
        )
        label = f"Процессы n_jobs={n_jobs}"
        print(f"{label:35}  {mean:>7.2f}  {std:>7.2f}"
              f"  {base_mean/mean:>9.2f}x")

    print("=" * 70)
    print()
    print("Вывод:")
    if HAS_NOGIL:
        print("  - nogil даёт реальное ускорение (GIL отпущен в C-коде)")
    print("  - процессы медленнее nogil-потоков из-за IPC overhead")