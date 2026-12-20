"""BioCompute FastAPI application entrypoint."""
from __future__ import annotations

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from app.api.router import router as api_router
from app.core.config import get_settings
from app.core.database import AsyncSessionLocal, init_db
from app.core.security import hash_password
from app.engine.bio_engine import execute_pipeline, run_qc, sha256_file
from app.engine.seeder import ensure_seed_datasets
from app.models import BioDataset, PipelineRun, User


async def seed_workspace() -> None:
    s = get_settings()
    async with AsyncSessionLocal() as db:
        specs = ensure_seed_datasets(s.data_dir / "datasets")
        seeded_ds: list[BioDataset] = []
        for spec in specs:
            existing = (await db.execute(select(BioDataset).where(BioDataset.slug == spec["slug"]))).scalar_one_or_none()
            if existing:
                seeded_ds.append(existing)
                continue
            count, qc = run_qc(spec["file_path"], spec["assay_type"])
            ds = BioDataset(
                slug=spec["slug"], name=spec["name"], organism=spec["organism"], assay_type=spec["assay_type"],
                file_path=str(spec["file_path"]), sha256_hash=sha256_file(spec["file_path"]),
                sample_count=count, qc_json=qc,
            )
            db.add(ds)
            seeded_ds.append(ds)
        await db.commit()
        if not s.seed_demo_data or not seeded_ds:
            return
        user = (await db.execute(select(User).where(User.email == "bio@biocompute.org"))).scalar_one_or_none()
        if user is None:
            user = User(email="bio@biocompute.org", full_name="Dr. Maya Lin", hashed_password=hash_password("BioCompute2026!"))
            db.add(user)
            await db.commit()
            await db.refresh(user)
        if not (await db.execute(select(PipelineRun).where(PipelineRun.owner_id == user.id))).scalars().first():
            for ds, pipe in [(seeded_ds[0], "gc_kmer_profile"), (seeded_ds[1], "differential_expression")]:
                metrics, results = execute_pipeline(spec_path := __import__("pathlib").Path(ds.file_path), ds.assay_type, pipe, {})
                db.add(PipelineRun(
                    dataset_id=ds.id, owner_id=user.id, pipeline_name=pipe, params_json={},
                    metrics_json=metrics, results_json=results, provenance_hash=ds.sha256_hash, status="completed", duration_ms=15,
                ))
            await db.commit()


@asynccontextmanager
async def lifespan(_: FastAPI):
    await init_db()
    await seed_workspace()
    yield


def create_app() -> FastAPI:
    s = get_settings()
    application = FastAPI(title=s.app_name, version=s.app_version, lifespan=lifespan)
    application.add_middleware(
        CORSMiddleware, allow_origins=s.cors_origin_list, allow_credentials=True, allow_methods=["*"], allow_headers=["*"]
    )
    application.include_router(api_router, prefix=s.api_v1_prefix)
    return application


app = create_app()
