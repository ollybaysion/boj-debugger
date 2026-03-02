from fastapi import APIRouter, HTTPException

from app.models.schemas import ProblemData
from app.services.scraper import fetch_problem

router = APIRouter()


@router.get("/api/problem/{problem_id}", response_model=ProblemData)
async def get_problem(problem_id: int):
    try:
        return await fetch_problem(problem_id)
    except Exception as e:
        raise HTTPException(status_code=502, detail=str(e))
