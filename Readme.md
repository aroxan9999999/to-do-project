# README

## Docker Compose команды

```bash
make start       # Запуск контейнеров
```

```bash
make stop        # Остановка контейнеров
```

```bash
make build       # Пересборка без кэша
```

```bash
make exec s=web  # Войти в контейнер (пример: s=web)
```

```bash
make logs        # Логи
```

```bash
make restart     # Перезапуск
```

```bash
make clean       # Очистка с volume
```

```bash
make status      # Статус контейнеров
```

## === Django утилиты ===

```bash
make makemigrations   # Создание миграций
```

```bash
make migrate          # Применение миграций
```

```bash
make createsuperuser  # Создание суперпользователя
```

```bash
make test             # Запуск тестов
```

## API документация

- http://127.0.0.1:8000/api/docs/ — Swagger UI (с кнопкой Authorize).
- http://127.0.0.1:8000/api/redoc/ — ReDoc (альтернативная документация).
- http://127.0.0.1:8000/api/schema/ — JSON схема OpenAPI.

---

## Настройки

В `settings.py` необходимо указать только:

```python
BOT_TOKEN = "ваш_токен_бота"
```

---

## Запуск без Docker

```bash
sudo apt-get update
sudo apt-get install -y redis-server
sudo systemctl enable redis-server
sudo systemctl start redis-server
```

Установка зависимостей:

```bash
pip install -r requirements.txt
```

Запуск воркера Celery:

```bash
celery -A todo_project worker -l info > worker.log 2>&1 &
```

Запуск планировщика Celery Beat:

```bash
celery -A todo_project beat -l info > beat.log 2>&1 &
```

Запуск бота:

```bash
python -m bot.main
```

Запуск Django:

```bash
python manage.py runserver
```