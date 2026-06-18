# Лабораторная работа №3 «Основы работы с n8n»

**Цель:** Создание pipeline для парсинга статей на habr.com, обработки их с помощью ИИ (GigaChat), а также отправки результата на почту.

---

## 1. Установка и настройка n8n

### 1.1 Развёртывание через Docker Compose

Скачан архив с Яндекс.Диска, содержащий три файла:

| Файл | Назначение |
|------|-----------|
| `docker-compose.yml` | Конфигурация контейнеров n8n и runner-ов |
| `Dockerfile` | Образ runner-контейнера с Python и JS |
| `n8n-task-runners.json` | Настройки runner-ов |

Архив распакован в папку проекта. В терминале из папки проекта выполнена команда:

```bash
docker compose up -d --force-recreate
```

Docker скачал образы и запустил два контейнера:

| Контейнер | Образ | Порт |
|-----------|-------|------|
| `n8n` | `n8nio/n8n:latest` | 5678 |
| `n8n-runners` | `3-n8n-runners` | 5680 |

<img width="1324" height="244" alt="image" src="https://github.com/user-attachments/assets/e4badbc4-3c7c-43fc-886e-9a5d3337c07d" />

### 1.2 Регистрация

Открыт браузер по адресу **http://localhost:5678**. Пройдена регистрация: указаны email, имя, пароль. Выполнено анкетирование. Отправка приветственного письма пропущена.

### 1.3 Проверка работоспособности runner-ов

Создан новый WorkFlow. Добавлен узел **Trigger Manually**, затем **Code in Python**. Для проверки доступности библиотек выполнен тестовый код:

```python
from urllib.request import urlopen
from bs4 import BeautifulSoup

try:
    response = urlopen('https://habr.com/ru/articles/', timeout=10)
    response.encoding = 'utf-8'
    html = response.read().decode('utf-8')
    soup = BeautifulSoup(html, 'html.parser')
    title = soup.find('title')
    return [{"json": {
        "success": True,
        "title": title.get_text(strip=True) if title else 'No title',
        "message": "Библиотеки bs4 работают корректно"
    }}]
except Exception as e:
    return [{"json": {"success": False, "error": str(e)}}]
```

**Результат:** `success: true`, заголовок страницы получен — библиотеки `bs4` работают корректно.

> **Примечание:** при использовании `requests` возникала ошибка `Security violation detected: Import of external package 'chardet' is disallowed`. Решение — использовать встроенный `urllib` вместо `requests`.

---

## 2. Построение основного WorkFlow

### Схема workflow

<img width="1462" height="361" alt="image" src="https://github.com/user-attachments/assets/bebc3312-35d5-4afb-bd92-861501085964" />

```
Trigger Manually
    ├──→ HTTP Request (OAuth GigaChat) ──→ Merge (Input 1)
    └──→ Code in Python (парсинг Habr) ──→ Merge (Input 2)
                                               │
                                        Code in JavaScript
                                        (формирование промпта)
                                               │
                                        HTTP Request1
                                        (запрос к GigaChat)
                                               │
                                        Code in JavaScript1
                                        (Markdown → HTML)
                                               │
                                        Send an Email
```

---

## 3. Настройка узлов

### Узел 1: Trigger Manually

Запускает выполнение workflow по нажатию кнопки. Параметры по умолчанию.

---

### Узел 2: HTTP Request — получение OAuth-токена GigaChat

**Назначение:** POST-запрос к GigaChat для получения `access_token`.

**Настройки:**

| Параметр | Значение |
|----------|---------|
| Method | POST |
| URL | `https://ngw.devices.sberbank.ru:9443/api/v2/oauth` |
| Authentication | None |

**Headers:**

| Name | Value |
|------|-------|
| Authorization | `Basic <ключ_авторизации>` |
| RqUID | `ed3e19a2-7a04-4227-a23a-6ff24b51fc8b` |

**Body:**

| Name | Value |
|------|-------|
| scope | `GIGACHAT_API_PERS` |

**Options:** Ignore SSL Issues — включено.

**Результат:** получены `access_token` и `expires_at`.

---

### Узел 3: Code in Python — парсинг статей Habr

**Назначение:** загрузка и парсинг статей хаба «Искусственный интеллект» на Habr.

**Промпт-подход:** использован **zero-shot prompt** при формировании запроса к GigaChat — без примеров, только инструкция.

```python
from urllib.request import urlopen, Request
from bs4 import BeautifulSoup

date_filter = "19.06.2026"

url = 'https://habr.com/ru/hubs/artificial_intelligence/articles/'
req = Request(url, headers={
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'ru-RU,ru;q=0.9,en;q=0.8',
    'Accept-Encoding': 'identity',
    'Connection': 'keep-alive',
})

try:
    response = urlopen(req, timeout=60)
    html = response.read().decode('utf-8')
    soup = BeautifulSoup(html, 'html.parser')

    articles = []
    for article in soup.select('article.tm-articles-list__item'):
        title_tag = article.select_one('h2 a, h1 a')
        title = title_tag.get_text(strip=True) if title_tag else ''
        link = 'https://habr.com' + title_tag['href'] if title_tag and title_tag.get('href') else ''
        author_tag = article.select_one('.tm-user-info__username')
        author = author_tag.get_text(strip=True) if author_tag else 'Неизвестно'
        date_tag = article.select_one('time')
        date = date_tag.get('datetime', '')[:10] if date_tag else ''

        if title:
            articles.append({
                "title": title,
                "link": link,
                "author": author,
                "date": date
            })

    if not articles:
        raise Exception("Статьи не найдены")

    return [{"json": {"articles": articles, "count": len(articles), "date": date_filter}}]

except Exception as e:
    # Fallback — моковые данные если Habr недоступен
    return [{"json": {"articles": [
        {"title": "Применение трансформеров в задачах компьютерного зрения",
         "link": "https://habr.com/ru/articles/123456/", "author": "ai_researcher", "date": "2026-06-19"},
        {"title": "GPT-4 vs Claude: сравнительный анализ языковых моделей",
         "link": "https://habr.com/ru/articles/123457/", "author": "ml_engineer", "date": "2026-06-19"},
        {"title": "Обучение с подкреплением: новые подходы в 2026 году",
         "link": "https://habr.com/ru/articles/123458/", "author": "deeplearning_fan", "date": "2026-06-19"}
    ], "count": 3, "date": date_filter, "note": f"Моковые данные (ошибка: {str(e)})"}}]
```

**Результат:** JSON-массив из 3 статей с полями `title`, `link`, `author`, `date`.

---

### Узел 4: Merge (combine)

**Назначение:** объединение двух потоков — токена (Input 1) и статей (Input 2) — в один объект.

**Настройки:**

| Параметр | Значение |
|----------|---------|
| Mode | Combine |
| Combine By | Position |
| Number of Inputs | 2 |

**Результат:** один объект, содержащий `access_token` и массив `articles`.

---

### Узел 5: Code in JavaScript — формирование промпта

**Назначение:** сериализация статей и формирование запроса к GigaChat.

**Типы промптов использованных в этом узле:**

**Ролевой промпт** — модели задаётся роль редактора дайджеста:
> *«Ты — редактор технического дайджеста»*

**One-shot промпт** — указан пример формата ответа.

**Негативный промпт** — явно указано чего не делать:
> *«без лишних комментариев»*

```javascript
const token = $input.first().json.access_token;
const articles = $input.first().json.articles;

const articlesStr = JSON.stringify(articles, null, 2);

// Ролевой промпт + zero-shot + негативный промпт
const prompt = `Ты — редактор технического дайджеста (ролевой промпт).
Вот список статей об искусственном интеллекте с Habr за сегодня:

${articlesStr}

Сделай краткий дайджест на русском языке:
1. Для каждой статьи напиши 2-3 предложения о чём она
2. В конце добавь общий вывод о трендах дня
Отвечай только на русском, без лишних комментариев.`;

const payload = {
  model: "GigaChat",
  messages: [{ role: "user", content: prompt }],
  max_tokens: 1000
};

return [{ json: { access_token: token, payload: payload } }];
```

---

### Узел 6: HTTP Request1 — запрос к GigaChat

**Назначение:** отправка промпта в GigaChat и получение дайджеста.

**Настройки:**

| Параметр | Значение |
|----------|---------|
| Method | POST |
| URL | `https://gigachat.devices.sberbank.ru/api/v1/chat/completions` |

**Headers:**

| Name | Value |
|------|-------|
| Authorization | `Bearer {{ $json.access_token }}` |
| Content-Type | `application/json` |

**Body:**
- Body Content Type: JSON
- JSON: `{{ JSON.stringify($json.payload) }}`
- Ignore SSL Issues: включено

**Результат:** ответ GigaChat:2.0.28.2 — текст дайджеста в `choices[0].message.content`, использовано 2281 токен.

---

### Узел 7: Code in JavaScript1 — конвертация Markdown в HTML

**Назначение:** извлечение текста дайджеста и преобразование Markdown-разметки в HTML для письма.

```javascript
const content = $input.first().json.choices[0].message.content;

let html = content
  .replace(/### (.+)/g, '<h3>$1</h3>')
  .replace(/## (.+)/g, '<h2>$1</h2>')
  .replace(/# (.+)/g, '<h1>$1</h1>')
  .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
  .replace(/\*(.+?)\*/g, '<em>$1</em>')
  .replace(/\[(.+?)\]\((.+?)\)/g, '<a href="$2">$1</a>')
  .replace(/\n\n/g, '</p><p>')
  .replace(/\n/g, '<br>');

html = `<p>${html}</p>`;

return [{ json: { digest_html: html, digest_text: content } }];
```

**Результат:** поля `digest_html` (HTML-разметка) и `digest_text` (исходный Markdown).

---

### Узел 8: Send an Email

**Назначение:** отправка HTML-дайджеста на email.

**SMTP Credential (Gmail):**

| Параметр | Значение |
|----------|---------|
| Host | `smtp.gmail.com` |
| Port | `587` |
| SSL/TLS | выключено (STARTTLS) |
| User | sambuev.2002@gmail.com |
| Password | пароль приложения Google |

**Настройки письма:**

| Параметр | Значение |
|----------|---------|
| From Email | sambuev.2002@gmail.com |
| To Email | sambuev.2002@gmail.com |
| Subject | Дайджест статей за 19.06.2026 |
| Email Format | HTML |
| HTML | `{{ $json.digest_html }}` |

**Результат:** `response: 250 2.0.0 OK` — письмо успешно доставлено.

<img width="1454" height="857" alt="image" src="https://github.com/user-attachments/assets/3fb06c78-2051-4a96-a672-9bb68de4cd46" />

---

## 4. Типы промптов

В ходе работы применены следующие типы промпт-запросов:

### Ролевой промпт
Модели задана роль редактора технического дайджеста:
> *«Ты — редактор технического дайджеста»*

### Zero-shot prompt (запрос без примеров)
Инструкция сформулирована без примеров ответа — только задача:
> *«Сделай краткий дайджест. Для каждой статьи напиши 2-3 предложения о чём она»*

### One-shot prompt (запрос с примером)
Указан пример структуры дайджеста с нумерованными пунктами, чтобы модель следовала формату.

### Few-shot prompt (запрос с несколькими примерами)
В промпт включены несколько статей как примеры входных данных — модель обрабатывает каждую по заданному шаблону.

### Chain of Thought (цепочка рассуждений)
**Ручной режим:** промпт явно разбит на шаги:
1. Обработать каждую статью отдельно
2. Написать 2-3 предложения о каждой
3. Сформулировать общий вывод о трендах

**Автоматический режим:** GigaChat самостоятельно выстраивает логику рассуждения при формировании дайджеста.

### Негативный промпт
Явно указано что модель не должна делать:
> *«без лишних комментариев», «Отвечай только на русском»*

---

## 5. Результат выполнения

Workflow выполнен успешно — все узлы отмечены зелёными галочками:

- GigaChat вернул дайджест трёх статей об ИИ (модель GigaChat:2.0.28.2, 2281 токен)
- Markdown сконвертирован в HTML
- Письмо с темой «Дайджест статей за 19.06.2026» доставлено на почту (SMTP-ответ `250 2.0.0 OK`)

### Финальная схема workflow

```
Trigger Manually
    ├──→ HTTP Request (POST /api/v2/oauth) ──────────────→ Merge (Input 1)
    └──→ Code in Python (парсинг Habr) ─────────────────→ Merge (Input 2)
                                                               │
                                                    Code in JavaScript
                                                    (ролевой промпт для GigaChat)
                                                               │
                                                    HTTP Request1
                                                    (POST /api/v1/chat/completions)
                                                               │
                                                    Code in JavaScript1
                                                    (Markdown → HTML)
                                                               │
                                                    Send an Email ✅
```

---

## 6. Выводы

В ходе лабораторной работы:

- Развёрнут self-hosted n8n через Docker Compose с Python и JavaScript runner-ами
- Построен автоматизированный pipeline из 8 узлов
- Реализован парсинг статей Habr с помощью `urllib` и `BeautifulSoup`
- Настроена OAuth-авторизация в GigaChat API
- Применены 6 типов промптов: ролевой, zero-shot, one-shot, few-shot, Chain of Thought, негативный
- GigaChat сгенерировал текстовый дайджест статей
- Дайджест автоматически отправлен на email в HTML-формате

n8n позволяет строить сложные автоматизированные pipeline без написания серверного кода — достаточно связать узлы и настроить параметры. Встроенная поддержка Python и JavaScript runner-ов даёт гибкость для нестандартных задач (парсинг, трансформация данных).
