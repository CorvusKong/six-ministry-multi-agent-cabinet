from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class TaskRequest(BaseModel):
    source: str = Field(..., description="telegram, discord, or internal")
    actor: str = Field(..., description="caller identity")
    target: str = Field(..., description="department key")
    action: str = Field(..., description="requested action")
    params: Dict[str, Any] = Field(default_factory=dict)


class TaskResponse(BaseModel):
    status: str
    target: str
    routed_to: Optional[str] = None
    action: str
    result: Dict[str, Any] = Field(default_factory=dict)
    reason: Optional[str] = None
