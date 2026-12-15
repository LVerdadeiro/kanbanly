"""Modelos Pydantic de entrada e saída da API."""
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

Status = Literal["a_fazer", "em_andamento", "concluida"]

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Assignee = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]


class TaskCreate(BaseModel):
    title: Title
    description: Description = ""
    assignee: Assignee
    status: Status = "a_fazer"


class TaskUpdate(BaseModel):
    """Edição completa dos campos de conteúdo (o status é alterado em /move)."""
    title: Title
    description: Description = ""
    assignee: Assignee


class TaskMove(BaseModel):
    status: Status
    position: int = Field(ge=0, description="Índice de destino dentro da coluna")


class Task(BaseModel):
    id: int
    title: str
    description: str
    assignee: str
    status: Status
    position: int
    created_at: str
    updated_at: str


class Stats(BaseModel):
    a_fazer: int = 0
    em_andamento: int = 0
    concluida: int = 0
    total: int = 0
