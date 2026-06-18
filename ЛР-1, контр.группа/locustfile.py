"""
Locust — файл нагрузочного тестирования для сравнения трёх фреймворков.

Запуск (headless, без UI):
    locust -f locustfile.py \
           --headless \
           --users 50 --spawn-rate 10 \
           --run-time 3m \
           --host http://localhost:5000 \
           --csv results/flask_50 \
           FlaskUser

Замените --host и имя класса (FlaskUser / SanicUser / TornadoUser)
для каждого фреймворка.

Для быстрого запуска всех тестов подряд используйте run_all_tests.sh.
"""

import time
from locust import HttpUser, task, between, constant


# ═══════════════════════════════════════════════════
# Flask (порт 5000)
# ═══════════════════════════════════════════════════
class FlaskUser(HttpUser):
    host = "http://localhost:5000"
    wait_time = constant(0)   # без паузы между запросами → максимальная нагрузка

    @task(1)
    def cpu(self):
        with self.client.get("/cpu", catch_response=True) as resp:
            if resp.status_code != 200:
                resp.failure(f"Status {resp.status_code}")

    @task(1)
    def cpu_fixed(self):
        with self.client.get("/cpu_fixed", catch_response=True) as resp:
            if resp.status_code != 200:
                resp.failure(f"Status {resp.status_code}")


# ═══════════════════════════════════════════════════
# Sanic (порт 5001)
# ═══════════════════════════════════════════════════
class SanicUser(HttpUser):
    host = "http://localhost:5001"
    wait_time = constant(0)

    @task(1)
    def cpu(self):
        with self.client.get("/cpu", catch_response=True) as resp:
            if resp.status_code != 200:
                resp.failure(f"Status {resp.status_code}")

    @task(1)
    def cpu_fixed(self):
        with self.client.get("/cpu_fixed", catch_response=True) as resp:
            if resp.status_code != 200:
                resp.failure(f"Status {resp.status_code}")


# ═══════════════════════════════════════════════════
# Tornado (порт 5002)
# ═══════════════════════════════════════════════════
class TornadoUser(HttpUser):
    host = "http://localhost:5002"
    wait_time = constant(0)

    @task(1)
    def cpu(self):
        with self.client.get("/cpu", catch_response=True) as resp:
            if resp.status_code != 200:
                resp.failure(f"Status {resp.status_code}")

    @task(1)
    def cpu_fixed(self):
        with self.client.get("/cpu_fixed", catch_response=True) as resp:
            if resp.status_code != 200:
                resp.failure(f"Status {resp.status_code}")
