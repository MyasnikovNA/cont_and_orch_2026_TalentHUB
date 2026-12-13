# ЛР 3. Kubernetes — Nextcloud + PostgreSQL

## Часть 1.

## Часть 2. Создание объектов через CLI

### 1. Манифесты и секреты

- `pg_configmap.yml` — имя БД.
- `secret.yml` — два объекта Secret: учетные данные PostgreSQL и пароль администратора Nextcloud. 
- `pg_service.yml`, `pg_deployment.yml` — сервис NodePort и Deployment PostgreSQL.
- `nextcloud_configmap.yml` — неконфиденциальные переменные Nextcloud.
- `nextcloud.yml` — Deployment с startup, liveness и readiness probes.

### 2. PostgreSQL

```bash
minikube kubectl -- create -f secret.yml
minikube kubectl -- create -f pg_configmap.yml
minikube kubectl -- create -f pg_service.yml
minikube kubectl -- create -f pg_deployment.yml
minikube kubectl -- rollout status deployment/postgres --timeout=300s
```

### 3. Nextcloud и проверка логов

```bash
minikube kubectl -- create -f nextcloud_configmap.yml
minikube kubectl -- create -f nextcloud.yml
minikube kubectl -- logs -f deployment/nextcloud
```


```bash
minikube kubectl -- rollout status deployment/nextcloud --timeout=1200s
minikube kubectl -- get pods
```

## Часть 3. Подключение извне

```bash
minikube kubectl -- expose deployment nextcloud --type=NodePort --port=80
minikube kubectl -- describe service/nextcloud
minikube service nextcloud --url
```

```bash
minikube ip
minikube kubectl -- exec deployment/nextcloud -- php /var/www/html/occ config:system:set trusted_domains 2 --value="$(minikube ip)"
minikube kubectl -- port-forward service/nextcloud 8080:80
```

### Dashboard (дополнительный шаг)

```bash
minikube dashboard --url
```

## Ответы на дополнительные вопросы

**Важен ли порядок манифестов?** API может принять Deployment раньше ConfigMap или Secret, но контейнер не запустится до появления обязательных ссылок. Service можно создать до или после Deployment: endpoints появятся после готовности подходящих Pod. PostgreSQL должен быть готов до автоматической установки Nextcloud.

**Что случится при масштабировании PostgreSQL 1 → 0 → 1?** При 0 Pod исчезнет, Service останется без доступных endpoints, Nextcloud потеряет соединение с БД. При 1 будет создан новый Pod; в данной лабораторной нет PVC, поэтому PostgreSQL инициализирует новую пустую БД. Nextcloud сохранит свою конфигурацию, пока его Pod существует, но таблицы приложения исчезнут, поэтому нормальная работа не восстановится автоматически. PVC для PostgreSQL и Nextcloud нужен для сохранения состояния при пересоздании Pod; намеренно не добавлен, чтобы воспроизвести вопрос методички.

```bash
minikube kubectl -- scale deployment/postgres --replicas=0
minikube kubectl -- get pods
minikube kubectl -- get endpointslices -l kubernetes.io/service-name=postgres-service
minikube kubectl -- scale deployment/postgres --replicas=1
minikube kubectl -- rollout status deployment/postgres --timeout=300s
```

## Скриншоты для отчета

![Установленный minikube](screenshots/01.png)
![Настройка PostgreSQL и создание секркта](screenshots/02.png)
![Запуск PostgreSQL](screenshots/03.png)
![Проверка PostgreSQL](screenshots/04.png)
![Настройка Nextcloud](screenshots/05.png)
![Запуск Nextcloud](screenshots/06.png)
![Статус подов](screenshots/07.png)
![Проброс портов на удаленный сервер](screenshots/08.png)
![Nextcloud](screenshots/10.png)
![Dashboard](screenshots/11.png)
