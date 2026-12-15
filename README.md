# Helpdesk API · лабораторная №7

Учебное API обработки заявок. Лабораторная №7 добавляет пользователей,
владельцев заявок, комментарии и правила переходов статуса.

Основа — [UserOwl-dotNew/helpdesk-api](https://github.com/UserOwl-dotNew/helpdesk-api),
коммит `bd1bcee`. Требуются Python 3.11+ и PostgreSQL.

## Распаковка и настройка

Распакуйте архив в корень репозитория с заменой совпадающих файлов.
Остановите старый экземпляр API перед миграцией. Текущий `.env` сохраните.
Для первой установки создайте `.env` из `.env.example` и впишите реальные
данные подключения. Переменная `DATABASE_URL` в окружении имеет приоритет.

PowerShell:

```powershell
if (-not (Test-Path .venv)) { python -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Bash:

```bash
test -d .venv || python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
test -f .env || cp .env.example .env
```

Используйте уже созданную PostgreSQL-базу и подключайтесь под ролью
с правами на изменение таблиц в нужной схеме.

## Миграция

Если база уже на ревизии `0003`, команда `upgrade head` выполнит только
`0004`. На пустой базе команда применит все четыре миграции. В `0004`
для существующих заявок `owner_id` равен `NULL`, остальные поля сохраняются.

Перед обновлением существующей базы проверьте текущую ревизию
командой `alembic current` и сохраните резервную копию. Если таблица
`tickets` есть, а Alembic ещё не ведёт версии этой базы, сначала точно
сверьте схему с миграциями в `alembic/versions`. Для совпадающей схемы
ЛР №5 используйте `alembic stamp 0001`. Для совпадающей схемы ЛР №6,
где уже есть `updated_at` и `category`, используйте `alembic stamp 0003`.
Затем выполните обновление.

PowerShell:

```powershell
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic check
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Bash:

```bash
.venv/bin/python -m alembic current
.venv/bin/python -m alembic upgrade head
.venv/bin/python -m alembic current
.venv/bin/python -m alembic check
.venv/bin/python -m uvicorn app.main:app --reload
```

Целевая ревизия — `0004 (head)`. Swagger доступен по адресу
[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).

## API

| Метод и путь | Назначение |
|---|---|
| `POST /users` | Создать пользователя с `email` и `display_name` |
| `POST /tickets` | Создать заявку. Можно задать `owner_id` |
| `GET /tickets`, `GET /tickets/count` | Список и общее количество заявок |
| `GET /tickets/{id}` | Получить заявку |
| `PATCH /tickets/{id}` | Частично обновить заявку, назначить владельца или изменить статус |
| `DELETE /tickets/{id}` | Удалить заявку вместе с её комментариями |
| `POST /tickets/{id}/comments` | Добавить комментарий с `author_id` и `text` |
| `GET /tickets/{id}/comments` | Список комментариев по ID в порядке добавления |

`owner_id` можно оставить пустым или сбросить через `{"owner_id":null}`.
В ответы по заявкам добавлены `id` и `owner_id`, поэтому ID для ручной
проверки сразу доступен после создания. Прежние поля и маршруты
сохранены. Автор комментария передаётся явно для учебного сценария без
авторизации. Входной текст комментария очищается от пробелов по краям,
после чего должен содержать от 1 до 1000 символов.

## Проверка и отчёт

- [CHECK_REQUESTS.md](CHECK_REQUESTS.md) — команды для PowerShell и Bash,
  которые создают тестового пользователя, заявку и комментарий.
- [REPORT_ANSWERS.md](REPORT_ANSWERS.md) — отчёт, ответы на контрольные
  вопросы и скриншоты выполненных запросов.

Для автотестов установите `requirements-dev.txt`. Чтобы включить
интеграционные тесты, задайте `TEST_DATABASE_URL` для отдельной PostgreSQL
базы с правом `CREATE SCHEMA`. Тесты создают и удаляют свою временную схему.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
$env:TEST_DATABASE_URL = 'postgresql://test_user:YOUR_PASSWORD@localhost:5432/helpdesk_test_db'
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
Remove-Item Env:TEST_DATABASE_URL
```
