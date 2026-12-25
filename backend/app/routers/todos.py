from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import current_user, own
from ..models import Todo, User
from ..schemas.productivity import TodoIn, TodoOut

router = APIRouter(prefix="/todos", tags=["todos"])


@router.get("", response_model=list[TodoOut])
def list_todos(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return db.scalars(select(Todo).where(Todo.user_id == user.id).order_by(Todo.id)).all()


@router.post("", response_model=TodoOut, status_code=201)
def create(body: TodoIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    todo = Todo(user_id=user.id, **body.model_dump())
    db.add(todo)
    db.commit()
    return todo


@router.put("/{todo_id}", response_model=TodoOut)
def update(todo_id: int, body: TodoIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    todo = own(db, Todo, todo_id, user)
    todo.title, todo.done = body.title, body.done
    db.commit()
    return todo


@router.delete("/{todo_id}", status_code=204)
def remove(todo_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.delete(own(db, Todo, todo_id, user))
    db.commit()
