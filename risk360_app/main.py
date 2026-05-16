from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from risk360_app.config import WEB_DIR, settings
from risk360_app.routers.api import router as api_router


app = FastAPI(
    title="Risk360 API",
    description="Risk360 exposure management API for ProDash.",
    version="0.2.0",
)

app.include_router(api_router)
app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
