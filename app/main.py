from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field, field_validator
import asyncio

import logging

from app.core.config import settings
from app.core.logging import setup_logging

setup_logging(settings.log_level)
logger = logging.getLogger(__name__)

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    debug=settings.debug,
)

class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default = "", max_length=2000)

    @field_validator('title')
    @classmethod
    def validate_title(cls, title):
        if title.startswith(' '):
            raise ValueError('Title must not start with a space')
        return title

class Task(BaseModel):
    id: int
    title: str
    description: str
    done: bool = None

class TaskUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    done: bool | None = None

tasks: dict[int, Task] = {}
next_id: int =1

@app.get("/health")
async def health():
    logger.debug("health check details: status=ok")
    logger.info("health check called")
    return {"status": "ok"}

@app.post('/tasks', response_model=Task)
async def create_task(payload: TaskCreate):
    global next_id
    if len(tasks)>=100:
        raise HTTPException(status_code=409, detail= "Task out of range - delete and try again")
    task = Task(id = next_id, title = payload.title, description = payload.description, done = False)
    tasks[task.id] = task
    next_id +=1
    return task

@app.get('/tasks', response_model=list[Task])
async def list_task(done_only : bool = False):
    if done_only==True:
        return [task for task in tasks.values() if task.done]
    return list[Task](tasks.values())

@app.get('/tasks/{task_id}', response_model=Task)
async def get_task(task_id: int) -> Task:
    task = tasks.get(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail = "task not found")
    return task

@app.patch('/tasks/{task_id}', response_model=Task)
async def update_task(task_id: int, payload: TaskUpdate) -> Task:
    task = tasks.get(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="task not found")
    updated = task.model_copy(update = {k: v for k, v in payload.model_dump().items() if v is not None})
    tasks[task_id] = updated
    return updated

@app.delete('/tasks/{task_id}', status_code = status.HTTP_204_NO_CONTENT)
async def delete(task_id:int):
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail = "task not found")
    del tasks[task_id]
    return None

@app.get('/slow')
async def slow_endpoint():
    await asyncio.sleep(15)
    return {'message': 'done'}