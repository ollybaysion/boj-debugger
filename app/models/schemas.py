from __future__ import annotations

from typing import List

from pydantic import BaseModel, Field


class SampleIO(BaseModel):
    input: str
    output: str


class ProblemData(BaseModel):
    problem_id: int
    title: str
    description: str
    input_description: str = ""
    output_description: str = ""
    samples: List[SampleIO] = []
    time_limit: str = ""
    memory_limit: str = ""
    tier: str = ""
    tags: List[str] = []


class DebugRequest(BaseModel):
    problem_id: int
    code: str = Field(..., max_length=50000)
    language: str = "cpp"
    model: str = "sonnet"


class DebugChunk(BaseModel):
    text: str = ""
    done: bool = False
