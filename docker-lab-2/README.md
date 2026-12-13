# Global Weather Dashboard — ЛР 2 (Docker Compose)

## Архитектура

1. **postgres** — PostgreSQL 16. Хранит погодные данные в постоянном именованном томе `postgres-data`. Пароль получает из Docker secret, а не из `.env`.
2. **weather-init** — одноразовый init-сервис. Дожидается `postgres` со статусом healthy, создаёт таблицу `weather` и индекс, затем успешно завершается.
3. **weather-api** — Flask-приложение под Gunicorn. Отдаёт интерфейс и данные из PostgreSQL. 
4. **weather-collector** — фоновый сборщик Open-Meteo. Периодически получает данные и обновляет таблицу PostgreSQL.

Все сервисы подключены к явно объявленной сети `weather-network`. Три Python-сервиса собираются из одного локального Dockerfile в один образ `weather-dashboard:2.0`, но запускаются разными командами.

## Секреты и подготовка

- `.env` содержит только несекретные параметры Compose и приложения.
- `.secrets/postgres_password.txt` — отдельный файл пароля БД, монтируемый как Compose secret в `/run/secrets/postgres_password`. PostgreSQL использует `POSTGRES_PASSWORD_FILE`; приложение читает файл через `DB_PASSWORD_FILE`.

## Ответы на вопросы лабораторной

### 1. Можно ли ограничивать ресурсы (например, память или CPU) для сервисов в docker-compose.yml? Если да, то как?

Да. В Docker Compose можно задавать ограничения ресурсов сервиса, например:

```yaml
services:
  weather-api:
    cpus: 0.50
    mem_limit: 512m
```

`cpus` ограничивает доступную долю CPU, `mem_limit` — максимальный объём памяти контейнера. Также Compose Specification содержит `deploy.resources.limits`, например `cpus` и `memory`; поддержка и фактическое применение зависят от версии Compose и режима развёртывания. Для обычного Docker Compose на Linux проверяйте итоговую конфигурацию и фактические лимиты командой `docker inspect`.

### 2. Как можно запустить только определённый сервис из docker-compose.yml, не запуская остальные?

Укажите имя сервиса:

```bash
docker compose up -d weather-api
```

Compose также запустит зависимости, объявленные через `depends_on` (в данном проекте это init и PostgreSQL по цепочке). Чтобы не запускать зависимости автоматически, используется `--no-deps`:

```bash
docker compose up -d --no-deps weather-api
```

