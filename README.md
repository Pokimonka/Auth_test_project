## Содержание

- [Описание проекта](#описание-проекта)

- [Аутентификация (Authentication)](#аутентификация-authentication)

- [Модель данных (БД)](#модель-данных-бд)

- [Авторизация (Authorization)](#авторизация-authorization)

- [Scope (own / others)](#scope-own--others)

- [Делегирование и ограничения](#делегирование-и-ограничения)

- [Примеры запросов](#примеры-запросов)

- [Команды для запуска](#команды-для-запуска)

- [Настройка БД](#настройка-бд)


# Auth

Django-приложение с регистрацией, ролями и контентом.

## Требования

- Python 3.10+
- PostgreSQL (установлен и запущен)

## Описание проекта

Backend-приложение реализует **собственную систему аутентификации и авторизации** без использования стандартных permission-механизмов Django/DRF “из коробки”.

Основной акцент проекта:

- проектирование **собственной модели доступа к ресурсам**
- реализация **RBAC (Role-Based Access Control)** через БД
- демонстрация различий **401 / 403** в зависимости от контекста запроса
- управление правами доступа через API (для администраторов)

### Используемые технологии

- Python  
- Django + Django REST Framework  
- PostgreSQL  
- Cookie-based session authentication  
- Docker (опционально)

---

## Аутентификация (Authentication)

### Используемый подход

Аутентификация реализована через **cookie-based session token**:

- при успешном login создаётся запись `UserSession`
- `session_token` сохраняется в HttpOnly-cookie
- при каждом запросе пользователь идентифицируется по cookie

### Основные endpoint’ы

- `POST /api/v1/register/` — регистрация пользователя  
- `POST /api/v1/login/` — вход (установка cookie)  
- `POST /api/v1/logout/` — выход (удаление session + cookie)  
- `GET /api/v1/me/` — информация о текущем пользователе  
- `PATCH /api/v1/me/` — обновление профиля  
- `DELETE /api/v1/me/` — soft delete аккаунта (`is_active = false`)  

### Время жизни сессии

- фиксированное: **7 дней**
- хранится в поле `expires_at`
- при истечении срока действия возвращается **401 Unauthorized**

---

## Модель данных (БД)

### User

| Поле | Описание |
|------|----------|
| id | ID пользователя |  
| first_name | Имя |   
| last_name | Фамилия | 
| surname | Отчество | 
| email | Уникальный email |
| hashed_pass | Хеш пароля |
| is_active | Активен ли аккаунт |
| created_at / updated_at | Метаданные |

---

### Role

Роль — логический контейнер прав доступа (permissions).

| Поле | Описание |
|------|----------|
| id | ID роли |
| role | Название роли |

Примеры ролей:

- `user`
- `moderator`
- `admin`
- `superuser`

---

### Permission

Permission описывает **действие над объектом**.

| Поле | Описание |
|------|----------|
| object | Объект (`users`, `permissions`, `content`, `self_content`, `users_content` и т.д.) |
| action | Действие (`create`, `read`, `update`, `delete`) |

---

### Связи

- `User ↔ Role` — **Many-to-Many**
- `Role ↔ Permission` — **Many-to-Many**

---

### UserSession

| Поле | Описание |
|------|----------|
| user | Пользователь |
| session_token | Уникальный токен |
| created_at | Время создания |  
| expires_at | Время истечения |

---

### Content (демонстрационный бизнес-объект)

Используется для демонстрации owner-scope.

| Поле | Описание |
|------|----------|
| id | ID контента |
| text | Текст |
| user | Владелец |

---

## Авторизация (Authorization)

### Общая модель

Используется **RBAC**:

Пользователь → роли → permissions → доступ к ресурсу

### Проверка доступа

Каждый защищённый endpoint проверяется по схеме:

object + action

### Mapping HTTP → action

| HTTP метод | action |
|-----------|--------|
| GET | read |
| POST | create |
| PATCH / PUT | update |
| DELETE | delete |

### Пример

GET /api/v1/permissions/ → permissions:read
DELETE /api/v1/content/5 → users_content:delete

---

## Scope (own / others)

Для контента используется owner-scope:

- **read** — доступен всем авторизованным пользователям (по аналогии с соцсетями)
- **create / update / delete**:
  - `user` → только свой контент (`self_content`)
  - `moderator / admin / superuser` → любой (`users_content`)

Scope определяется **на уровне view**, а не внутри permission-класса, чтобы:

- permission оставался универсальным
- бизнес-логика не смешивалась с RBAC

---

## Делегирование и ограничения

### Admin

Может:
- назначать роли `user`, `moderator`, `admin`

Не может:
- назначать роль `superuser`
- изменять роли пользователя с ролью `superuser`
- изменять собственные роли

### Superuser

Может:
- управлять ролями
- управлять permissions ролей
- изменять любые правила доступа

---

## Примеры запросов 

### 1 Запрос без cookie

GET /api/v1/permissions/  

Ответ:

401 Unauthorized

### 2 Обычный пользователь → permissions

GET /api/v1/permissions/

Ответ:

403 Forbidden

### 3 Admin → user_roles

GET /api/v1/user_roles/


Ответ:

200 OK


Попытка назначить `superuser`:

PUT /api/v1/user_roles/5
{
"roles": ["superuser"]
}


Ответ:

403 Forbidden


---

### 4 User → удаление чужого контента

DELETE /api/v1/content/10


Ответ:

403 Forbidden


---

### 5 Moderator / Admin → удаление чужого контента

DELETE /api/v1/content/10


Ответ:

200 OK


## Итог

Проект демонстрирует:

- собственную систему аутентификации
- гибкую модель RBAC
- корректное разграничение доступа **401 / 403**
- управление ролями и правами через API
- масштабируемую архитектуру


## Команды для запуска

Выполнять **по порядку** из корня проекта (там, где лежит `manage.py`).

### 1. Окружение и зависимости

```bash
python -m venv venv
source venv/bin/activate   # Linux/macOS
# Windows:  venv\Scripts\activate

pip install -r requirements.txt
```

### 2. База данных

Создайте БД в PostgreSQL. По умолчанию в настройках: имя `test_db_for_task`, пользователь `postgres`, пароль `password`, хост `127.0.0.1`, порт `5432`.

**Linux/macOS:**

```bash
# Если у пользователя postgres другой пароль — задайте его в pg_hba или создайте БД через psql
createdb -U postgres test_db_for_task
```

**Windows:** создайте БД через pgAdmin или:

```bash
psql -U postgres -c "CREATE DATABASE test_db_for_task;"
```

Если у вас другие имя БД, пользователь или пароль — задайте переменные окружения перед `migrate` и `runserver` (см. раздел «Настройка БД») или измените `app/settings.py`.

### 3. Миграции и тестовые данные

```bash
python manage.py migrate
python manage.py demo
```

### 4. Запуск сервера

```bash
python manage.py runserver
```

Приложение будет доступно по адресу: http://127.0.0.1:8000/

---

**Кратко (если venv и БД уже есть):**

```bash
source venv/bin/activate   # или venv\Scripts\activate на Windows
pip install -r requirements.txt
python manage.py migrate
python manage.py demo
python manage.py runserver
```

## Настройка БД

Параметры по умолчанию заданы в `app/settings.py`. Можно переопределить их переменными окружения (удобно при разном окружении у разных людей):

| Переменная        | По умолчанию        |
|-------------------|---------------------|
| `DB_NAME`         | test_db_for_task    |
| `DB_USER`         | postgres            |
| `DB_PASSWORD`     | password            |
| `DB_HOST`         | 127.0.0.1           |
| `DB_PORT`         | 5432                |

Пример (Linux/macOS):

```bash
export DB_USER=myuser DB_PASSWORD=mypass DB_NAME=auth_db
python manage.py migrate
python manage.py runserver
```

## Что делают команды

| Команда | Описание |
|--------|----------|
| `python manage.py migrate` | Создаёт таблицы и заполняет роли/права из миграции |
| `python manage.py demo` | Регистрирует тестовых пользователей, назначает роли и создаёт контент |

## Тестовые пользователи (после `demo`)

| Email | Пароль | Роли |
|-------|--------|------|
| super@example.com | Password123 | superuser |
| admin_candidate@example.com | Password123 | user, admin |
| moder_candidate@example.com | Password123 | user, moderator |
| simple1@example.com, simple2@example.com | Password123 | user |
