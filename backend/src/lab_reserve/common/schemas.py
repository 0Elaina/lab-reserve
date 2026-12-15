from pydantic import BaseModel


class CreatedIdResponse(BaseModel):
    id: str


class BatchAffectedResponse(BaseModel):
    affected_count: int
