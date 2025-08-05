from sqlalchemy.orm import Session
from . import models

def get_shows(db: Session, filters: dict):
    query = db.query(models.Show)
    for key, value in filters.items():
        if hasattr(models.Show, key) and value:
            query = query.filter(getattr(models.Show, key).ilike(f"%{value}%"))
    return query.all()
