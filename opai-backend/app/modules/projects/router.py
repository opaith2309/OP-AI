"""Project Studio backend: projects are stored per account, prompts are built here, and answers can be generated here."""
import json
import uuid
from datetime import datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ...core import llm, sse
from ...core.auth import current_uid
from ...core.ratelimit import ai_request, github_guard
from ...db import get_db
from ...models import Project
from . import github, spec

router = APIRouter(prefix="/projects", tags=["projects"])
MAX_PROJECTS = 20
MAX_BYTES = 1024 * 1024
Pick = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]


class Layer(BaseModel):
    model_config = ConfigDict(extra="ignore")
    on: bool = True
    picks: list[Pick] = Field(default_factory=list, max_length=12)
    custom: str = Field("", max_length=200)


class Layers(BaseModel):
    model_config = ConfigDict(extra="ignore")
    db: Layer = Layer()
    backend: Layer = Layer()
    rag: Layer = Layer(on=False)
    frontend: Layer = Layer()
    deploy: Layer = Layer()


class ProjectData(BaseModel):
    model_config = ConfigDict(extra="ignore")
    name: str = Field("", max_length=120)
    idea: str = Field("", max_length=4000)
    level: Literal[spec.LEVELS] = "Intermediate"  # type: ignore[valid-type]
    goal: Literal[spec.GOALS] = "Resume project"  # type: ignore[valid-type]
    time: Literal[spec.TIMES] = "2 weeks"  # type: ignore[valid-type]
    tool: Literal["claude", "chatgpt", "gemini", "perplexity"] = "claude"
    repo: str = Field("", max_length=300)
    repo_ctx: str = Field("", max_length=12000)
    extra: str = Field("", max_length=1500)
    layers: Layers = Layers()
    out: dict[str, str] = Field(default_factory=dict)   # contract per step: what feeds later prompts (editable by the user)
    gen: dict[str, str] = Field(default_factory=dict)   # full generated answer per step
    done: dict[str, bool] = Field(default_factory=dict)

    @field_validator("repo")
    @classmethod
    def one_line(cls, v: str) -> str:
        return " ".join(v.split())

    @field_validator("out", "gen")
    @classmethod
    def known_steps(cls, v: dict) -> dict:
        if any(k not in spec.STEP_IDS or len(x) > 40000 for k, x in v.items()):
            raise ValueError("bad step key or answer too long")
        return v

    @field_validator("done")
    @classmethod
    def known_done(cls, v: dict) -> dict:
        if any(k not in spec.STEP_IDS for k in v):
            raise ValueError("bad step key")
        return v


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    data: dict
    updated_at: datetime


class StepIn(BaseModel):
    project: ProjectData
    step: Literal[spec.STEP_IDS]  # type: ignore[valid-type]
    tool: Literal["claude", "chatgpt", "gemini", "perplexity"] | None = None


class ImportIn(BaseModel):
    url: str = Field(min_length=3, max_length=300)


def _pid(pid: str) -> str:
    try:
        return str(uuid.UUID(pid))
    except ValueError:
        raise HTTPException(404, "Not found") from None


def _own(db: Session, uid: str, pid: str) -> Project:
    row = db.scalar(select(Project).where(Project.id == _pid(pid), Project.user_id == uid))
    if not row:
        raise HTTPException(404, "Not found")  # same answer for someone else's project: no existence leak
    return row


def _dump(body: ProjectData) -> tuple[dict, int]:
    data = body.model_dump()
    size = len(json.dumps(data, separators=(",", ":")).encode())
    if size > MAX_BYTES:
        raise HTTPException(413, "This project is too large to save. Delete some generated answers.")
    return data, size


def _check_step(p: dict, step: str) -> None:
    if step not in spec.available_steps(p):
        raise HTTPException(422, "That layer is switched off for this project.")


# ---------- AI + GitHub (declared before /{pid} routes) ----------
@router.post("/prompt", dependencies=[Depends(current_uid)])
def prompt(body: StepIn):
    """The copy-and-paste prompt for one step, with earlier contracts and repo context already inside."""
    p = body.project.model_dump()
    _check_step(p, body.step)
    return {"prompt": spec.build_prompt(body.step, p, body.tool or p["tool"])}


@router.post("/generate/stream")
def generate(body: StepIn, uid: str = Depends(current_uid)):
    with ai_request(uid) as refund:
        return _generate(body, refund)


def _generate(body: StepIn, refund):
    """Stream the answer for one step. The final `done` event carries the extracted contract for the next steps."""
    p = body.project.model_dump()
    _check_step(p, body.step)
    msgs = spec.messages(body.step, p)

    def run():
        text = ""
        try:
            for chunk in llm.stream(msgs, max_tokens=6000):
                text += chunk
                yield sse.event("delta", text=chunk)
            yield sse.event("done", contract=spec.extract_contract(body.step, text))
        except llm.AIUnavailable as e:
            refund()
            yield sse.event("error", message=str(e))

    return sse.response(run())


@router.post("/import/github", dependencies=[Depends(github_guard)])
def import_github(body: ImportIn):
    try:
        owner, repo = github.parse_repo(body.url)
    except ValueError as e:
        raise HTTPException(422, str(e)) from None
    try:
        return github.import_repo(owner, repo)
    except github.GitHubError as e:
        raise HTTPException(e.status, str(e)) from None


# ---------- storage ----------
@router.get("", response_model=list[ProjectOut])
def list_(uid: str = Depends(current_uid), db: Session = Depends(get_db)):
    return db.scalars(select(Project).where(Project.user_id == uid).order_by(Project.created_at)).all()


@router.post("", response_model=ProjectOut, status_code=201)
def create(body: ProjectData, uid: str = Depends(current_uid), db: Session = Depends(get_db)):
    if (db.scalar(select(func.count()).select_from(Project).where(Project.user_id == uid)) or 0) >= MAX_PROJECTS:
        raise HTTPException(409, f"You can keep up to {MAX_PROJECTS} projects. Delete one first.")
    data, size = _dump(body)
    row = Project(user_id=uid, name=body.name, data=data, size_bytes=size)
    db.add(row)
    db.commit()
    return row


@router.put("/{pid}", response_model=ProjectOut)
def update(pid: str, body: ProjectData, uid: str = Depends(current_uid), db: Session = Depends(get_db)):
    row = _own(db, uid, pid)
    row.data, row.size_bytes = _dump(body)
    row.name = body.name
    db.commit()
    return row


@router.delete("/{pid}", status_code=204)
def delete(pid: str, uid: str = Depends(current_uid), db: Session = Depends(get_db)):
    db.delete(_own(db, uid, pid))
    db.commit()
    return Response(status_code=204)
