# from typing import Union

# from fastapi import FastAPI

# app = FastAPI()


# @app.get("/")
# def read_root():
#     return {"Hello": "World"}


# @app.get("/items/{item_id}")
# def read_item(item_id: int, q: Union[str, None] = None):
#     return {"item_id": item_id, "q": q}
from fastapi import FastAPI
from app.api.v1.routes.user import router as user_router

app = FastAPI(title="FastAPI Demo App")

@app.get("/")
def read_root():
    return {"Hello": "Welcome to fast Api"}

# Include routes
app.include_router(user_router, prefix="/api/v1")
