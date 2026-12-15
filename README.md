# Helpdesk API

Учебное серверное приложение для обработки заявок технической поддержки.

## Используемые технологии

- Python 3.11+
- FastAPI, Pydantic, Uvicorn
- python-dotenv
- PostgreSQL, Psycopg 3

## Запуск (Windows PowerShell)

Из корневого каталога проекта:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
# Заполните DATABASE_URL в .env перед запуском.
python -m uvicorn app.main:app --reload
```

Если `.env` уже существует, не перезаписывайте его. Переменные окружения имеют приоритет над `.env`.
Если PowerShell запрещает запуск скриптов, используйте `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`.

Swagger UI: http://127.0.0.1:8000/docs

## Маршруты

| Метод | Маршрут | Описание |
|---|---|---|
| GET | / | Название приложения |
| GET | /health | Проверка работоспособности |
| GET | /health/db | Проверка доступности PostgreSQL |
| GET | /info | Информация о приложении |
| GET | /time | Локальное и UTC-время сервера |
| GET | /system/version | Версия приложения |
| POST | /tickets | Создание заявки |
| GET | /tickets | Получение всех заявок |
| GET | /tickets/count | Количество заявок |
| GET | /tickets/{ticket_id} | Получение заявки по ID |
| PATCH | /tickets/{ticket_id} | Частичное обновление заявки |
| DELETE | /tickets/{ticket_id} | Удаление заявки |

PATCH принимает только изменяемые поля, например `{"status":"RESOLVED"}`.
Передача явного `null` для полей заявки не допускается. Несуществующая заявка возвращает 404.
Данные хранятся в PostgreSQL и сохраняются после перезапуска API.

## PostgreSQL

Для запуска нужна существующая база `helpdesk_db` с таблицей `public.tickets` и правами SELECT, INSERT, UPDATE, DELETE для пользователя приложения. Столбцы: `id` (BIGINT IDENTITY), `title`, `description`, `status`, `priority`, `created_at` (TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP). Для новой базы используйте SQL из лабораторной №5.

Укажите в `.env` свою строку подключения, например:

```dotenv
DATABASE_URL=postgresql://helpdesk_user:YOUR_PASSWORD@localhost:5432/helpdesk_db
```

Не публикуйте `.env`. При недоступности БД маршруты, использующие PostgreSQL, возвращают 503 без раскрытия строки подключения. `/health` остаётся доступным.

## Тесты

```powershell
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
```

По умолчанию запускаются регрессионные тесты с mock-объектами; реальные интеграционные тесты пропускаются. Для них используйте отдельную тестовую базу и роль с правом CREATE SCHEMA. Например, после создания `helpdesk_test_db` укажите в PowerShell:

```powershell
$env:TEST_DATABASE_URL = "postgresql://test_user:YOUR_PASSWORD@localhost:5432/helpdesk_test_db"
python -m unittest discover -s tests -v
Remove-Item Env:TEST_DATABASE_URL
```

Тесты создают отдельную случайно именованную схему, очищают только её таблицу между сценариями и удаляют эту схему при завершении. Не указывайте рабочую базу.
