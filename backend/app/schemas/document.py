from pydantic import BaseModel


class DocumentOut(BaseModel):
    id: int
    name: str
    status: str
    error: str | None
    page_count: int
