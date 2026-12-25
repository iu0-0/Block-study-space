from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import current_user, ready_document
from ..models import Quiz, User
from ..schemas.study import Question, QuizOutput, StudyRequest
from ..services.generation import generate

router = APIRouter(prefix="/quizzes", tags=["quizzes"])


@router.post("", response_model=list[Question])
def create(body: StudyRequest, user: User = Depends(current_user), db: Session = Depends(get_db)):
    doc = ready_document(db, body.documentId, user)
    result = generate(db, user.id, doc, "quiz.txt", QuizOutput)
    db.add(Quiz(user_id=user.id, document_id=doc.id, questions=[q.model_dump() for q in result.questions]))
    db.commit()
    return result.questions
