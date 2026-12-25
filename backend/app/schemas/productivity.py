from pydantic import BaseModel, Field


class NoteIn(BaseModel):
    content: str = Field(max_length=100_000)


class NoteOut(NoteIn):
    id: int


class TodoIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    done: bool = False


class TodoOut(TodoIn):
    id: int


class SessionIn(BaseModel):
    minutes: int = Field(ge=1, le=180)
