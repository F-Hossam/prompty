from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Request(BaseModel):
    pass

class ClassificationResponse(BaseModel):
    pass

@app.post("/classify")
async def classify():
    pass