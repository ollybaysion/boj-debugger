from __future__ import annotations

import json
import os
from typing import Optional

from app.config import settings
from app.models.schemas import ProblemData


def _cache_path(problem_id: int) -> str:
    return os.path.join(settings.cache_dir, f"{problem_id}.json")


def get_cached(problem_id: int) -> Optional[ProblemData]:
    path = _cache_path(problem_id)
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        return ProblemData(**json.load(f))


def save_cache(problem: ProblemData) -> None:
    os.makedirs(settings.cache_dir, exist_ok=True)
    path = _cache_path(problem.problem_id)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(problem.model_dump(), f, ensure_ascii=False, indent=2)
