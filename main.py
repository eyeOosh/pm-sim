from fastapi import FastAPI, Request, Depends, Form, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from database import SessionLocal, engine, Base
import models

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Project Manager Simulator")

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Dependency to check if a user is logged in via cookie
def get_current_user(request: Request, db: Session = Depends(get_db)):
    username = request.cookies.get("session_user")
    if not username:
        return None
    return db.query(models.User).filter(models.User.username == username).first()

# --- ROUTES ---

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request, db: Session = Depends(get_db), user: models.User = Depends(get_current_user)):
    # Redirect to login if they don't have a session cookie
    if not user:
        return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)

    projects = db.query(models.Project).all()
    tasks = db.query(models.Task).all()
    users = db.query(models.User).all()

    
    return templates.TemplateResponse(
        "index.html", 
        {"request": request, "projects": projects, "tasks": tasks, "user": user, "users": users}
    )

@app.get("/register", response_class=HTMLResponse)
async def register_page(request: Request):
    return templates.TemplateResponse("register.html", {"request": request})

@app.post("/register")
async def register_user(username: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    # Check if username exists
    if db.query(models.User).filter(models.User.username == username).first():
        return RedirectResponse(url="/register?error=Username+taken", status_code=status.HTTP_302_FOUND)
    
    # Save the user
    new_user = models.User(username=username, password=password)
    db.add(new_user)
    db.commit()
    
    # Log them in by setting the cookie
    response = RedirectResponse(url="/", status_code=status.HTTP_302_FOUND)
    response.set_cookie(key="session_user", value=username, httponly=True)
    return response

@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.post("/login")
async def login_user(username: str = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
    # Check if username AND password match
    user = db.query(models.User).filter(
        models.User.username == username, 
        models.User.password == password
    ).first()
    
    if not user:
        return RedirectResponse(url="/login?error=Invalid+credentials", status_code=status.HTTP_302_FOUND)
    
    # Set the cookie and go home
    response = RedirectResponse(url="/", status_code=status.HTTP_302_FOUND)
    response.set_cookie(key="session_user", value=username, httponly=True)
    return response

@app.get("/logout")
async def logout():
    # Delete the cookie and go to login
    response = RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)
    response.delete_cookie("session_user")
    return response