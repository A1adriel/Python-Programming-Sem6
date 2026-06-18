# Hugo-сайт на SourceCraft

Статический сайт на [Hugo](https://gohugo.io/), публикуемый через **SourceCraft Sites** с CI/CD.

## Структура репозитория

```text
.
├── .sourcecraft/
│   ├── ci.yaml          # CI/CD-пайплайн
│   └── sites.yaml       # Конфигурация SourceCraft Sites
├── .markdownlint.json   # Правила проверки Markdown
├── hugo.toml            # Конфигурация Hugo
└── content/
    └── posts/           # Статьи в формате Markdown
```

## CI/CD-пайплайн

При каждом пуше в `main` запускаются два задания параллельно.

### Задание 1 — `lint-markdown`

| Шаг | Инструмент         | Что проверяет                           |
| --- | ------------------ | --------------------------------------- |
| 1.1 | `markdownlint-cli` | Синтаксис и стиль Markdown              |
| 1.2 | `remark`           | Структура документа                     |
| 1.3 | Python-скрипт      | Наличие `title` в front-matter          |

### Задание 2 — `build-hugo`

| Шаг | Что делает                                      |
| --- | ----------------------------------------------- |
| 2.1 | Устанавливает Hugo Extended и собирает сайт     |
| 2.2 | Публикует папку `public/` в ветку `release`     |

SourceCraft Sites автоматически подхватывает ветку `release` и публикует сайт.

## Быстрый старт

### 1. Клонировать репозиторий

```bash
git clone https://git.sourcecraft.dev/<org>/<repo>.git
```

### 2. Добавить секрет `SC_DEPLOY_TOKEN`

В **Настройки репозитория → Секреты** добавьте персональный токен SourceCraft
с именем `SC_DEPLOY_TOKEN`.

Создать токен: **Профиль → Безопасность → Персональные токены**

### 3. Указать свой baseURL в `hugo.toml`

```toml
baseURL = "https://<ORG-SLUG>.sourcecraft.site/<REPO-NAME>/"
```

### 4. Запушить

```bash
git add .
git commit -m "init: первый коммит"
git push origin main
```

## Локальная сборка

```bash
hugo server -D
hugo --minify
```

## Адрес сайта

После успешного пайплайна сайт доступен по адресу:

```text
https://<ORG-SLUG>.sourcecraft.site/<REPO-NAME>/
```
