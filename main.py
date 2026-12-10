import locale

from controllers.ticket_controller import app

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=locale, port=8000)
