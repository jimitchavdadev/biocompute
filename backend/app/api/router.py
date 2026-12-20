"""BioCompute API router and domain endpoints."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import time
import uuid
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile, status
from sqlalchemy import or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth_routes import router as auth_router
from app.api.deps import get_current_user, get_optional_user
from app.core.config import get_settings
from app.core.database import get_db
from app.engine.bio_engine import execute_pipeline, run_qc, sha256_file
from app.models import BioDataset, PipelineRun, User
from app.schemas import CompareIn, CompareOut, DatasetOut, RunCreate, RunOut

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB

router = APIRouter()
router.include_router(auth_router)


def _csv_cell(val: Any) -> str:
    s = str(val)
    if s and s[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{s}"
    return s


@router.get("/health")
async def health(db: AsyncSession = Depends(get_db)) -> dict[str, str]:
    await db.execute(text("SELECT 1"))
    return {"status": "ok", "engine": "biopython+polars"}


@router.get("/datasets", response_model=list[DatasetOut])
async def list_datasets(
    user: User | None = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
) -> list[DatasetOut]:
    cond = BioDataset.owner_id.is_(None)
    if user is not None:
        cond = or_(BioDataset.owner_id.is_(None), BioDataset.owner_id == user.id)
    rows = (await db.execute(select(BioDataset).where(cond).order_by(BioDataset.created_at.desc()))).scalars().all()
    return [DatasetOut.model_validate(r) for r in rows]


@router.get("/datasets/{dataset_id}", response_model=DatasetOut)
async def get_dataset(
    dataset_id: str,
    user: User | None = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db),
) -> DatasetOut:
    ds = (await db.execute(select(BioDataset).where(BioDataset.id == dataset_id))).scalar_one_or_none()
    if ds is None or (ds.owner_id is not None and (user is None or ds.owner_id != user.id)):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Dataset not found.")
    return DatasetOut.model_validate(ds)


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
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Uploaded file exceeds 10 MB limit.")
    slug_base = re.sub(r"[^a-z0-9-]+", "-", name.lower()).strip("-")[:40] or "dataset"
    slug = f"{slug_base}-{uuid.uuid4().hex[:6]}"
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


@router.get("/runs/{run_id}", response_model=RunOut)
async def get_run(run_id: str, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> RunOut:
    run = (await db.execute(select(PipelineRun).where(PipelineRun.id == run_id, PipelineRun.owner_id == user.id))).scalar_one_or_none()
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found.")
    return RunOut.model_validate(run)


@router.post("/runs", response_model=RunOut, status_code=status.HTTP_201_CREATED)
async def create_run(payload: RunCreate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> RunOut:
    ds = (await db.execute(select(BioDataset).where(BioDataset.id == payload.dataset_id))).scalar_one_or_none()
    if ds is None or (ds.owner_id is not None and ds.owner_id != user.id):
        raise HTTPException(status_code=404, detail="Dataset not found.")
    t0 = time.perf_counter()
    try:
        metrics, results = execute_pipeline(Path(ds.file_path), ds.assay_type, payload.pipeline_name, payload.params)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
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
async def export_run(run_id: str, fmt: str = Query("json", alias="format", pattern="^(json|csv)$"), user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> Response:
    run = (await db.execute(select(PipelineRun).where(PipelineRun.id == run_id, PipelineRun.owner_id == user.id))).scalar_one_or_none()
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found.")
    if fmt == "json":
        return Response(
            content=RunOut.model_validate(run).model_dump_json(indent=2),
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="biocompute-{run_id[:8]}.json"'},
        )
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["metric", "value"])
    for k, v in run.metrics_json.items():
        writer.writerow([_csv_cell(k), _csv_cell(v)])
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="biocompute-{run_id[:8]}.csv"'},
    )


@router.post("/compare", response_model=CompareOut)
async def compare_runs(payload: CompareIn, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> CompareOut:
    unique_ids = list(dict.fromkeys(payload.run_ids))
    if len(unique_ids) < 2:
        raise HTTPException(status_code=400, detail="Select at least 2 distinct runs to compare.")
    runs = (await db.execute(select(PipelineRun).where(PipelineRun.id.in_(unique_ids), PipelineRun.owner_id == user.id))).scalars().all()
    if len(runs) < 2:
        raise HTTPException(status_code=400, detail="Select at least 2 completed runs owned by you.")
    run_map = {r.id: r for r in runs}
    ordered = [run_map[rid] for rid in unique_ids if rid in run_map]
    metric_keys = sorted({k for r in ordered for k in r.metrics_json.keys()})
    comparison: dict[str, dict[str, Any]] = {}
    for key in metric_keys:
        vals = [r.metrics_json.get(key) for r in ordered]
        nums = [float(v) for v in vals if isinstance(v, (int, float))]
        base = ordered[0].metrics_json.get(key)
        deltas = [round(float(v) - float(base), 4) if isinstance(v, (int, float)) and isinstance(base, (int, float)) else None for v in vals]
        comparison[key] = {"values": vals, "deltas_vs_first": deltas, "min": min(nums) if nums else None, "max": max(nums) if nums else None}
    prov_diff = {
        "same_dataset": len({r.dataset_id for r in ordered}) == 1,
        "same_pipeline": len({r.pipeline_name for r in ordered}) == 1,
        "same_provenance_hash": len({r.provenance_hash for r in ordered}) == 1,
        "provenance_hashes": [r.provenance_hash for r in ordered],
        "param_keys_differing": sorted({k for r in ordered for k in r.params_json.keys() if len({json.dumps(x.params_json.get(k), sort_keys=True) for x in ordered}) > 1}),
    }
    return CompareOut(runs=[RunOut.model_validate(r) for r in ordered], metrics_comparison=comparison, provenance_diff=prov_diff)
