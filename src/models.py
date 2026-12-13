"""Validated contracts (Pydantic) and the LangGraph state definition."""
import operator
from typing import Annotated, Literal, Optional, TypedDict

from pydantic import BaseModel, ConfigDict, Field, field_validator

Category = Literal["Network", "Hardware", "Software", "Other"]
Intent = Literal["knowledge", "lookup", "create", "clarify"]


class IntentDecision(BaseModel):
    """What the LLM (or rules) is allowed to decide: intent + category. Nothing else."""
    model_config = ConfigDict(extra="forbid")
    intent: Intent
    category: Optional[Category] = None

    @field_validator("intent", mode="before")
    @classmethod
    def _intent(cls, v):
        return str(v).strip().lower()

    @field_validator("category", mode="before")
    @classmethod
    def _cat(cls, v):
        if v is None or str(v).strip().lower() in {"", "null", "none"}:
            return None
        return str(v).strip().capitalize()


class Ticket(BaseModel):
    ticket_id: str
    employee_id: str
    category: str
    summary: str
    status: str
    created_at: str
    updated_at: str


class KnowledgeHit(BaseModel):
    article_id: str
    title: str
    topic: str
    content: str
    steps: list[str]
    score: int


class KnowledgeArticle(BaseModel):
    """Validate files at the tool boundary before scoring any articles."""
    article_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    topic: str = Field(min_length=1)
    content: str = Field(min_length=1)
    keywords: list[str] = Field(min_length=1)
    steps: list[str] = Field(min_length=1)


class CreateTicketRequest(BaseModel):
    employee_id: str
    category: Category
    summary: str

    @field_validator("employee_id")
    @classmethod
    def _emp(cls, v):
        import re
        v = v.strip().upper()
        if not re.fullmatch(r"EMP\d{4}", v):
            raise ValueError("Employee ID must look like EMP1024")
        return v

    @field_validator("summary")
    @classmethod
    def _sum(cls, v):
        v = " ".join(v.split())
        if not 8 <= len(v) <= 500:
            raise ValueError("Issue description must be 8-500 characters")
        return v


class SupportState(TypedDict, total=False):
    messages: Annotated[list, operator.add]   # conversation memory (append-only)
    user_input: str
    intent: str
    intent_source: str            # which engine chose the intent (LLM vs rules)
    employee_id: Optional[str]
    ticket_id: Optional[str]
    issue_description: Optional[str]
    category: Optional[str]
    pending_action: Optional[str]
    awaiting_confirmation: bool
    editing_ticket: bool
    review_id: Optional[str]
    tool_result: Optional[dict]
    last_ticket_id: Optional[str]
    error: Optional[str]
    response: str
    sources: list
    trace: list
