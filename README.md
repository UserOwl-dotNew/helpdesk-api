# Helpdesk API · лабораторная №9

Регистрация, вход по паролю и профиль пользователя по Bearer JWT.
Архив включает изменения лабораторной №8, поскольку исходный коммит
репозитория — `cf85e3b` (ЛР №7).

## Запуск лабораторной №9 в PowerShell

Распакуй архив в корень проекта с заменой совпадающих файлов. Запусти
PostgreSQL и используй свою строку `DATABASE_URL` из `.env` или окружения.

```powershell
if (-not (Test-Path .venv)) { python -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:SECRET_KEY = .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Команда создаёт ключ в текущем PowerShell. Чтобы сохранить ключ между
запусками, задай `SECRET_KEY` в локальном `.env`. Новый ключ делает
ранее выданные токены недействительными. В архиве значение ключа пустое.

На базе ЛР №8 миграция добавляет `users.password_hash` и
`users.is_active`, целевая ревизия — `0006 (head)`. Старые пользователи
сохраняются с `password_hash = NULL` и `is_active = true`.
Старый `POST /users` создаёт учебные записи без пароля. Для входа
создай новую учётную запись через `POST /auth/register` с другим email.
Остальные маршруты прошлых лабораторных доступны по прежнему контракту.

## Ручная проверка

Вставь весь [lab9-curl-requests.txt](lab9-curl-requests.txt) в отдельное
окно PowerShell. Каждый запуск регистрирует новый тестовый email.
Токен сохраняется в переменной, поэтому вручную копировать его не нужно.

| Сценарий | Результат |
|---|---|
| `POST /auth/register` с email и паролем от 12 до 128 символов | `201`, профиль с `id`, `email`, `display_name`, `is_active` |
| Повторная регистрация | `409` |
| `POST /auth/login` с верным паролем | `200`, access token на 900 секунд |
| Неверный пароль | `401` |
| `GET /users/me` с действующим токеном | `200` |
| `GET /users/me` без токена, с повреждённым или истёкшим токеном | `401` |
| Вход с верным паролем при `is_active=false` | `403` |
| Ранее выданный токен после блокировки пользователя | `401` |
| Невалидное тело регистрации или входа | `422` |

Для проверки блокировки в тестовой БД выполни в PostgreSQL следующий
запрос, подставив email своего тестового аккаунта:

```sql
UPDATE users SET is_active = FALSE WHERE email = 'email-тестового-аккаунта';
```

Повтори запрос входа и запрос профиля с токеном из PowerShell.
Просроченный токен также проверяется автоматическим тестом, поэтому
ждать 15 минут для проверки не требуется.
Отчёт и скриншоты находятся в [REPORT_LAB9.md](REPORT_LAB9.md).

---

# Helpdesk API · лабораторная №8

Основа — [UserOwl-dotNew/helpdesk-api](https://github.com/UserOwl-dotNew/helpdesk-api),
коммит `cf85e3b`. Требуются Python 3.11+ и PostgreSQL.

## Запуск в PowerShell

Распакуй архив в корень проекта с заменой совпадающих файлов. Используй
свой существующий `.env` или задай `DATABASE_URL` в PowerShell.

```powershell
if (-not (Test-Path .venv)) { python -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m app.db.seed_lab8
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Команда миграции требует права владельца таблиц. Если у приложения отдельная
роль, выполни `python -m app.db.migrate upgrade --user postgres`
в окружении проекта вместо прямой команды Alembic. Скрипт запросит пароль
владельца, используя хост и базу из `DATABASE_URL`.

На ревизии `0004` будет добавлен только индекс из `0005`. На свежей базе
применяется вся цепочка. Если таблицы уже есть и `alembic current` пуст,
сначала проверь соответствие схемы, затем отметь совпадающую ревизию
командой `alembic stamp`. Для схемы ЛР №7 с пользователями,
комментариями и владельцами эта ревизия — `0004`.

Загрузка данных добавляет 60 заявок с датами в январе–марте 2026 года,
трёх владельцев и три комментария с разными авторами для заявки
`[LAB8] 01 VPN`. Повторный запуск пропускает уже загруженные заявки.

## Запросы

Вставь строки из [lab8-curl-requests.txt](lab8-curl-requests.txt) в отдельный
PowerShell. Это команды `curl.exe` для локального API. Если в БД уже были
записи, подставь в команды с `owner_id=1` и `/tickets/1/comments`
реальные ID из ответа поиска `[LAB8] 01 VPN` в конце списка.

| Параметр `GET /tickets` | Поведение |
|---|---|
| `status` | Точный статус. Можно передавать `IN_PROGRESS` или `in_progress` |
| `owner_id` | Точный ID владельца |
| `created_after` | Строго позже даты и времени ISO 8601 с часовым поясом |
| `search` | Поиск подстроки без учёта регистра по заголовку или описанию |
| `limit` / `offset` | Размер страницы от 1 до 100, по умолчанию 20. Смещение от 0, по умолчанию 0 |
| `sort` | `created_at` от новых к старым или `priority` от HIGH к LOW |

Ответ списка содержит `items`, `total`, `limit`, `offset`. `total`
считает все совпадения до разбиения на страницы. При равной дате порядок
определяет `id DESC`. В списке возвращаются данные владельца, а в
`GET /tickets/{id}/comments` — данные автора. Старый маршрут
`GET /tickets/count` возвращает общее число заявок.

Проверки `limit=0`, `limit=101`, отрицательного смещения,
`sort=title` и неверной даты должны вернуть `422`. Поиск без совпадений
возвращает `200` с пустым `items` и `total: 0`. Смещение за пределы
результатов сохраняет фактический `total`.

[REPORT_ANSWERS.md](REPORT_ANSWERS.md) содержит отчёт, ответы и результаты
проверок. Swagger доступен по адресу [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).
