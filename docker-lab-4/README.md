# Лабораторная работа № 4. Развёртывание приложения в Minikube

## 1. Как устроено приложение

Вместо четырёх сервисов Compose получилось три Deployment и один тип init-контейнера.

| Компонент из ЛР 2 | Реализация в Kubernetes |
| --- | --- |
| postgres | Deployment с PostgreSQL 16 и внутренний Service на порту 5432. |
| weather-init | Init-контейнер запускает `python init_db.py` перед стартом API и сборщика. |
| weather-api | Deployment с Flask и Gunicorn. Service типа NodePort открывает доступ к сайту. |
| weather-collector | Deployment с фоновым скриптом `collector.py`. Обновляет погоду каждые 6 часов. |

Исходники лежат в [app](app), манифесты — в [k8s](k8s). В [ConfigMap](k8s/00-configmap.yaml) вынесены настройки подключения и интервал обновления. Адрес базы внутри кластера совпадает с именем сервиса `postgres`. Пароль подключается из Secret как файл. Для него используется каталог `/run/secrets`, поэтому в подах отключено автоматическое подключение токена Kubernetes в этот каталог. Приложению он не нужен.

## 2. Запуск Minikube и сборка образа

Работа выполнена на Debian 12 с установленными Docker и Minikube. Все команды выполняются из корня проекта в одном терминале. 

```bash
minikube start --driver=docker
minikube status
minikube kubectl -- get nodes

docker build -t weather-dashboard:4.0 .
docker pull postgres:16-alpine
minikube image load weather-dashboard:4.0
minikube image load postgres:16-alpine
minikube image ls | grep -E 'weather-dashboard|postgres'
```

API, сборщик и init-контейнер используют один образ из [Dockerfile](Dockerfile). У них разные команды запуска. 

![Состояние Minikube, узел и загруженные образы](screenshots/cluster.png)

## 3. Создание ресурсов

При первом запуске создаём случайный пароль. Secret должен сохраняться, пока используется тот же том с базой.

```bash
openssl rand -hex 24 | tr -d '\n' | minikube kubectl -- create secret generic postgres-secret --from-file=postgres_password=/dev/stdin
```

Применяем манифесты и проверяем результат. 

```bash
minikube kubectl -- apply -f k8s/
minikube kubectl -- wait --for=condition=Available deployment -l lab=lab4 --timeout=180s
minikube kubectl -- get deployments,pods -l lab=lab4
minikube kubectl -- get svc,pvc -l lab=lab4
minikube kubectl -- get configmap weather-config
minikube kubectl -- get secret postgres-secret
```

При повторном применении без изменений kubectl выводит `unchanged`. У всех трёх подов статус `Running` и готовность `1/1`. Статус `Bound` означает, что PostgreSQL получил том.

![Результат повторного применения манифестов и состояние ресурсов](screenshots/resources.png)

## 4. Проверка приложения

Для PostgreSQL готовность проверяет утилита `pg_isready`. У API проверка liveness обращается к главной странице, а readiness вызывает `/health`. Этот адрес проверяет подключение к базе запросом `SELECT 1`.

```bash
minikube kubectl -- logs deploy/weather-api -c weather-init
minikube kubectl -- logs deploy/weather-collector -c weather-collector
URL=$(minikube service weather-api --url)
echo "$URL"
curl "$URL/health"
minikube kubectl -- exec deploy/postgres -- psql -U weather_app weather -c 'SELECT count(*) FROM weather'
```

Сборщику нужно время на первый обход городов. После сообщения `Updated 55 records` запрос к таблице вернул 55 строк. API и база ответили `ok`.

![Логи, ответ API и число строк в таблице weather](screenshots/check.png)

На машине с Minikube сайт доступен по адресу из `echo "$URL"`. При работе с удалённым сервером можно открыть SSH-туннель на своём компьютере. Вместо адреса ниже нужно подставить текущие IP и порт из вывода Minikube, а вместо `user@server` — логин и адрес сервера.

```bash
ssh -N -L 8080:192.168.49.2:31988 user@server
```

Пока туннель работает, страница доступна по адресу http://localhost:8080.

![Страница с погодой из базы PostgreSQL](screenshots/dashboard.png)

## Вывод

Сборщик записывает данные в PostgreSQL, а API читает их и показывает на странице. 
