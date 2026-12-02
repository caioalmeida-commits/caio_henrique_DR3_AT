from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.routes import router
from app.core.errors import AppError

app = FastAPI(
    title="Análise de partidas de futebol",
    description="Sumarização, perfil de jogadores e narração com dados do StatsBomb e Gemini.",
    version="1.0.0",
)
app.include_router(router)


@app.exception_handler(AppError)
def handle_app_error(request: Request, error: AppError):
    return JSONResponse(status_code=error.status_code, content={"detail": error.message})
