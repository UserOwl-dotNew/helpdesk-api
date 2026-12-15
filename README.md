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
