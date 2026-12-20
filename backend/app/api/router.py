"""BioCompute API router and endpoints."""
from __future__ import annotations

import hashlib
import json
import re
import time
import uuid
from pathlib import Path

import jwt
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import create_access_token, decode_access_token, hash_password, verify_password
from app.engine.bio_engine import execute_pipeline, run_qc, sha256_file
from app.models import BioDataset, PipelineRun, User
from app.schemas import CompareIn, DatasetOut, RunCreate, RunOut, TokenOut, UserLogin, UserOut, UserRegister

router = APIRouter()
bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: AsyncSession = Depends(get_db),
) -> User:
    if creds is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")
    try:
        uid = decode_access_token(creds.credentials).get("sub")
        if not uid:
            raise ValueError("Missing subject")
    except (jwt.PyJWTError, ValueError) as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token.") from exc
    user = (await db.execute(select(User).where(User.id == uid))).scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found.")
    return user


@router.get("/health")
async def health(db: AsyncSession = Depends(get_db)) -> dict[str, str]:
    await db.execute(text("SELECT 1"))
    return {"status": "ok", "engine": "biopython+polars"}


@router.post("/auth/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
async def register(payload: UserRegister, db: AsyncSession = Depends(get_db)) -> TokenOut:
    email = payload.email.strip().lower()
    if (await db.execute(select(User).where(User.email == email))).scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered.")
    user = User(email=email, full_name=payload.full_name.strip(), hashed_password=hash_password(payload.password))
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return TokenOut(access_token=create_access_token(user.id, user.role, user.email), user=UserOut.model_validate(user))


@router.post("/auth/login", response_model=TokenOut)
async def login(payload: UserLogin, db: AsyncSession = Depends(get_db)) -> TokenOut:
    user = (await db.execute(select(User).where(User.email == payload.email.strip().lower()))).scalar_one_or_none()
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials.")
    return TokenOut(access_token=create_access_token(user.id, user.role, user.email), user=UserOut.model_validate(user))


@router.get("/auth/me", response_model=UserOut)
async def me(user: User = Depends(get_current_user)) -> UserOut:
    return UserOut.model_validate(user)


@router.get("/datasets", response_model=list[DatasetOut])
async def list_datasets(db: AsyncSession = Depends(get_db)) -> list[DatasetOut]:
    rows = (await db.execute(select(BioDataset).order_by(BioDataset.created_at.desc()))).scalars().all()
    return [DatasetOut.model_validate(r) for r in rows]


@router.post("/datasets/upload", response_model=DatasetOut, status_code=status.HTTP_201_CREATED)
async def upload_dataset(
    file: UploadFile = File(...),
    name: str = Form(..., min_length=3, max_length=180),
    organism: str = Form("Homo sapiens", min_length=2, max_length=120),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DatasetOut:
    ext = Path(file.filename or "data.fasta").suffix.lower()
    if ext not in {".fasta", ".fa", ".csv"}:
        raise HTTPException(status_code=400, detail="Only .fasta, .fa, or .csv files are supported.")
    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    slug = f"{re.sub(r'[^a-z0-9-]+', '-', name.lower()).strip('-')[:40]}-{uuid.uuid4().hex[:6]}"
    target = get_settings().data_dir / "datasets" / f"{slug}{ext}"
    target.write_bytes(content)
    assay = "fasta" if ext in {".fasta", ".fa"} else "expression_csv"
    try:
        count, qc = run_qc(target, assay)
    except Exception as exc:
        target.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail=f"QC failed: {exc}") from exc
    ds = BioDataset(
        slug=slug, name=name.strip(), organism=organism.strip(), assay_type=assay,
        file_path=str(target), sha256_hash=sha256_file(target), sample_count=count, qc_json=qc, owner_id=user.id,
    )
    db.add(ds)
    await db.commit()
    await db.refresh(ds)
    return DatasetOut.model_validate(ds)


@router.get("/runs", response_model=list[RunOut])
async def list_runs(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> list[RunOut]:
    rows = (await db.execute(select(PipelineRun).where(PipelineRun.owner_id == user.id).order_by(PipelineRun.created_at.desc()))).scalars().all()
    return [RunOut.model_validate(r) for r in rows]


@router.post("/runs", response_model=RunOut, status_code=status.HTTP_201_CREATED)
async def create_run(payload: RunCreate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> RunOut:
    ds = (await db.execute(select(BioDataset).where(BioDataset.id == payload.dataset_id))).scalar_one_or_none()
    if ds is None:
        raise HTTPException(status_code=404, detail="Dataset not found.")
    t0 = time.perf_counter()
    metrics, results = execute_pipeline(Path(ds.file_path), ds.assay_type, payload.pipeline_name, payload.params)
    prov = hashlib.sha256(json.dumps({"ds": ds.sha256_hash, "pipe": payload.pipeline_name, "params": payload.params}, sort_keys=True).encode()).hexdigest()
    run = PipelineRun(
        dataset_id=ds.id, owner_id=user.id, pipeline_name=payload.pipeline_name,
        params_json=payload.params, metrics_json=metrics, results_json=results,
        provenance_hash=prov, status="completed", duration_ms=int((time.perf_counter() - t0) * 1000),
    )
    db.add(run)
    await db.commit()
    await db.refresh(run)
    return RunOut.model_validate(run)


@router.get("/runs/{run_id}/export")
async def export_run(run_id: str, format: str = Query("json", pattern="^(json|csv)$"), user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> Response:
    run = (await db.execute(select(PipelineRun).where(PipelineRun.id == run_id, PipelineRun.owner_id == user.id))).scalar_one_or_none()
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found.")
    if format == "json":
        return Response(content=RunOut.model_validate(run).model_dump_json(indent=2), media_type="application/json")
    lines = ["metric,value"] + [f"{k},{v}" for k, v in run.metrics_json.items()]
    return Response(content="\n".join(lines), media_type="text/csv")


@router.post("/compare")
async def compare_runs(payload: CompareIn, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    runs = (await db.execute(select(PipelineRun).where(PipelineRun.id.in_(payload.run_ids), PipelineRun.owner_id == user.id))).scalars().all()
    if len(runs) < 2:
        raise HTTPException(status_code=400, detail="Select at least 2 completed runs owned by you.")
    return {"runs": [RunOut.model_validate(r) for r in runs]}
