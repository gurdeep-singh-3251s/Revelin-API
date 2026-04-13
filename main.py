from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import get_pool, close_pool
from routers import places, research, outreach, dashboard, automation


@asynccontextmanager
async def lifespan(app: FastAPI):
    await get_pool()       # warm up DB pool on startup
    yield
    await close_pool()     # clean shutdown


app = FastAPI(
    title="Revelin AI — Backend",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8080", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(places.router,     prefix="/api")
app.include_router(research.router,   prefix="/api")
app.include_router(outreach.router,   prefix="/api")
app.include_router(dashboard.router,  prefix="/api")
app.include_router(automation.router, prefix="/api")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "revelin-ai-backend"}
