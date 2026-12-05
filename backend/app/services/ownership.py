from fastapi import HTTPException
from sqlalchemy import select


def owned_or_404(db, model, record_id: int, owner_id: int):
    record = db.scalar(select(model).where(model.id == record_id, model.owner_id == owner_id))
    if record is None:
        raise HTTPException(404, f"{model.__name__} not found")
    return record
