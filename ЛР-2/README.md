# Лабораторная работа 2

**Методы оптимизации вычисления кода:**
потоки, процессы, Cython, отпускание GIL.

## Цель работы

Исследовать методы оптимизации CPU-bound кода на примере функции
численного интегрирования методом левых прямоугольников.
Сравнить время выполнения для чистого Python, потоков,
процессов, Cython и Cython с nogil.

## Структура проекта

```text
lab2/
├── integrate.py            # Итерация 1 — базовая реализация
├── integrate_async.py      # Итерации 2–3 — потоки и процессы
├── timeit_iter1.py         # Замеры итерации 1
├── timeit_iter4.py         # Замеры итерации 4 (Cython)
├── timeit_iter5.py         # Замеры итерации 5 (nogil)
├── tests/
│   └── test_integrate.py   # Юнит-тесты (pytest)
└── cython_ext/
    ├── integrate_cython.pyx   # Cython-версия (итерация 4)
    ├── integrate_nogil.pyx    # nogil-версия (итерация 5)
    ├── setup.py               # Сборка Cython
    └── setup_nogil.py         # Сборка nogil
```

## Быстрый старт

```bash
# Установить зависимости
pip install pytest cython

# Скомпилировать Cython-расширения
cd cython_ext
python setup.py build_ext --inplace
python setup_nogil.py build_ext --inplace
cd ..

# Запустить тесты
pytest tests/test_integrate.py -v

# Запустить все замеры
python timeit_iter1.py
python integrate_async.py
python timeit_iter4.py
python timeit_iter5.py
```

---

## Итерация 1 — базовая реализация

Функция `integrate(f, a, b, *, n_iter=1000)` вычисляет определённый
интеграл методом левых прямоугольников на чистом Python.

### Аннотации типов

```python
def integrate(f: Callable[[float], float], a: float, b: float,
              *, n_iter: int = 1000) -> float:
```

### Doctest (встроен в docstring)

```python
>>> round(integrate(math.cos, 0, math.pi / 2, n_iter=100000), 4)
1.0
>>> round(integrate(lambda x: x**2, 0, 1, n_iter=100000), 4)
0.3333
```

### Юнит-тесты

14 тестов, все проходят:

```text
tests/test_integrate.py::TestIntegrateCorrectness::test_cos_0_to_pi2   PASSED
tests/test_integrate.py::TestIntegrateCorrectness::test_sin_0_to_pi    PASSED
tests/test_integrate.py::TestIntegrateCorrectness::test_polynomial_x2  PASSED
tests/test_integrate.py::TestIntegrateCorrectness::test_polynomial_x3  PASSED
tests/test_integrate.py::TestIntegrateCorrectness::test_constant        PASSED
tests/test_integrate.py::TestIntegrateCorrectness::test_linear          PASSED
tests/test_integrate.py::TestIntegrateNIter::test_accuracy_grows_...    PASSED
tests/test_integrate.py::TestIntegrateNIter::test_n_iter_1              PASSED
tests/test_integrate.py::TestIntegrateNIter::test_n_iter_1000_default   PASSED
tests/test_integrate.py::TestIntegrateNIter::test_result_type_float[*]  PASSED (×5)
14 passed in 0.09s
```

### Замеры времени (n=100 повторов, 7 серий)

| n\_iter | среднее, мс | ± std, мс |
| ------- | ----------- | --------- |
| 10 000  | 0.87        | 0.01      |
| 100 000 | 8.94        | 0.30      |
| 1 000 000 | 95.16     | 9.02      |

---

## Итерация 2 — потоки (ThreadPoolExecutor)

Функция `integrate_threads()` делит отрезок на `n_jobs` частей,
каждая часть обрабатывается отдельным потоком.

### Результаты (n\_iter = 10⁵)

| n\_jobs | среднее, мс | ± std, мс |
| ------- | ----------- | --------- |
| 1       | 7.02        | 0.42      |
| 2       | 6.78        | 0.16      |
| 4       | 6.63        | 0.11      |
| 6       | 7.28        | 0.31      |
| 8       | 7.62        | 0.38      |

### Вывод

Ускорения нет. Причина — **GIL (Global Interpreter Lock)**.
GIL не позволяет нескольким потокам одновременно исполнять
Python-байткод. Для CPU-bound задач потоки бесполезны —
они работают по очереди, а не параллельно.

---

## Итерация 3 — процессы (ProcessPoolExecutor)

Функция `integrate_processes()` использует отдельные OS-процессы,
каждый из которых имеет собственный интерпретатор и не делит GIL.

### Результаты (n\_iter = 10⁵)

| n\_jobs | среднее, мс | ± std, мс |
| ------- | ----------- | --------- |
| 1       | 11.46       | 0.76      |
| 2       | 14.59       | 1.19      |
| 4       | 20.73       | 0.69      |
| 6       | 26.80       | 0.82      |
| 8       | 35.66       | 3.32      |

### Вывод

Процессы медленнее чистого Python из-за **overhead на создание
процессов и межпроцессное взаимодействие (IPC)**.
Для задачи с n\_iter=10⁵ вычисление занимает ~9 мс,
а spawn процесса ~5–10 мс — накладные расходы превышают выигрыш.

На задачах с бо́льшим n\_iter (≥10⁶) процессы дают реальное
ускорение на многоядерных CPU.

---

## Итерация 4 — Cython

Функция переписана на Cython с объявлением C-типов для всех
переменных цикла (`cdef double`, `cdef int`).

### Оптимизации компилятора

```python
# cython: boundscheck=False   — отключает проверку выхода за границы
# cython: wraparound=False    — отключает отрицательную индексацию
# cython: cdivision=True      — деление как в C (без проверки на 0)
```

### Результаты (n\_iter = 10⁵)

| Реализация     | мс   | ± мс | ускорение |
| -------------- | ---- | ---- | --------- |
| Pure Python    | 8.79 | 0.11 | 1.00x     |
| Cython         | 7.93 | 0.08 | 1.11x     |
| Потоки n=2     | 6.57 | 0.09 | 1.34x     |
| Потоки n=4     | 7.22 | 0.38 | 1.22x     |
| Процессы n=2   | 13.76 | 0.51 | 0.64x    |
| Процессы n=4   | 19.98 | 1.11 | 0.44x    |

### Почему Cython-версия в Colab не быстрее?

В Cython-версии функция `f` остаётся **Python callable** —
каждый вызов `f(x)` создаёт Python-объект и взаимодействует
с C-API. Это главный bottleneck.

Решение: передавать функцию через **C function pointer**
или использовать функции из `libc.math` напрямую (см. итерацию 5).

### HTML-аннотация

Флаг `annotate=True` в `setup.py` генерирует файл
`integrate_cython.html` — жёлтые строки показывают взаимодействие
с Python C-API. Цель оптимизации — сделать весь цикл белым.

---

## Итерация 5 — Cython nogil

Для полного освобождения GIL необходимо:

1. Использовать только C-типы (`cdef double`, `cdef int`)
2. Не вызывать Python-объекты внутри `with nogil:` блока
3. Использовать C-функции напрямую (`from libc.math cimport cos`)

```cython
from libc.math cimport cos

def integrate_cos_nogil(double a, double b, int n_iter=1000):
    cdef double acc = 0.0
    cdef double step = (b - a) / n_iter
    cdef int i
    with nogil:                     # GIL отпущен — потоки работают параллельно
        for i in range(n_iter):
            acc += cos(a + i * step) * step
    return acc
```

### Результаты (n\_iter = 10⁵)

| Реализация              | мс   | ± мс | vs Pure Python |
| ----------------------- | ---- | ---- | -------------- |
| nogil (1 поток)         | 0.67 | 0.04 | **13.38x**     |
| nogil потоки n\_jobs=2  | 0.99 | 0.10 | 9.09x          |
| nogil потоки n\_jobs=4  | 1.21 | 0.15 | 7.40x          |
| nogil потоки n\_jobs=6  | 1.10 | 0.10 | 8.15x          |
| Cython процессы n=2     | 15.17| 1.12 | 0.59x          |
| Cython процессы n=4     | 27.49| 1.79 | 0.33x          |

### Вывод

- `nogil` даёт **13x ускорение** даже в одном потоке — за счёт
  прямого вызова `cos()` из libc без Python overhead
- Несколько nogil-потоков не дают дополнительного ускорения
  на малых задачах из-за overhead на создание потоков
- Процессы проигрывают nogil-потокам из-за IPC overhead

---

## Дополнительно: примитивы синхронизации

**Имеет ли смысл использовать мьютекс/семафор в данной задаче?**

**Нет.** Причины:

1. Каждый поток/процесс работает на своём подотрезке и пишет
   в свою локальную переменную `acc`. Общих данных нет.
2. Результаты объединяются через `sum()` уже после завершения
   всех workers — это атомарная операция.
3. Добавление мьютекса создало бы overhead без какой-либо пользы.

Примитивы синхронизации нужны только при **разделяемом
изменяемом состоянии** — например, если бы все потоки писали
в один общий `acc`.

---

## Дополнительно: Python 3.14 и свободный GIL

В Python 3.13+ появился экспериментальный режим **free-threaded**
(PEP 703) — Python без GIL. При сборке с `--disable-gil`:

- Потоки из итерации 2 получают **реальное параллельное исполнение**
- Результаты потоков станут сопоставимы с процессами (итерация 3)
- nogil-Cython уже и сейчас даёт максимум — изменений не требует

Проверить: `python -c "import sys; print(sys._is_gil_enabled())"`

---

## Итоговая сводка

| Метод                  | мс (n=10⁵) | ускорение |
| ---------------------- | ---------- | --------- |
| Pure Python            | 8.79       | 1.0x      |
| Потоки (из-за GIL)     | ~7         | ~1.2x     |
| Процессы (IPC overhead)| ~14        | 0.6x      |
| Cython                 | 7.93       | 1.1x      |
| **nogil Cython**       | **0.67**   | **13.4x** |
