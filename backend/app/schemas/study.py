from pydantic import BaseModel, Field, model_validator


class StudyRequest(BaseModel):
    documentId: int


class Question(BaseModel):
    question: str
    options: list[str] = Field(min_length=4, max_length=4)
    answer: int = Field(ge=0, le=3)
    explanation: str

    @model_validator(mode="after")
    def distinct(self):
        if len(set(self.options)) != 4:
            raise ValueError("options must be different")
        return self


class QuizOutput(BaseModel):
    """What the model must return."""
    questions: list[Question] = Field(min_length=1, max_length=10)


class Card(BaseModel):
    front: str
    back: str


class CardsOutput(BaseModel):
    cards: list[Card] = Field(min_length=1, max_length=20)


class Review(BaseModel):
    known: bool
