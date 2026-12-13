# LMS Platform API (Платформа онлайн-обучения)

REST API бэкенд-приложение для платформы онлайн-обучения на базе Django и Django REST Framework. Проект позволяет управлять курсами и уроками, оформлять подписки на обновления, принимать оплату через Stripe и выполнять фоновые и периодические рассылки с помощью Celery.

## Содержание

- [Технологии](#технологии)
- [Использование](#использование)
- [Разработка](#разработка)
- [Тестирование](#тестирование)
- [Deploy и Docker Compose](#deploy-и-docker-compose)
- [Contributing](#contributing)
- [FAQ](#faq)
- [Команда проекта](#команда-проекта)

## Технологии

- [Python 3.13](https://python.org)
- [Django 6.0](https://www.djangoproject.com/)
- [Django REST Framework](https://django-rest-framework.org)
- [PostgreSQL 16](https://postgresql.org)
- [Redis 7](https://redis.io)
- [Celery](https://celeryq.dev) & [django-celery-beat](https://pypi.org)
- [SimpleJWT](https://readthedocs.io) — JWT-аутентификация
- [drf-spectacular](https://readthedocs.io) — документация OpenAPI (Swagger / ReDoc)
- [Stripe API](https://stripe.com) — интеграция онлайн-оплаты
- [Docker](https://docker.com) & [Docker Compose](https://docker.com)
- [Poetry](https://python-poetry.org) — управление зависимостями

## Использование

После запуска проекта интерактивная документация API доступна в браузере:

- **Swagger UI:** `http://localhost:8000/api/docs/`
- **ReDoc:** `http://localhost:8000/api/redoc/`
- **Админ-панель Django:** `http://localhost:8000/admin/`

Основные эндпоинты:
- `POST /register/` — регистрация нового пользователя по email
- `POST /login/` — получение пары JWT-токенов (`access` и `refresh`)
- `GET, POST /courses/` — просмотр и создание учебных курсов
- `GET /lessons/`, `POST /lessons/create/` — управление уроками курса
- `POST /subscriptions/` — подписка и отписка от обновлений курса
- `POST /payments/create/` — создание платежа и генерация ссылки на оплату в Stripe

## Разработка

### Требования

Для локального запуска без Docker потребуются:
- Python 3.13+
- Poetry
- PostgreSQL 16+
- Redis 7+

### Установка зависимостей

1. Клонируйте репозиторий и перейдите в директорию проекта:
   ```bash
   git clone https://github.com
   cd lms_drf_project
   ```

2. Установите зависимости через Poetry:
   ```bash
   poetry install
   ```

3. Создайте файл `.env` на основе `.env.sample` и заполните переменные окружения (`SECRET_KEY`, параметры подключения к БД и Redis, ключ `STRIPE_API_KEY`).

### Запуск Development сервера

Примените миграции и запустите сервер разработки Django:
```bash
poetry run python manage.py migrate
poetry run python manage.py runserver
```

Для локального запуска Celery на Windows (отдельными терминалами):
```bash
poetry run celery -A config worker -l INFO -P eventlet
poetry run celery -A config beat -l INFO --scheduler django_celery_beat.schedulers:DatabaseScheduler
```

## Тестирование

Проект покрыт юнит- и интеграционными тестами на базе `APITestCase` (проверка CRUD, прав доступа модераторов и владельцев, валидаторов, подписок, оплаты Stripe и задач Celery).

Для запуска тестов и проверки покрытия выполните:
```bash
poetry run coverage run --source='.' manage.py test
poetry run coverage report
```

Проверка качества кода линтерами и анализатором типов:
```bash
poetry run flake8 .
poetry run black .
poetry run isort .
poetry run mypy .
```

## Deploy и Docker Compose

Проект упакован в многоконтейнерное приложение (`Dockerfile` + `docker-compose.yml`) и запускается единой командой.

### Архитектура сервисов

- **`db`** (`postgres:16-alpine`) — база данных PostgreSQL с постоянным хранилищем (`postgres_data`) и `healthcheck`. Доступна только внутри сети Docker (`expose: 5432`).
- **`redis`** (`redis:7-alpine`) — брокер сообщений Celery с постоянным хранилищем (`redis_data`) и `healthcheck`. Доступен только внутри сети Docker (`expose: 6379`).
- **`web`** — Django-приложение, автоматически применяющее миграции при старте и доступное снаружи по порту `8000` (`ports: 8000:8000`).
- **`celery`** — воркер для асинхронной отправки уведомлений подписчикам при обновлении курса.
- **`celery-beat`** — планировщик периодических задач (ежедневная деактивация неактивных пользователей).

### Запуск через Docker Compose

1. Скопируйте шаблон переменных окружения в файл `.env`:
   ```bash
   cp .env.sample .env
   ```
   Убедитесь, что в `.env` указаны имена сервисов Docker-сети:
   ```env
   POSTGRES_HOST=db
   CELERY_BROKER_URL=redis://redis:6379/0
   CELERY_RESULT_BACKEND=redis://redis:6379/0
   ```

2. Соберите образы и запустите все контейнеры в фоновом режиме:
   ```bash
   docker compose up -d --build
   ```

3. Проверьте статус контейнеров:
   ```bash
   docker compose ps
   ```

### Полезные команды Docker Compose

- Просмотр логов сервисов в реальном времени:
  ```bash
  docker compose logs -f web
  docker compose logs -f celery
  ```
- Создание суперпользователя внутри контейнера:
  ```bash
  docker compose exec web python manage.py createsuperuser
  ```
- Остановка и удаление контейнеров (данные БД и Redis сохраняются в volumes):
  ```bash
  docker compose down
  ```

## Contributing

Разработка ведётся по модели `git-flow`:
1. От ветки `develop` создаётся ветка новой задачи (`feature/...`).
2. Весь новый код сопровождается аннотациями типов (`mypy`), докстрингами на русском языке и проходит проверку `flake8`, `black` и `isort` (длина строки до 119 символов).
3. Изменения оформляются через Pull Request в целевую ветку с описанием выполненных задач.

## FAQ

### Почему при запуске в Docker в `.env` нужно указывать `db` и `redis` вместо `localhost`?

Внутри Docker Compose каждый сервис работает в собственном изолированном контейнере, поэтому `localhost` указывает на сам контейнер. Имена сервисов (`db` и `redis`) выступают в роли сетевых хостов в общей виртуальной сети Docker.

### Сохраняются ли данные базы после перезапуска контейнеров?

Да, для PostgreSQL (`postgres_data`), Redis (`redis_data`) и загруженных медиафайлов (`media_volume`) настроены именованные тома (volumes), которые сохраняются при выполнении `docker compose stop` и `docker compose down`.

## Команда проекта

- **Keaton-F** — Python Backend Developer ([GitHub](https://github.com))
