from fastapi import FastAPI
from app.admin import setup_admin

app = FastAPI(title="Project")

setup_admin(app)

@app.get("/")
def read_root():
    return {"message": "Hello World"}