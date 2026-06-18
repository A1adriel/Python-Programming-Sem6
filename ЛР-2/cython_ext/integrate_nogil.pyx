"""
Итерация 5 — версия integrate без GIL (nogil).

Для отпускания GIL в Cython необходимо:
1. Использовать только C-типы (без Python-объектов).
2. Обёртку функции f передавать через C function pointer
   или использовать math-функции из libc напрямую.

Файл: cython_ext/integrate_nogil.pyx

Компиляция:
    cd cython_ext
    python setup_nogil.py build_ext --inplace

Важно: функция f не может быть произвольным Python callable
в nogil-блоке. Поэтому здесь мы демонстрируем nogil на примере
фиксированной функции cos(x) из libc.math.

Для произвольных функций нужен fused type или C callback.
"""

# integrate_nogil.pyx
# cython: language_level=3
# cython: boundscheck=False
# cython: wraparound=False
# cython: cdivision=True

from libc.math cimport cos

def integrate_cos_nogil(double a, double b, int n_iter=1000) -> float:
    """Вычисляет ∫cos(x)dx на [a,b] без GIL.

    GIL отпускается на время цикла — поток не удерживает
    интерпретатор и другие потоки могут работать параллельно.

    Args:
        a: Левая граница.
        b: Правая граница.
        n_iter: Число итераций.

    Returns:
        Значение интеграла cos(x) на [a, b].
    """
    cdef double acc = 0.0
    cdef double step = (b - a) / n_iter
    cdef int i

    with nogil:                         # ← отпускаем GIL
        for i in range(n_iter):
            acc += cos(a + i * step) * step

    return acc
