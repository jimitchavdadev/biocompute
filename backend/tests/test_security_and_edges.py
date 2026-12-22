"""Security, authorization, validation, and edge-case tests for BioCompute."""
from __future__ import annotations

import pytest
from tests.test_biocompute import client  # noqa: F401


@pytest.mark.asyncio
async def test_auth_and_cross_user_isolation(client):  # noqa: F811
    assert (await client.get("/api/v1/runs")).status_code == 401
    assert (await client.get("/api/v1/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"})).status_code == 401

    u1 = (await client.post("/api/v1/auth/register", json={"email": "u1@bio.org", "password": "Password123!", "full_name": "User One"})).json()
    u2 = (await client.post("/api/v1/auth/register", json={"email": "u2@bio.org", "password": "Password123!", "full_name": "User Two"})).json()
    h1 = {"Authorization": f"Bearer {u1['access_token']}"}
    h2 = {"Authorization": f"Bearer {u2['access_token']}"}

    dup = await client.post("/api/v1/auth/register", json={"email": "u1@bio.org", "password": "Password123!", "full_name": "Dup"})
    assert dup.status_code == 409

    bad_login = await client.post("/api/v1/auth/login", json={"email": "u1@bio.org", "password": "WrongPassword"})
    assert bad_login.status_code == 401

    up = await client.post(
        "/api/v1/datasets/upload", headers=h1,
        files={"file": ("private.fasta", b">P1\nATGCGATCGATCGATC\n", "text/plain")},
        data={"name": "Private Seq", "organism": "E. coli"},
    )
    assert up.status_code == 201
    priv_id = up.json()["id"]

    # User 2 cannot view or run User 1's private dataset
    ds_u2 = (await client.get("/api/v1/datasets", headers=h2)).json()
    assert all(d["id"] != priv_id for d in ds_u2)
    assert (await client.get(f"/api/v1/datasets/{priv_id}", headers=h2)).status_code == 404
    assert (await client.post("/api/v1/runs", headers=h2, json={"dataset_id": priv_id, "pipeline_name": "gc_kmer_profile"})).status_code == 404

    # User 1 creates a run; User 2 cannot view or export it
    run_u1 = (await client.post("/api/v1/runs", headers=h1, json={"dataset_id": priv_id, "pipeline_name": "gc_kmer_profile"})).json()
    assert (await client.get(f"/api/v1/runs/{run_u1['id']}", headers=h2)).status_code == 404
    assert (await client.get(f"/api/v1/runs/{run_u1['id']}/export?format=csv", headers=h2)).status_code == 404


@pytest.mark.asyncio
async def test_validation_and_pipeline_compatibility(client):  # noqa: F811
    u1 = (await client.post("/api/v1/auth/register", json={"email": "val@bio.org", "password": "Password123!", "full_name": "Val User"})).json()
    h1 = {"Authorization": f"Bearer {u1['access_token']}"}
    ds_list = (await client.get("/api/v1/datasets", headers=h1)).json()
    fasta_ds = next(d for d in ds_list if d["assay_type"] == "fasta")
    expr_ds = next(d for d in ds_list if d["assay_type"] == "expression_csv")

    # Incompatible pipeline/assay rejected with 422
    bad1 = await client.post("/api/v1/runs", headers=h1, json={"dataset_id": expr_ds["id"], "pipeline_name": "gc_kmer_profile"})
    assert bad1.status_code == 422
    bad2 = await client.post("/api/v1/runs", headers=h1, json={"dataset_id": fasta_ds["id"], "pipeline_name": "differential_expression"})
    assert bad2.status_code == 422

    # Invalid file extension, empty file, bad CSV (non-numeric), bad FASTA characters
    assert (await client.post("/api/v1/datasets/upload", headers=h1, files={"file": ("bad.txt", b"hello", "text/plain")}, data={"name": "Bad Ext"})).status_code == 400
    assert (await client.post("/api/v1/datasets/upload", headers=h1, files={"file": ("empty.fasta", b"", "text/plain")}, data={"name": "Empty File"})).status_code == 400
    assert (await client.post("/api/v1/datasets/upload", headers=h1, files={"file": ("bad.csv", b"gene_id,c1,c2\nTP53,abc,1.0\n", "text/csv")}, data={"name": "NonNumeric CSV"})).status_code == 422
    assert (await client.post("/api/v1/datasets/upload", headers=h1, files={"file": ("bad.fasta", b">X\nATG123!\n", "text/plain")}, data={"name": "Bad Fasta"})).status_code == 422
