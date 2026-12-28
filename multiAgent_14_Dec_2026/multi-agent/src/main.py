from fastapi import FastAPI
from pydantic import BaseModel
from src.trace_config import configure_tracing
from src.graph import classification_graph

configure_tracing()


app = FastAPI()


class ClassificationRequest(BaseModel):
    message: str


class ClassificationResponse(BaseModel):
    classification: str | None


@app.get("/")
def read_root():
    return {"Hello": "World"}


@app.post("/classify", response_model=ClassificationResponse)
def classify(request: ClassificationRequest) -> ClassificationResponse:
    result = classification_graph.invoke({"message": request.message})
    return ClassificationResponse(classification=result["classification"])
