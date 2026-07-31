from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routers import callbacks, drafting, images, jobs, me


def create_app() -> FastAPI:
    app = FastAPI()

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173","https://app.srv1776638.hstgr.cloud"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(me.router)
    app.include_router(jobs.router)
    app.include_router(drafting.router)
    app.include_router(images.router)
    app.include_router(callbacks.router)
    return app


app = create_app()
