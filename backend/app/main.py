from fastapi import FastAPI

from app.api.routes import router

app = FastAPI(
    title="EasyGoing Flight Monitor",
    version="0.1.0",
    description="Monitoramento determinístico de passagens em dinheiro e milhas.",
)
app.include_router(router)
