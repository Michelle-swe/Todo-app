
from datetime import datetime
from pydantic import BaseModel


class UserBase(BaseModel):
    email: str
    password: str

class UserCreate(UserBase):
    first_name: str | None = None
    last_name: str | None = None
    


class User(UserBase):
    id: int
    first_name: str | None = None
    last_name: str | None = None

    class Config:
        orm_mode = True
class loginSchema(BaseModel):
    email:str
    password:str        

class TaskBase(BaseModel):
    title: str
    description: str | None = None
    date: str | None = None
    time: str | None = None

class TaskCreate(TaskBase):
    pass

class TaskUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    date: str | None = None
    time: str | None = None
    completed: bool | None = None

class Task(TaskBase):
    id: int
    owner_id: int
    completed: bool

    class Config:
        orm_mode = True
