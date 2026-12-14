# Helpdesk API

Учебное серверное приложение для обработки заявок технической поддержки.

## Используемые технологии

- Python 3.11+
- FastAPI, Pydantic, Uvicorn
- python-dotenv

## Запуск (Windows PowerShell)

Из корневого каталога проекта:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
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
Данные хранятся в оперативной памяти и сбрасываются после перезапуска.

## Тесты

```powershell
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
```
