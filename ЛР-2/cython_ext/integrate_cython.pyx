"""
Итерация 4 — Cython-версия функции integrate.

Файл: cython_ext/integrate_cython.pyx

Компиляция:
    cd cython_ext
    cython -3 --annotate integrate_cython.pyx
    python setup.py build_ext --inplace
"""

# integrate_cython.pyx
# cython: language_level=3
# cython: boundscheck=False
# cython: wraparound=False
# cython: cdivision=True

import cython

# Объявляем типы C — убираем взаимодействие с Python C-API в цикле
def integrate_cython(f, double a, double b, *, int n_iter=1000):
    """Cython-версия метода левых прямоугольников.

    Переменные acc, step, i объявлены как C-типы (cdef),
    что исключает создание Python-объектов внутри цикла.
    Вызов f остаётся Python-вызовом — для полного ускорения
    нужно передавать C-функцию через typed memoryview или ctypes.

    Args:
        f: Интегрируемая функция (Python callable).
        a: Левая граница (double).
        b: Правая граница (double).
        n_iter: Число итераций (int).

    Returns:
        double — приближённое значение интеграла.
    """
    cdef double acc = 0.0
    cdef double step = (b - a) / n_iter
    cdef int i
    for i in range(n_iter):
        acc += f(a + i * step) * step
    return acc
