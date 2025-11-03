from fastapi import FastAPI
from routers import storage 

app = FastAPI()

# Подключение роутеров
app.include_router(storage.router) 

# это нужно добавить в yml