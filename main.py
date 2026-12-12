import sqlite3
from contextlib import asynccontextmanager
from typing import AsyncIterator

from routers.product_router import router as product_router
from routers.customer_router import router as customer_router
from routers.inventory_router import router as inventory_router
from routers.order_router import router as order_router
from routers.report_router import router as report_router
from routers.data_router import router as data_router

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from database.database_setup import create_tables
from utils.exceptions import AppError
from utils.logger import get_logger

logger = get_logger("app")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    create_tables()
    logger.info("Server started - database tables are ready")
    yield
    logger.info("Server stopped")


app = FastAPI(
    title="Electric Store - Inventory & Order Management",
    description="מערכת לניהול מלאי והזמנות לחנות מוצרי חשמל",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(product_router)
app.include_router(customer_router)
app.include_router(inventory_router)
app.include_router(order_router)
app.include_router(report_router)
app.include_router(data_router)

# ---------- Exception Handlers ----------

@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    """כל החריגות שלנו (404, 409, 400) - מחזירים את הקוד וההודעה שהחריגה מגדירה."""
    logger.warning(f"{request.method} {request.url.path} -> {exc.status_code}: {exc.message}")
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


@app.exception_handler(sqlite3.IntegrityError)
async def integrity_error_handler(request: Request, exc: sqlite3.IntegrityError) -> JSONResponse:
    """הפרה של כלל במסד הנתונים (UNIQUE, FOREIGN KEY, CHECK) - 409 Conflict."""
    logger.warning(f"{request.method} {request.url.path} -> DB integrity error: {exc}")
    return JSONResponse(
        status_code=409,
        content={"detail": "The operation conflicts with existing data"},
    )


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, exc: Exception) -> JSONResponse:
    """כל שגיאה לא צפויה - נרשמת ללוג עם כל הפרטים, והמשתמש מקבל 500 בלי לקרוס."""
    logger.error(f"Unexpected error on {request.method} {request.url.path}", exc_info=exc)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.get("/")
def root() -> dict[str, str]:
    return {"message": "Electric Store API is running"}