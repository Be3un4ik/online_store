from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from app.core.config import settings


app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.APP_DEBUG
)


@app.get("/", response_class=HTMLResponse)
def index():
    return """
    <html>
        <head>
            <title>Online Store</title>
        </head>
        <body>
            <h1>Online Store</h1>
            <p>Application is running!</p>
        </body>
    </html>
    """
