from fastapi import FastAPI, Request, Depends, HTTPException, status
import hashlib
import binascii
import random
from sqlalchemy.orm import Session
from passlib.context import CryptContext
from dotenv import load_dotenv
from .send_mail import send_otp_email
from . import models
from .database import engine, SessionLocal
from .schema import UserCreate, Task, TaskCreate, TaskUpdate,loginSchema
models.Base.metadata.create_all(bind=engine)
import secrets
load_dotenv()
app = FastAPI(
    title="Todo Application",
    description="A simple Todo application with user authentication and OTP verification.",
    version="1.0.0",
)
def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac('sha256', password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return f"{salt}${binascii.hexlify(dk).decode()}"
def verify_password(raw_passsword:str , stored_password:str) -> bool:
    try:
        salt,hashed = stored_password.split ("$")
        new_hash = hashlib.pbkdf2_hmac('sha256', raw_passsword.encode("utf-8"),salt.encode("utf-8"),100_000)
        return binascii.hexlify(new_hash).decode() == hashed
    except:
        return False
    


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/")
def read_root():
    return {"message": "Welcome to my todo application!"}

@app.post("/Login/")
def login_user(user:loginSchema, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.email == user.email).first()
    if not db_user:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not verify_password(user.password,db_user.password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return {"message": "Login successful" , "user_id": db_user.id}
            
    
@app.post("/Register/", status_code=status.HTTP_201_CREATED)
def create_user(user: UserCreate, db: Session = Depends(get_db)):
    # check duplicate email
    existing = db.query(models.User).filter(models.User.email == user.email).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")

  
    hashed_password = hash_password(user.password)

    db_user = models.User(
        first_name=user.first_name,
        last_name=user.last_name,
        email=user.email,
        password=hashed_password
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)

    # create otp
    code = random.randint(100000, 999999)  # In real application, generate a random OTP and send via email/SMS
    otp = models.Otp(
        user_id=db_user.id,
        otp_code=code  # In real application, generate a random OTP and send via email/SMS  
    )
    db.add(otp)
    db.commit()
    db.refresh(otp)

    send_otp_email(to_email = db_user.email, 
                   otp_code = code, 
                   first_name = db_user.first_name, 
                   last_name = db_user.last_name, 
                   user_id = db_user.id
                   )

       
          
    # return user without password
    return {
        "id": getattr(db_user, "id", None),
        "first_name": db_user.first_name,
        "last_name": db_user.last_name,
        "email": db_user.email
    }

@app.post("/tasks/", response_model=Task, status_code=status.HTTP_201_CREATED)
def create_task(task: TaskCreate, user_id: int, db: Session = Depends(get_db)):
    # Create a new task for a user
    # Verify user exists
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    
    db_task = models.Task(
        title=task.title,
        description=task.description,
        date=task.date,
        time=task.time,
        owner_id=user_id,
        completed=False
    )
    db.add(db_task)
    db.commit()
    db.refresh(db_task)
    return db_task

@app.get("/tasks/", response_model=list[Task])
def get_user_tasks(user_id: int, db: Session = Depends(get_db)):
    # Get all tasks for a user
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    
    tasks = db.query(models.Task).filter(models.Task.owner_id == user_id).all()
    return tasks

@app.get("/tasks/{task_id}", response_model=Task)
def get_task(task_id: int, db: Session = Depends(get_db)):
    # Get a specific task by ID
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task

@app.put("/tasks/{task_id}", response_model=Task)
def update_task(task_id: int, task_update: TaskUpdate, db: Session = Depends(get_db)):
    # Update a task
    db_task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    
    if task_update.title is not None:
        db_task.title = task_update.title
    if task_update.description is not None:
        db_task.description = task_update.description
    if task_update.date is not None:
        db_task.date = task_update.date
    if task_update.time is not None:
        db_task.time = task_update.time
    if task_update.completed is not None:
        db_task.completed = task_update.completed
    
    db.commit()
    db.refresh(db_task)
    return db_task

@app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: int, db: Session = Depends(get_db)):
    """Delete a task."""
    db_task = db.query(models.Task).filter(models.Task.id == task_id).first()
    if not db_task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    
    db.delete(db_task)
    db.commit()
    return None

@app.get("/tasks/completed/", response_model=list[Task])
def get_completed_tasks(user_id: int, db: Session = Depends(get_db)):
    """Get all completed tasks for a user."""
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    
    tasks = db.query(models.Task).filter(
        models.Task.owner_id == user_id,
        models.Task.completed == True
    ).all()
    return tasks

@app.get("/tasks/pending/", response_model=list[Task])
def get_pending_tasks(user_id: int, db: Session = Depends(get_db)):
    # Get all incomplete tasks for a user
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    
    tasks = db.query(models.Task).filter(
        models.Task.owner_id == user_id,
        models.Task.completed == False
    ).all()
    return tasks
