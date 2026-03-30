"""Application entry point."""

import uvicorn

from app import create_app

# Module-level so Gunicorn/uvicorn can import the app object directly (e.g. gunicorn run:app).
app = create_app()

if __name__ == "__main__":
    # Settings are already stored on app.state by create_app(); no second parse needed.
    settings = app.state.settings
    uvicorn.run(
        "run:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
    )
