# Helpdesk API · лабораторная №6

API обработки заявок технической поддержки. Python 3.11+, FastAPI, Pydantic,
Uvicorn, PostgreSQL, Psycopg 3, SQLAlchemy 2 и Alembic.

Исходный репозиторий — [UserOwl-dotNew/helpdesk-api](https://github.com/UserOwl-dotNew/helpdesk-api), коммит `d7d299e`.

## Установка в Windows PowerShell

Распакуйте архив в корень проекта с заменой совпадающих файлов. Откройте в
этом каталоге PowerShell и остановите ранее запущенный API перед миграцией.

```powershell
if (-not (Test-Path .venv)) { python -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

В `.env` задайте строку подключения к своей PostgreSQL. Если она уже задана,
используйте её. Переменная окружения `DATABASE_URL` имеет приоритет.

```dotenv
DATABASE_URL=postgresql://helpdesk_user:YOUR_PASSWORD@localhost:5432/helpdesk_db
```

База должна быть создана заранее. Для миграций подключитесь под владельцем
таблицы с правами на создание таблиц в используемой схеме.

## Миграция

Убедитесь, что в pgAdmin и в `DATABASE_URL` выбраны одна база и одна схема
(обычно `public`). Перед изменением существующей базы сделайте резервную копию.

```sql
SELECT current_database(), current_schema(),
       to_regclass('tickets') AS tickets,
       to_regclass('alembic_version') AS alembic_version;
```

- **База из лабораторной №5.** Если есть `tickets` с шестью исходными полями
  и Alembic ещё не подключён, сначала сверяйте её схему с
  `alembic/versions/0001_create_tickets.py`. В pgAdmin запросы для сверки
  приведены в [CHECK_REQUESTS.md](CHECK_REQUESTS.md). Затем отметьте
  существующую схему начальной ревизией:

  ```powershell
  .\.venv\Scripts\python.exe -m alembic stamp 0001
  ```

- **Пустая база.** Сразу переходите к `upgrade head`. Ревизия `0001`
  создаст таблицу.
- **Alembic уже подключён.** Проверьте `python -m alembic current` в
  окружении проекта. Если ревизия входит в цепочку `0001 → 0002 → 0003`,
  используйте `upgrade head` с текущей ревизии. Если ревизия другая или
  схема расходится с описанной, сначала выясните причину расхождения.

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic check
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Ожидаемая ревизия — `0003 (head)`. Swagger UI доступен по адресу
[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).
Для предварительной проверки SQL на базе из ЛР №5 выполните
`python -m alembic upgrade 0001:head --sql` в окружении проекта.

## Маршруты

| Метод | Путь | Результат |
|---|---|---|
| GET | `/` | Название приложения |
| GET | `/health` | Доступность API |
| GET | `/health/db` | Доступность PostgreSQL |
| GET | `/info` | Информация о приложении |
| GET | `/time` | Локальное и UTC-время сервера |
| GET | `/system/version` | Версия приложения |
| POST | `/tickets` | Создание заявки |
| GET | `/tickets` | Список заявок по ID |
| GET | `/tickets/count` | Количество заявок |
| GET | `/tickets/{ticket_id}` | Заявка по ID |
| PATCH | `/tickets/{ticket_id}` | Частичное обновление |
| DELETE | `/tickets/{ticket_id}` | Удаление и возврат удалённой заявки |

В ответе по заявке четыре исходных поля — `title`, `description`, `status`,
`priority`. ID для ручной проверки возьмите из PostgreSQL. Поля
`updated_at` и `category` проверяются SQL-запросом.

- [CHECK_REQUESTS.md](CHECK_REQUESTS.md) — проверка схемы и HTTP-запросы.
- [REPORT_ANSWERS.md](REPORT_ANSWERS.md) — отчёт и контрольные вопросы.

## Тесты

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Для интеграционных тестов задайте `TEST_DATABASE_URL` для отдельной тестовой
базы. Её пользователь должен иметь право CREATE SCHEMA. Тесты создают и
удаляют свою временную схему.

```powershell
$env:TEST_DATABASE_URL = "postgresql://test_user:YOUR_PASSWORD@localhost:5432/helpdesk_test_db"
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
Remove-Item Env:TEST_DATABASE_URL
```
