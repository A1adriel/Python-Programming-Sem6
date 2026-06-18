"""
Юнит-тесты для функции integrate() — итерация 1.
Запуск: pytest tests/test_integrate.py -v
"""

import math
import pytest
from integrate import integrate


class TestIntegrateCorrectness:
    """Тесты корректности вычисления интегралов."""

    def test_cos_0_to_pi2(self):
        """∫cos(x)dx от 0 до π/2 = 1."""
        result = integrate(math.cos, 0, math.pi / 2, n_iter=100000)
        assert math.isclose(result, 1.0, rel_tol=1e-4)

    def test_sin_0_to_pi(self):
        """∫sin(x)dx от 0 до π = 2."""
        result = integrate(math.sin, 0, math.pi, n_iter=100000)
        assert math.isclose(result, 2.0, rel_tol=1e-4)

    def test_polynomial_x2(self):
        """∫x²dx от 0 до 1 = 1/3."""
        result = integrate(lambda x: x ** 2, 0, 1, n_iter=100000)
        assert math.isclose(result, 1 / 3, rel_tol=1e-4)

    def test_polynomial_x3(self):
        """∫x³dx от 0 до 2 = 4."""
        result = integrate(lambda x: x ** 3, 0, 2, n_iter=100000)
        assert math.isclose(result, 4.0, rel_tol=1e-4)

    def test_constant(self):
        """∫5 dx от 0 до 3 = 15."""
        result = integrate(lambda x: 5, 0, 3, n_iter=10000)
        assert math.isclose(result, 15.0, rel_tol=1e-6)

    def test_linear(self):
        """∫x dx от 0 до 2 = 2."""
        result = integrate(lambda x: x, 0, 2, n_iter=100000)
        assert math.isclose(result, 2.0, rel_tol=1e-4)


class TestIntegrateNIter:
    """Тесты устойчивости к изменению числа итераций."""

    def test_accuracy_grows_with_n_iter(self):
        """Чем больше n_iter, тем точнее результат."""
        exact = 1.0  # ∫cos(x) от 0 до π/2
        result_low  = integrate(math.cos, 0, math.pi / 2, n_iter=100)
        result_high = integrate(math.cos, 0, math.pi / 2, n_iter=100000)
        assert abs(result_high - exact) < abs(result_low - exact)

    def test_n_iter_1(self):
        """Работает даже при n_iter=1."""
        result = integrate(lambda x: x, 0, 1, n_iter=1)
        assert isinstance(result, float)

    def test_n_iter_1000_default(self):
        """Значение по умолчанию n_iter=1000 даёт разумную точность."""
        result = integrate(math.cos, 0, math.pi / 2)
        assert math.isclose(result, 1.0, rel_tol=1e-3)

    @pytest.mark.parametrize("n_iter", [10, 100, 1000, 10000, 100000])
    def test_result_type_float(self, n_iter):
        """Результат всегда float."""
        result = integrate(math.cos, 0, math.pi / 2, n_iter=n_iter)
        assert isinstance(result, float)
