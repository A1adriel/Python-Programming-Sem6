#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# run_all_tests.sh — запуск всех 18 сценариев нагрузочного тестирования
#
# Порядок:
#   3 фреймворка × 2 эндпоинта × 3 уровня нагрузки (50 / 100 / 200 users)
#   = 18 прогонов по 3 минуты каждый ≈ 54 минуты суммарно
#
# Требования:
#   pip install locust flask sanic tornado gunicorn
#
# Использование:
#   chmod +x run_all_tests.sh && ./run_all_tests.sh
# ─────────────────────────────────────────────────────────────────────────────

set -euo pipefail

LOCUST_FILE="locust/locustfile.py"
RESULTS_DIR="results"
DURATION="3m"
SPAWN_RATE=20

mkdir -p "$RESULTS_DIR"

# ─────────────────────────────────────────────────────────────────────────────
# Вспомогательная функция
# ─────────────────────────────────────────────────────────────────────────────
run_test() {
    local user_class="$1"   # FlaskUser / SanicUser / TornadoUser
    local host="$2"
    local users="$3"
    local endpoint_label="$4"  # cpu / cpu_fixed
    local csv_prefix="${RESULTS_DIR}/${user_class,,}_${users}u_${endpoint_label}"

    echo ""
    echo "══════════════════════════════════════════════════════"
    echo " 🚀  $user_class | /$endpoint_label | $users users"
    echo "══════════════════════════════════════════════════════"

    locust \
        -f "$LOCUST_FILE" \
        "$user_class" \
        --headless \
        --host "$host" \
        --users "$users" \
        --spawn-rate "$SPAWN_RATE" \
        --run-time "$DURATION" \
        --csv "$csv_prefix" \
        --only-summary \
        2>&1 | tail -20

    echo " ✅  Результаты → ${csv_prefix}_stats.csv"
}

# ─────────────────────────────────────────────────────────────────────────────
# Запуск серверов в фоне (если ещё не запущены)
# ─────────────────────────────────────────────────────────────────────────────
echo "▶  Запускаем Flask (gunicorn, 1 worker, порт 5000)..."
gunicorn -w 1 -b 0.0.0.0:5000 flask_app.app:app --daemon \
    --pid /tmp/flask.pid --log-file /tmp/flask.log

echo "▶  Запускаем Sanic (1 worker, порт 5001)..."
python sanic_app/app.py &
SANIC_PID=$!

echo "▶  Запускаем Tornado (1 worker, порт 5002)..."
python tornado_app/app.py &
TORNADO_PID=$!

echo "   Ждём инициализации серверов (5 с)..."
sleep 5

# ─────────────────────────────────────────────────────────────────────────────
# Тесты Flask
# ─────────────────────────────────────────────────────────────────────────────
for users in 50 100 200; do
    run_test "FlaskUser" "http://localhost:5000" "$users" "cpu"
    run_test "FlaskUser" "http://localhost:5000" "$users" "cpu_fixed"
done

# ─────────────────────────────────────────────────────────────────────────────
# Тесты Sanic
# ─────────────────────────────────────────────────────────────────────────────
for users in 50 100 200; do
    run_test "SanicUser" "http://localhost:5001" "$users" "cpu"
    run_test "SanicUser" "http://localhost:5001" "$users" "cpu_fixed"
done

# ─────────────────────────────────────────────────────────────────────────────
# Тесты Tornado
# ─────────────────────────────────────────────────────────────────────────────
for users in 50 100 200; do
    run_test "TornadoUser" "http://localhost:5002" "$users" "cpu"
    run_test "TornadoUser" "http://localhost:5002" "$users" "cpu_fixed"
done

# ─────────────────────────────────────────────────────────────────────────────
# Остановка серверов
# ─────────────────────────────────────────────────────────────────────────────
echo ""
echo "🛑  Останавливаем серверы..."
kill "$(cat /tmp/flask.pid)" 2>/dev/null || true
kill "$SANIC_PID" 2>/dev/null || true
kill "$TORNADO_PID" 2>/dev/null || true

echo ""
echo "✅  Все тесты завершены. CSV-результаты в папке: $RESULTS_DIR/"
echo "    Откройте analyze_results.py для построения графиков."
