from fastapi import FastAPI, BackgroundTasks, HTTPException
import logging
from pydantic import BaseModel
from typing import Dict, Any
from src.marking.marking_orchestration import execute_marking_workflow

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI()

class GradeRequest(BaseModel):
    grade: str
    subject: str
    question: str
    total_score: int
    grading_guidelines: str
    template_answer: str
    student_answer: str

@app.post("/grade")
def grade(data: GradeRequest):
    logger.info(f"Grading analysis for test with req: {data}")

    try:
        req: Dict[str, Any] = data.model_dump()
        result = execute_marking_workflow(req)
        return {
            "status": "OK",
            "result": result
        }

    except Exception as e:
        return {
            "status": "ERROR",
            "error": f'Internal server error: {str(e)}'
        }

@app.get("/health")
def health_check():
    logger.info("Health check called")

    return {
        "status": "OK",
        "message": "Server is alive!",
    }