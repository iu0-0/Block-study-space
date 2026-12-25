import uuid
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..dependencies import current_user, own
from ..models import Document, Flashcard, Message, Quiz, User
from ..schemas.document import DocumentOut
from ..services import ingestion

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("", response_model=DocumentOut, status_code=202)
def upload(file: UploadFile, tasks: BackgroundTasks, user: User = Depends(current_user), db: Session = Depends(get_db)):
    limit = settings.max_upload_mb * 1024 * 1024
    data = file.file.read(limit + 1)
    if len(data) > limit:
        raise HTTPException(413, f"PDFs can be at most {settings.max_upload_mb} MB.")
    if not data.startswith(b"%PDF-"):
        raise HTTPException(415, "That file is not a PDF.")
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    path = settings.upload_dir / f"{uuid.uuid4().hex}.pdf"  # never use the user's file name on disk
    path.write_bytes(data)
    doc = Document(user_id=user.id, name=Path(file.filename or "document.pdf").name[:200], path=str(path))
    db.add(doc)
    db.commit()
    tasks.add_task(ingestion.process, doc.id)
    return doc


@router.get("", response_model=list[DocumentOut])
def list_documents(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return db.scalars(select(Document).where(Document.user_id == user.id).order_by(Document.id.desc())).all()


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(document_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return own(db, Document, document_id, user)


@router.delete("/{document_id}", status_code=204)
def delete_document(document_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    doc = own(db, Document, document_id, user)
    for model in (Message, Quiz, Flashcard):
        db.execute(delete(model).where(model.document_id == doc.id))
    Path(doc.path).unlink(missing_ok=True)
    db.delete(doc)
    db.commit()
