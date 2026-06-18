"""
app.py — Flask-приложение с асинхронным поиском через JSONPlaceholder API.

Технологии: Flask, aiohttp, asyncio
"""

import asyncio
import aiohttp
from flask import Flask, render_template, request

app = Flask(__name__)

BASE_URL = "https://jsonplaceholder.typicode.com"
TIMEOUT = aiohttp.ClientTimeout(total=10)  # таймаут на все запросы — 10 секунд


# ─────────────────────────────────────────────────────────────────────────────
# Асинхронные функции получения данных
# ─────────────────────────────────────────────────────────────────────────────

async def fetch_json(session: aiohttp.ClientSession, url: str) -> list | dict | None:
    """
    Универсальная функция для GET-запроса.
    Возвращает распарсенный JSON или None при ошибке.
    """
    try:
        async with session.get(url, timeout=TIMEOUT) as response:
            response.raise_for_status()
            return await response.json()
    except aiohttp.ClientConnectionError:
        print(f"[ERROR] Нет соединения: {url}")
        return None
    except aiohttp.ClientResponseError as e:
        print(f"[ERROR] HTTP {e.status}: {url}")
        return None
    except asyncio.TimeoutError:
        print(f"[ERROR] Таймаут: {url}")
        return None
    except Exception as e:
        print(f"[ERROR] Неизвестная ошибка ({url}): {e}")
        return None


async def fetch_users(session: aiohttp.ClientSession) -> list:
    """Асинхронный обработчик #1 — получение всех пользователей."""
    data = await fetch_json(session, f"{BASE_URL}/users")
    return data if isinstance(data, list) else []


async def fetch_posts(session: aiohttp.ClientSession) -> list:
    """Асинхронный обработчик #2 — получение всех постов."""
    data = await fetch_json(session, f"{BASE_URL}/posts")
    return data if isinstance(data, list) else []


async def fetch_user_by_id(session: aiohttp.ClientSession, user_id: int) -> dict | None:
    """Получение одного пользователя по ID (для имени автора поста)."""
    return await fetch_json(session, f"{BASE_URL}/users/{user_id}")


# ─────────────────────────────────────────────────────────────────────────────
# Основная асинхронная логика поиска
# ─────────────────────────────────────────────────────────────────────────────

async def search(username: str, email: str, title: str, body: str) -> dict:
    """
    Выполняет параллельные запросы к API в зависимости от заполненных полей.

    asyncio.gather запускает все нужные корутины одновременно —
    общее время ≈ max(времён отдельных запросов), а не их сумма.
    """
    need_users = bool(username or email)
    need_posts = bool(title or body)

    async with aiohttp.ClientSession() as session:

        # Параллельный запрос к /users и /posts (только если нужны)
        tasks = []
        if need_users:
            tasks.append(fetch_users(session))
        if need_posts:
            tasks.append(fetch_posts(session))

        # asyncio.gather запускает корутины параллельно
        results = await asyncio.gather(*tasks, return_exceptions=False)

        result_iter = iter(results)
        all_users = next(result_iter) if need_users else []
        all_posts = next(result_iter) if need_posts else []

        # ── Фильтрация пользователей ──────────────────────────────────────
        found_users = []

        if username:
            found_users += [
                u for u in all_users
                if username.lower() in u.get("username", "").lower()
            ]
        if email:
            # Если пользователь уже добавлен по username — не дублируем
            existing_ids = {u["id"] for u in found_users}
            found_users += [
                u for u in all_users
                if email.lower() in u.get("email", "").lower()
                and u["id"] not in existing_ids
            ]

        # ── Фильтрация постов ─────────────────────────────────────────────
        found_posts = []

        if title:
            found_posts += [
                p for p in all_posts
                if title.lower() in p.get("title", "").lower()
            ]
        if body:
            existing_ids = {p["id"] for p in found_posts}
            found_posts += [
                p for p in all_posts
                if body.lower() in p.get("body", "").lower()
                and p["id"] not in existing_ids
            ]

        # ── Получение имён авторов постов параллельно ────────────────────
        # asyncio.gather для всех уникальных userId одновременно
        if found_posts:
            unique_user_ids = list({p["userId"] for p in found_posts})

            author_results = await asyncio.gather(
                *[fetch_user_by_id(session, uid) for uid in unique_user_ids]
            )

            # Строим словарь id → имя
            author_map = {
                uid: (user.get("name", "Неизвестно") if user else "Неизвестно")
                for uid, user in zip(unique_user_ids, author_results)
            }

            # Добавляем имя автора к каждому посту
            for post in found_posts:
                post["author_name"] = author_map.get(post["userId"], "Неизвестно")
                # Обрезаем body до 150 символов для отображения
                post["body_short"] = post.get("body", "")[:150]

    return {
        "users": found_users,
        "posts": found_posts,
        "searched": need_users or need_posts,
    }


# ─────────────────────────────────────────────────────────────────────────────
# Flask-маршруты
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/", methods=["GET", "POST"])
def index():
    results = None
    error = None

    # Читаем параметры формы (пустая строка → пропускаем поиск)
    username = request.form.get("username", "").strip()
    email    = request.form.get("email", "").strip()
    title    = request.form.get("title", "").strip()
    body     = request.form.get("body", "").strip()

    if request.method == "POST":
        if not any([username, email, title, body]):
            error = "Заполните хотя бы одно поле для поиска."
        else:
            try:
                # Запускаем асинхронный поиск из синхронного Flask-обработчика
                results = asyncio.run(search(username, email, title, body))
            except Exception as e:
                error = f"Ошибка при выполнении поиска: {e}"

    return render_template(
        "index.html",
        results=results,
        error=error,
        form={
            "username": username,
            "email": email,
            "title": title,
            "body": body,
        },
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000)
