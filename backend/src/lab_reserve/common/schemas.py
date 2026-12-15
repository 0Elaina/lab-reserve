from pydantic import BaseModel


class CreatedIdResponse(BaseModel):
    id: str


class BatchAffectedResponse(BaseModel):
    affected_count: int


class BatchFailedItem(BaseModel):
    id: str
    code: str
    message: str


class BatchPartialResponse(BaseModel):
    succeeded_count: int
    failed_items: list[BatchFailedItem]
