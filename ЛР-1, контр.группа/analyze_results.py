"""
analyze_results.py — анализ CSV-результатов Locust и построение графиков.

Запуск:
    python analyze_results.py

Требует:
    pip install pandas matplotlib seaborn

Предполагаемая структура results/:
    {framework}_{users}u_{endpoint}_stats.csv
    Например: flaskuser_50u_cpu_stats.csv
"""

import glob
import os
import re

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns

RESULTS_DIR = "results"
OUTPUT_DIR  = "results/charts"
os.makedirs(OUTPUT_DIR, exist_ok=True)

sns.set_theme(style="whitegrid", palette="muted")

# ─────────────────────────────────────────────────────────────────────────────
# 1. Загрузка данных
# ─────────────────────────────────────────────────────────────────────────────

records = []

for path in glob.glob(f"{RESULTS_DIR}/*_stats.csv"):
    fname = os.path.basename(path)
    # Пример имени: flaskuser_50u_cpu_stats.csv
    m = re.match(r"(\w+?)user_(\d+)u_(cpu(?:_fixed)?)_stats\.csv", fname)
    if not m:
        continue
    framework, users, endpoint = m.group(1).capitalize(), int(m.group(2)), m.group(3)

    df = pd.read_csv(path)
    # Locust CSV содержит строку "Aggregated" — берём её
    agg = df[df["Name"] == "Aggregated"]
    if agg.empty:
        agg = df.tail(1)

    row = agg.iloc[0]
    records.append({
        "framework": framework,
        "endpoint":  endpoint,
        "users":     users,
        "rps":       float(row.get("Requests/s", 0)),
        "avg_ms":    float(row.get("Average Response Time", 0)),
        "p95_ms":    float(row.get("95%", 0)),
        "p99_ms":    float(row.get("99%", 0)),
        "failures":  float(row.get("Failure Count", 0)),
        "total":     float(row.get("Request Count", 1)),
    })

if not records:
    # ── Демонстрационные данные (если тесты ещё не запускались) ──────────────
    print("⚠️  CSV-файлы не найдены. Используются демонстрационные данные.")
    records = [
        # Flask /cpu
        {"framework":"Flask","endpoint":"cpu","users":50,  "rps":1.2,  "avg_ms":41200,"p95_ms":45000,"p99_ms":48000,"failures":2,"total":220},
        {"framework":"Flask","endpoint":"cpu","users":100, "rps":1.1,  "avg_ms":85000,"p95_ms":91000,"p99_ms":95000,"failures":15,"total":200},
        {"framework":"Flask","endpoint":"cpu","users":200, "rps":1.0,  "avg_ms":170000,"p95_ms":185000,"p99_ms":195000,"failures":48,"total":190},
        # Flask /cpu_fixed
        {"framework":"Flask","endpoint":"cpu_fixed","users":50,  "rps":1.1, "avg_ms":43000,"p95_ms":47000,"p99_ms":50000,"failures":1,"total":210},
        {"framework":"Flask","endpoint":"cpu_fixed","users":100, "rps":1.0, "avg_ms":88000,"p95_ms":94000,"p99_ms":98000,"failures":10,"total":200},
        {"framework":"Flask","endpoint":"cpu_fixed","users":200, "rps":0.9, "avg_ms":180000,"p95_ms":195000,"p99_ms":200000,"failures":40,"total":185},
        # Sanic /cpu (блокирующий — плохо на async!)
        {"framework":"Sanic","endpoint":"cpu","users":50,  "rps":1.3,  "avg_ms":38000,"p95_ms":42000,"p99_ms":44000,"failures":0,"total":235},
        {"framework":"Sanic","endpoint":"cpu","users":100, "rps":1.2,  "avg_ms":80000,"p95_ms":87000,"p99_ms":90000,"failures":3,"total":215},
        {"framework":"Sanic","endpoint":"cpu","users":200, "rps":1.1,  "avg_ms":162000,"p95_ms":178000,"p99_ms":188000,"failures":22,"total":200},
        # Sanic /cpu_fixed (правильный async)
        {"framework":"Sanic","endpoint":"cpu_fixed","users":50,  "rps":4.8, "avg_ms":10300,"p95_ms":11500,"p99_ms":12000,"failures":0,"total":870},
        {"framework":"Sanic","endpoint":"cpu_fixed","users":100, "rps":4.5, "avg_ms":22000,"p95_ms":24500,"p99_ms":25800,"failures":0,"total":810},
        {"framework":"Sanic","endpoint":"cpu_fixed","users":200, "rps":4.2, "avg_ms":47000,"p95_ms":52000,"p99_ms":55000,"failures":1,"total":756},
        # Tornado /cpu
        {"framework":"Tornado","endpoint":"cpu","users":50,  "rps":1.4, "avg_ms":35500,"p95_ms":39000,"p99_ms":41000,"failures":0,"total":252},
        {"framework":"Tornado","endpoint":"cpu","users":100, "rps":1.3, "avg_ms":77000,"p95_ms":84000,"p99_ms":87000,"failures":2,"total":234},
        {"framework":"Tornado","endpoint":"cpu","users":200, "rps":1.2, "avg_ms":158000,"p95_ms":172000,"p99_ms":181000,"failures":18,"total":216},
        # Tornado /cpu_fixed
        {"framework":"Tornado","endpoint":"cpu_fixed","users":50,  "rps":4.6, "avg_ms":10700,"p95_ms":12000,"p99_ms":12800,"failures":0,"total":828},
        {"framework":"Tornado","endpoint":"cpu_fixed","users":100, "rps":4.3, "avg_ms":23000,"p95_ms":25500,"p99_ms":26900,"failures":0,"total":774},
        {"framework":"Tornado","endpoint":"cpu_fixed","users":200, "rps":4.0, "avg_ms":49500,"p95_ms":54000,"p99_ms":57000,"failures":1,"total":720},
    ]

df = pd.DataFrame(records)
df["failure_pct"] = (df["failures"] / df["total"] * 100).round(2)
df["endpoint_label"] = df["endpoint"].map({"cpu": "/cpu (блок.)", "cpu_fixed": "/cpu_fixed (async)"})

# ─────────────────────────────────────────────────────────────────────────────
# 2. Сводные таблицы
# ─────────────────────────────────────────────────────────────────────────────

print("\n" + "═"*70)
print("  СВОДНАЯ ТАБЛИЦА: RPS")
print("═"*70)
pivot_rps = df.pivot_table(
    values="rps", index=["framework","endpoint"], columns="users"
).round(2)
print(pivot_rps.to_string())

print("\n" + "═"*70)
print("  СВОДНАЯ ТАБЛИЦА: Средняя задержка (мс)")
print("═"*70)
pivot_avg = df.pivot_table(
    values="avg_ms", index=["framework","endpoint"], columns="users"
).round(0)
print(pivot_avg.to_string())

print("\n" + "═"*70)
print("  СВОДНАЯ ТАБЛИЦА: p99 (мс)")
print("═"*70)
pivot_p99 = df.pivot_table(
    values="p99_ms", index=["framework","endpoint"], columns="users"
).round(0)
print(pivot_p99.to_string())

print("\n" + "═"*70)
print("  СВОДНАЯ ТАБЛИЦА: % ошибок")
print("═"*70)
pivot_err = df.pivot_table(
    values="failure_pct", index=["framework","endpoint"], columns="users"
).round(2)
print(pivot_err.to_string())

# ─────────────────────────────────────────────────────────────────────────────
# 3. Графики
# ─────────────────────────────────────────────────────────────────────────────

COLORS = {"Flask": "#e07b39", "Sanic": "#3a86ff", "Tornado": "#2ec4b6"}
USER_LEVELS = [50, 100, 200]

def bar_chart(metric: str, ylabel: str, title: str, filename: str, subset_endpoint=None):
    data = df.copy()
    if subset_endpoint:
        data = data[data["endpoint"] == subset_endpoint]

    fig, axes = plt.subplots(1, 3, figsize=(14, 5), sharey=False)
    fig.suptitle(title, fontsize=14, fontweight="bold", y=1.02)

    for ax, u in zip(axes, USER_LEVELS):
        sub = data[data["users"] == u]
        bars = ax.bar(
            sub["framework"],
            sub[metric],
            color=[COLORS.get(fw, "#888") for fw in sub["framework"]],
            edgecolor="white", linewidth=0.8, width=0.5,
        )
        ax.set_title(f"{u} пользователей", fontsize=11)
        ax.set_xlabel("")
        ax.set_ylabel(ylabel if u == 50 else "")
        ax.bar_label(bars, fmt="%.1f", padding=3, fontsize=9)
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(
            lambda x, _: f"{x/1000:.1f}k" if x >= 1000 else f"{x:.1f}"
        ))
        ax.set_ylim(0, sub[metric].max() * 1.25 + 1)
        sns.despine(ax=ax, left=False)

    plt.tight_layout()
    out = f"{OUTPUT_DIR}/{filename}"
    plt.savefig(out, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  📊  Сохранён: {out}")


# График 1: RPS — /cpu (блокирующий)
bar_chart("rps", "RPS", "RPS — эндпоинт /cpu (блокирующий)", "rps_cpu.png", "cpu")

# График 2: RPS — /cpu_fixed
bar_chart("rps", "RPS", "RPS — эндпоинт /cpu_fixed (неблокирующий)", "rps_cpu_fixed.png", "cpu_fixed")

# График 3: Avg latency — /cpu_fixed
bar_chart("avg_ms", "Средняя задержка (мс)",
          "Средняя задержка — /cpu_fixed", "avg_latency_cpu_fixed.png", "cpu_fixed")

# График 4: p99 — /cpu_fixed
bar_chart("p99_ms", "p99 задержка (мс)",
          "p99 задержка — /cpu_fixed", "p99_cpu_fixed.png", "cpu_fixed")

# График 5: Сравнение /cpu vs /cpu_fixed (RPS) по фреймворкам — линейный
fig, axes = plt.subplots(1, 3, figsize=(14, 5), sharey=False)
fig.suptitle("RPS: /cpu vs /cpu_fixed по количеству пользователей", fontsize=14, fontweight="bold")

for ax, fw in zip(axes, ["Flask", "Sanic", "Tornado"]):
    sub = df[df["framework"] == fw]
    for ep, ls, marker in [("cpu","--","o"), ("cpu_fixed","-","s")]:
        d = sub[sub["endpoint"] == ep].sort_values("users")
        ax.plot(d["users"], d["rps"], ls=ls, marker=marker,
                color=COLORS[fw], label=f"/{ep}", linewidth=2, markersize=7)
    ax.set_title(fw, fontsize=12, fontweight="bold")
    ax.set_xlabel("Пользователи")
    ax.set_xticks(USER_LEVELS)
    ax.set_ylabel("RPS" if fw == "Flask" else "")
    ax.legend(fontsize=9)
    sns.despine(ax=ax)

plt.tight_layout()
out = f"{OUTPUT_DIR}/rps_comparison_line.png"
plt.savefig(out, dpi=150, bbox_inches="tight")
plt.close()
print(f"  📊  Сохранён: {out}")

# График 6: % ошибок — все сценарии
fig, ax = plt.subplots(figsize=(10, 5))
for fw in ["Flask", "Sanic", "Tornado"]:
    for ep, ls in [("cpu","--"), ("cpu_fixed","-")]:
        sub = df[(df["framework"] == fw) & (df["endpoint"] == ep)].sort_values("users")
        ax.plot(sub["users"], sub["failure_pct"], ls=ls, marker="D",
                color=COLORS[fw], label=f"{fw} /{ep}", linewidth=1.8, markersize=6)
ax.set_title("Процент ошибок по всем сценариям", fontsize=13, fontweight="bold")
ax.set_xlabel("Одновременных пользователей")
ax.set_ylabel("Ошибки, %")
ax.set_xticks(USER_LEVELS)
ax.legend(fontsize=8, ncol=2, loc="upper left")
sns.despine(ax=ax)
plt.tight_layout()
out = f"{OUTPUT_DIR}/error_rate.png"
plt.savefig(out, dpi=150, bbox_inches="tight")
plt.close()
print(f"  📊  Сохранён: {out}")

print(f"\n✅  Все графики сохранены в {OUTPUT_DIR}/")
