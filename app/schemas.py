from pydantic import BaseModel
from typing import Optional

class ShowSchema(BaseModel):
    show_id: str
    type: str
    title: str
    director: Optional[str] = None
    cast: Optional[str] = None
    country: Optional[str] = None
    date_added: Optional[str] = None
    release_year: int
    rating: Optional[str] = None
    duration: Optional[str] = None
    listed_in: str
    description: Optional[str] = None

    class Config:
        orm_mode = True
