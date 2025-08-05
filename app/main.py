from fastapi import FastAPI, Depends, HTTPException, status, Request
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from fastapi.middleware.cors import CORSMiddleware
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from datetime import timedelta
import pandas as pd

from . import models, schemas, crud, database, auth

# Создай FastAPI приложение в самом начале
app = FastAPI()

# Настройки CORS
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

# Монтируем статику и шаблоны
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")

models.Base.metadata.create_all(bind=database.engine)

def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/search", response_class=HTMLResponse)
def search_movies(request: Request, title: str = "", genre: str = "", rating: str = "", db: Session = Depends(get_db)):
    query = db.query(models.Show)

    if title:
        query = query.filter(models.Show.title.ilike(f"%{title}%"))
    if genre:
        query = query.filter(models.Show.listed_in.ilike(f"%{genre}%"))
    if rating:
        query = query.filter(models.Show.rating == rating)

    results = query.all()
    return templates.TemplateResponse("index.html", {"request": request, "results": results})

@app.post("/token")
def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = auth.authenticate_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect username or password")
    access_token = auth.create_access_token(data={"sub": user})
    return {"access_token": access_token, "token_type": "bearer"}

@app.get("/movies", response_model=list[schemas.ShowSchema])
def search_movies(
    type: str = None,
    title: str = None,
    director: str = None,
    listed_in: str = None,
    rating: str = None,
    release_year: int = None,
    db: Session = Depends(get_db),
    user: str = Depends(auth.get_current_user)
):
    filters = {"type": type, "title": title, "director": director, "listed_in": listed_in, "rating": rating, "release_year": release_year}
    return crud.get_shows(db, filters)

@app.post("/load")
def load_data(db: Session = Depends(get_db)):
    import pandas as pd

    # Читаем CSV
    df = pd.read_csv("/app/data/shows.csv")

    # Приводим дату
    df["date_added"] = pd.to_datetime(df["date_added"], errors="coerce")

    # Приводим show_id в строку (если это важно для схемы)
    df["show_id"] = df["show_id"].astype(str)

    # Универсальная функция очистки записи
    def clean_record(row):
        cleaned = {}
        for k, v in row.items():
            if pd.isna(v) or v == "NaN" or v == "NaT" or v == "":
                cleaned[k] = None
            else:
                cleaned[k] = v
        return cleaned

    # Преобразуем записи
    records = [clean_record(r) for r in df.to_dict(orient="records")]

    # Загружаем в базу
    for item in records:
        try:
            show = models.Show(**item)
            db.merge(show)
        except Exception as e:
            print(f"Error with item: {item['show_id']} — {e}")

    db.commit()
    return {"status": "loaded", "records_loaded": len(records)}


