# Система моніторингу навантаження бази даних

## Опис

Цей застосунок є частиною системи моніторингу, яка генерує навантаження на PostgreSQL базу даних та збирає метрики через Prometheus та Grafana.

## Принцип роботи

### Компоненти системи:

1. **Flask API** (`app/main.py`) - веб-сервер з наступними функціями:
   - **Авторизація**: використовує SQLite для зберігання користувачів та JWT токени для аутентифікації
   - **Генератор даних**: фоновий потік, який створює фейкові дані (ім'я, email, робота) та записує їх у PostgreSQL
   - **API ендпоінти**:
     - `POST /login` - авторизація користувача (повертає JWT токен)
     - `GET /status` - перевірка статусу генератора (публічний)
     - `POST /control` - керування генератором: вмикання/вимикання (захищений, потребує токен)

2. **PostgreSQL** - основна база даних для зберігання згенерованих даних

3. **Postgres Exporter** - збирає метрики з PostgreSQL для Prometheus

4. **Prometheus** - збирає та зберігає метрики

5. **Grafana** - візуалізує метрики в дашбордах

### Як працює генератор:

- Генератор працює у фоновому потоці
- Коли активний (`GENERATOR_ACTIVE = True`), він:
  - 70% випадків: додає нові записи в таблицю `users`
  - 30% випадків: виконує SELECT запити для читання
  - Робить паузи між операціями (0.1-0.3 секунди)

## Як запустити

### Вимоги:
- Docker та Docker Compose

### Інструкція:

1. **Клонуйте репозиторій** (якщо ще не зроблено)

2. **Запустіть всі сервіси**:
   ```bash
   docker-compose up -d
   ```

3. **Перевірте, що всі контейнери запущені**:
   ```bash
   docker-compose ps
   ```

### Доступ до сервісів:

- **Flask API**: http://localhost:5000
- **Grafana**: http://localhost:3000 (логін: `admin`, пароль: `admin`)
- **Prometheus**: http://localhost:9090
- **PostgreSQL**: localhost:5432

### Використання API:

1. **Авторизація** (отримати токен):
   ```bash
   curl -X POST http://localhost:5000/login \
     -H "Content-Type: application/json" \
     -d '{"username": "admin", "password": "admin123"}'
   ```

2. **Перевірка статусу**:
   ```bash
   curl http://localhost:5000/status
   ```

3. **Запуск генератора**:
   ```bash
   curl -X POST http://localhost:5000/control \
     -H "Content-Type: application/json" \
     -H "Authorization: Bearer YOUR_TOKEN_HERE" \
     -d '{"action": "start"}'
   ```

4. **Зупинка генератора**:
   ```bash
   curl -X POST http://localhost:5000/control \
     -H "Content-Type: application/json" \
     -H "Authorization: Bearer YOUR_TOKEN_HERE" \
     -d '{"action": "stop"}'
   ```

### Зупинка системи:

```bash
docker-compose down
```

Для повного видалення даних (включно з томом PostgreSQL):
```bash
docker-compose down -v
```

## Дефолтні облікові дані

- **Користувач API**: `admin` / `admin123`
- **Grafana**: `admin` / `admin`
- **PostgreSQL**: `myuser` / `mypassword` (база: `monitoring_db`)

## Структура проекту

```
inf_systems/
├── app/
│   ├── Dockerfile
│   ├── main.py          # Flask додаток
│   └── requirements.txt
├── prometheus/
│   └── prometheus.yml   # Конфігурація Prometheus
├── docker-compose.yml   # Оркестрація сервісів
└── README.md
```

