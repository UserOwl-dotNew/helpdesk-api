# Helpdesk API

Серверное приложение для обработки заявок технической поддержки.

## Используемые технологии

- Python 3.11+
- FastAPI
- Uvicorn

## Запуск приложения

1. Создать виртуальное окружение: `python -m venv .venv`
2. Активировать окружение: `.\.venv\Scripts\Activate.ps1`
3. Установить зависимости: `pip install -r requirements.txt`
4. Запустить сервер: `uvicorn main:app --reload`

P.s если PowerShell запрещает запуск скриптов: `Set-executionPolicy -Scope Process -ExecutionPolicy Bypass`

## Маршруты

| Метод | Маршрут | Описание |
|---|---|---|
| GET | / | Название приложения |
| GET | /health | Проверка работоспособности |
| GET | /info | Информация о приложении |
| GET | /time | Текущее время сервера |

## Документация

Swagger UI: http://127.0.0.1:8000/docs