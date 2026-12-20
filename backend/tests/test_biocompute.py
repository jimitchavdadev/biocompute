"""Unit and integration tests for BioCompute QC, Biopython/Polars pipelines, auth, and API."""
from __future__ import annotations

from pathlib import Path
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings
from app.core.database import Base, get_db
from app.engine.bio_engine import execute_pipeline, run_qc
from app.engine.seeder import ensure_seed_datasets
from app.main import create_app
from app.models import BioDataset


@pytest_asyncio.fixture
async def client(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
    monkeypatch.setenv("SEED_DEMO_DATA", "false")
    get_settings.cache_clear()
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    specs = ensure_seed_datasets(tmp_path / "data" / "datasets")
    async with session_factory() as db:
        for spec in specs:
            cnt, qc = run_qc(spec["file_path"], spec["assay_type"])
            db.add(BioDataset(
                slug=spec["slug"], name=spec["name"], organism=spec["organism"], assay_type=spec["assay_type"],
                file_path=str(spec["file_path"]), sha256_hash="seedhash", sample_count=cnt, qc_json=qc,
            ))
        await db.commit()

    app = create_app()

    async def override_db():
        async with session_factory() as s:
            yield s

    app.dependency_overrides[get_db] = override_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()
    await engine.dispose()
    get_settings.cache_clear()


def test_biopython_and_polars_engines(tmp_path: Path):
    specs = ensure_seed_datasets(tmp_path / "ds")
    cnt_f, qc_f = run_qc(specs[0]["file_path"], "fasta")
    assert cnt_f == 3 and qc_f["status"] == "pass"
    m1, r1 = execute_pipeline(specs[0]["file_path"], "fasta", "gc_kmer_profile", {"kmer_size": 3})
    assert m1["sequences_analyzed"] == 3 and m1["mean_mw_da"] > 1000 and len(r1["top_kmers"]) > 0

    m2, r2 = execute_pipeline(specs[0]["file_path"], "fasta", "orf_translation", {})
    assert m2["mean_aa_length"] > 10 and m2["mean_longest_orf_aa"] > 0
    assert "orf_frame" in r2["translations"][0]

    cnt_c, qc_c = run_qc(specs[1]["file_path"], "expression_csv")
    assert cnt_c == 4 and qc_c["null_cells"] == 0
    m3, r3 = execute_pipeline(specs[1]["file_path"], "expression_csv", "differential_expression", {"log2fc_threshold": 1.0})
    assert m3["significant_genes"] >= 3 and m3["max_abs_z_score"] > 0 and "z_score" in r3["top_genes"][0]


@pytest.mark.asyncio
async def test_api_auth_upload_run_compare_export(client):
    assert (await client.get("/api/v1/health")).status_code == 200
    reg = await client.post("/api/v1/auth/register", json={"email": "maya@bio.org", "password": "Password123!", "full_name": "Dr. Maya"})
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}
    assert (await client.get("/api/v1/auth/me", headers=headers)).status_code == 200

    ds_list = (await client.get("/api/v1/datasets", headers=headers)).json()
    assert len(ds_list) == 2
    assert (await client.get(f"/api/v1/datasets/{ds_list[0]['id']}", headers=headers)).status_code == 200

    fasta_up = await client.post(
        "/api/v1/datasets/upload", headers=headers,
        files={"file": ("sample.fasta", b">S1\nATGCGTACGTAGCTAGCTAG\n", "text/plain")},
        data={"name": "Custom Spike", "organism": "Virus"},
    )
    assert fasta_up.status_code == 201

    fasta_ds = next(d for d in ds_list if d["assay_type"] == "fasta")
    expr_ds = next(d for d in ds_list if d["assay_type"] == "expression_csv")
    r1 = (await client.post("/api/v1/runs", headers=headers, json={"dataset_id": fasta_ds["id"], "pipeline_name": "gc_kmer_profile", "params": {"kmer_size": 3}})).json()
    r2 = (await client.post("/api/v1/runs", headers=headers, json={"dataset_id": fasta_ds["id"], "pipeline_name": "gc_kmer_profile", "params": {"kmer_size": 4}})).json()
    r3 = (await client.post("/api/v1/runs", headers=headers, json={"dataset_id": expr_ds["id"], "pipeline_name": "differential_expression"})).json()
    assert r1["status"] == "completed" and r3["status"] == "completed"
    assert (await client.get(f"/api/v1/runs/{r1['id']}", headers=headers)).status_code == 200

    cmp = await client.post("/api/v1/compare", headers=headers, json={"run_ids": [r1["id"], r2["id"]]})
    assert cmp.status_code == 200
    cmp_body = cmp.json()
    assert len(cmp_body["runs"]) == 2
    assert cmp_body["provenance_diff"]["same_dataset"] is True
    assert cmp_body["provenance_diff"]["same_provenance_hash"] is False
    assert "unique_kmers" in cmp_body["metrics_comparison"]

    csv_exp = await client.get(f"/api/v1/runs/{r1['id']}/export?format=csv", headers=headers)
    assert csv_exp.status_code == 200 and "sequences_analyzed" in csv_exp.text
    json_exp = await client.get(f"/api/v1/runs/{r1['id']}/export?format=json", headers=headers)
    assert json_exp.status_code == 200 and r1["id"] in json_exp.text
