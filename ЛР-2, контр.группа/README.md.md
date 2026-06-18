# Лабораторная работаs №2
## Асинхронное программирование на Python с применением Flask и asyncio

**Дисциплина:** Программирование на Python  
**Технологии:** Flask, asyncio, aiohttp, Bootstrap 5

---

## 1. Цель работы

Разработать веб-приложение на Flask с единой формой поиска, которая асинхронно обращается к JSONPlaceholder API и отображает найденных пользователей и посты. Продемонстрировать преимущества параллельного выполнения независимых HTTP-запросов через `asyncio.gather`.

---

## 2. Теоретическая часть

### JSONPlaceholder API

Бесплатный тестовый REST API. Используемые ресурсы:

| Эндпоинт | Поля ответа |
|----------|-------------|
| `GET /users` | id, name, username, email, phone, website, company, address |
| `GET /posts` | userId, id, title, body |
| `GET /users/{id}` | те же поля одного пользователя |

Фильтрация выполняется на стороне клиента (в Python) по полученным спискам, чтобы продемонстрировать асинхронную обработку и объединение результатов из нескольких источников.

### Асинхронность в Python

**Синхронный подход** — запросы выполняются последовательно:

```
/users → ждём → /posts → ждём → /users/1 → ждём → результат
Общее время ≈ t1 + t2 + t3 + ...
```

**Асинхронный подход** с `asyncio.gather` — запросы выполняются параллельно:

```
/users ──────┐
/posts ──────┼──► gather ──► результат
/users/1 ────┘
Общее время ≈ max(t1, t2, t3)
```

Ключевые концепции:

- **`async def`** — объявление корутины (функции, которая может приостанавливаться)
- **`await`** — передача управления event loop на время ожидания I/O
- **`asyncio.gather(*coroutines)`** — запуск нескольких корутин параллельно
- **`aiohttp.ClientSession`** — асинхронный HTTP-клиент (не блокирует поток)

---

## 3. Структура проекта

```
asynclab/
├── app.py              # Flask-приложение, вся логика
├── requirements.txt    # Зависимости
└── templates/
    └── index.html      # Bootstrap-шаблон с формой и результатами
```

---

## 4. Реализация

### 4.1 Универсальная функция HTTP-запроса

```python
async def fetch_json(session: aiohttp.ClientSession, url: str) -> list | dict | None:
    """
    GET-запрос с обработкой всех типов ошибок.
    Возвращает распарсенный JSON или None.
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
```

**Обрабатываемые ошибки:**

| Исключение | Причина |
|-----------|---------|
| `ClientConnectionError` | нет сети / DNS не резолвится |
| `ClientResponseError` | HTTP 4xx / 5xx от сервера |
| `asyncio.TimeoutError` | запрос превысил 10 секунд |
| `Exception` | любая непредвиденная ошибка |

### 4.2 Асинхронные обработчики

**Обработчик #1 — получение пользователей:**

```python
async def fetch_users(session: aiohttp.ClientSession) -> list:
    data = await fetch_json(session, f"{BASE_URL}/users")
    return data if isinstance(data, list) else []
```

**Обработчик #2 — получение постов:**

```python
async def fetch_posts(session: aiohttp.ClientSession) -> list:
    data = await fetch_json(session, f"{BASE_URL}/posts")
    return data if isinstance(data, list) else []
```

### 4.3 Параллельное выполнение запросов

Центральная асинхронная функция `search()` строит список нужных корутин и запускает их одновременно:

```python
async def search(username, email, title, body) -> dict:
    need_users = bool(username or email)
    need_posts = bool(title or body)

    async with aiohttp.ClientSession() as session:

        # Шаг 1: параллельный запрос к /users и /posts
        tasks = []
        if need_users:
            tasks.append(fetch_users(session))
        if need_posts:
            tasks.append(fetch_posts(session))

        # asyncio.gather — все задачи стартуют одновременно
        results = await asyncio.gather(*tasks)
        ...

        # Шаг 2: получение имён авторов для всех постов параллельно
        unique_user_ids = list({p["userId"] for p in found_posts})

        author_results = await asyncio.gather(
            *[fetch_user_by_id(session, uid) for uid in unique_user_ids]
        )
```

Если не заполнено ни одно поле — соответствующий запрос **не добавляется в `tasks`** и не выполняется вовсе.

### 4.4 Логика фильтрации и дедупликации

```python
# Фильтрация по username (без учёта регистра)
if username:
    found_users += [
        u for u in all_users
        if username.lower() in u.get("username", "").lower()
    ]

# Фильтрация по email — дубликаты исключаются через множество ID
if email:
    existing_ids = {u["id"] for u in found_users}
    found_users += [
        u for u in all_users
        if email.lower() in u.get("email", "").lower()
        and u["id"] not in existing_ids  # ← дедупликация
    ]
```

Аналогичная логика применяется к постам (по `title` и `body`).

### 4.5 Вызов async-кода из синхронного Flask

Flask по умолчанию работает синхронно, поэтому для запуска корутины из обработчика маршрута используется `asyncio.run()`:

```python
@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        results = asyncio.run(search(username, email, title, body))
    return render_template("index.html", results=results, ...)
```

> **Примечание:** `asyncio.run()` создаёт новый event loop на каждый запрос. В production-приложениях с высокой нагрузкой предпочтительнее использовать `flask[async]` (через `quart` или `asgiref`), чтобы переиспользовать один event loop.

---

## 5. Интерфейс

Шаблон `index.html` построен на Bootstrap 5 и включает:

- **Форму поиска** — четыре необязательных поля в адаптивной сетке (`col-md-6`)
- **Строку статистики** — количество найденных пользователей и постов, индикатор параллельного выполнения
- **Блок «Найденные пользователи»** — карточки с полями: name, username, email, phone, website
- **Блок «Найденные посты»** — карточки с заголовком, именем автора (загружен асинхронно), первыми 150 символами текста
- **Состояния пустого результата** и обработку ошибок (алерт Bootstrap)

---

## 6. Проверка работоспособности

### Сценарий 1: поиск только по username

**Ввод:** username = `Bret`  
**Действие:** выполняется только `fetch_users()`, `fetch_posts()` — пропускается.  
**Результат:** 1 пользователь, 0 постов.

### Сценарий 2: поиск по заголовку поста

**Ввод:** title = `sunt`  
**Действие:** выполняется только `fetch_posts()`, затем параллельно загружаются имена авторов.  
**Результат:** несколько постов с именами авторов.

### Сценарий 3: поиск по всем четырём полям

**Ввод:** username = `e`, email = `.com`, title = `qui`, body = `aut`  
**Действие:** `asyncio.gather(fetch_users(), fetch_posts())` — оба запроса параллельно.  
**Результат:** пользователи и посты, соответствующие всем критериям.

### Сценарий 4: пустая форма

**Ввод:** все поля пусты  
**Результат:** сообщение об ошибке «Заполните хотя бы одно поле», HTTP-запросы не выполняются.

### Сценарий 5: недоступность API

**Симуляция:** `BASE_URL = "https://invalid.host"`  
**Результат:** `ClientConnectionError` перехватывается, функции возвращают `[]`, пользователь видит «не найдено» без краша приложения.

---

## 7. Выводы

В ходе лабораторной работы реализовано Flask-приложение, демонстрирующее ключевые принципы асинхронного программирования на Python:

- **Параллельное выполнение** — `asyncio.gather` запускает `/users` и `/posts` одновременно; время ответа ≈ max(t_users, t_posts) вместо их суммы.
- **Вынесение I/O из синхронного кода** — `aiohttp` не блокирует поток во время ожидания HTTP-ответа.
- **Условное выполнение** — если поле не заполнено, соответствующий запрос не создаётся и не выполняется.
- **Параллельная загрузка авторов** — `asyncio.gather(*[fetch_user_by_id(...) for uid in unique_ids])` загружает всех авторов постов одним «залпом».
- **Устойчивость к ошибкам** — обработаны `ConnectionError`, `TimeoutError`, HTTP-ошибки и неожиданные исключения; приложение не падает при недоступности API.

---

## Приложение: запуск проекта

```bash
# Установка зависимостей
pip install -r requirements.txt

# Запуск dev-сервера
python app.py
# → http://localhost:5000
```

**Зависимости (`requirements.txt`):**

```
flask>=3.0
aiohttp>=3.9
```
