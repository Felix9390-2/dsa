"""
Homework / Classwork routes — teacher posts CW/HW for their assigned class.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import date

from database import get_db
from models import Teacher, Homework
from auth import get_current_teacher

router = APIRouter(prefix="/api/homework", tags=["homework"])


class HomeworkCreate(BaseModel):
    title: str
    description: Optional[str] = ""
    hw_type: str  # 'classwork' or 'homework'
    subject: Optional[str] = None
    due_date: Optional[date] = None


class HomeworkOut(BaseModel):
    id: int
    title: str
    description: str
    hw_type: str
    subject: str | None
    due_date: str | None
    target_class: int
    target_section: str
    teacher_name: str
    created_at: str

    class Config:
        from_attributes = True


@router.get("/")
def list_homework(
    teacher: Teacher = Depends(get_current_teacher),
    db: Session = Depends(get_db),
):
    if not teacher.assigned_class or not teacher.assigned_section:
        raise HTTPException(status_code=403, detail="Not assigned to any class")

    items = db.query(Homework).filter(
        Homework.target_class == teacher.assigned_class,
        Homework.target_section == teacher.assigned_section,
    ).order_by(Homework.created_at.desc()).all()

    return [{
        "id": h.id, "title": h.title, "description": h.description or "",
        "hw_type": h.hw_type, "subject": h.subject,
        "due_date": str(h.due_date) if h.due_date else None,
        "target_class": h.target_class, "target_section": h.target_section,
        "teacher_name": h.teacher.full_name if h.teacher else "—",
        "created_at": h.created_at.strftime("%b %d, %Y") if h.created_at else "—",
    } for h in items]


@router.post("/", status_code=201)
def create_homework(
    payload: HomeworkCreate,
    teacher: Teacher = Depends(get_current_teacher),
    db: Session = Depends(get_db),
):
    if not teacher.assigned_class or not teacher.assigned_section:
        raise HTTPException(status_code=403, detail="Not assigned to any class")
    if not payload.title or not payload.title.strip():
        raise HTTPException(status_code=400, detail="Title is required")
    if payload.hw_type not in ("classwork", "homework"):
        raise HTTPException(status_code=400, detail="Type must be 'classwork' or 'homework'")

    hw = Homework(
        title=payload.title.strip(),
        description=payload.description or "",
        hw_type=payload.hw_type,
        subject=payload.subject,
        due_date=payload.due_date,
        target_class=teacher.assigned_class,
        target_section=teacher.assigned_section,
        teacher_id=teacher.id,
    )
    db.add(hw)
    db.commit()
    db.refresh(hw)
    return {
        "id": hw.id, "title": hw.title, "message": "Created successfully",
    }


@router.delete("/{hw_id}", status_code=204)
def delete_homework(
    hw_id: int,
    teacher: Teacher = Depends(get_current_teacher),
    db: Session = Depends(get_db),
):
    hw = db.query(Homework).filter(Homework.id == hw_id).first()
    if not hw:
        raise HTTPException(status_code=404, detail="Not found")
    if hw.target_class != teacher.assigned_class or hw.target_section != teacher.assigned_section:
        raise HTTPException(status_code=403, detail="Not authorized")
    db.delete(hw)
    db.commit()
