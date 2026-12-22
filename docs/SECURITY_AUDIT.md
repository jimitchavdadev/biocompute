# Security Audit — BioCompute (R02)

## 1. Verified Controls
- **Password Hashing**: Argon2id via `pwdlib` (`PasswordHash.recommended()`).
- **JWT Authentication**: HS256 signed tokens with `sub`, `role`, `email`, `iat`, `exp`. Protected endpoints reject missing/malformed tokens with `401`.
- **Object-Level Authorization (IDOR Prevention)**: `GET /runs`, `GET /runs/{id}`, `GET /runs/{id}/export`, and `POST /compare` scope queries by `owner_id == user.id`. `GET /datasets`, `GET /datasets/{id}`, and `POST /runs` enforce `owner_id IS NULL OR owner_id == user.id` so user-uploaded datasets are private to their owner.
- **Upload Hardening**: Extension allowlist (`.fasta`, `.fa`, `.csv`), 10 MB read cap (`413`), randomized slugged storage filename, and strict Biopython/Polars validation (`422`) with temp-file cleanup on failure.
- **CSV Formula Injection Mitigation**: `_csv_cell()` prefixes leading `=`, `+`, `-`, `@`, `\t`, `\r` with `'` before `csv.writer` serialization.
- **SQL Injection**: Parameterized SQLAlchemy ORM queries throughout.

## 2. Unresolved Risks / Operational Hardening Required for Production
- **Default JWT Secret**: `config.py` includes a fallback development `jwt_secret`; production deployments MUST override `JWT_SECRET` via environment/secret manager.
- **Rate Limiting**: BioCompute has no built-in per-IP rate limiting middleware (relies on reverse proxy / gateway in production).
- **CORS**: Restricted to configured `CORS_ORIGINS` (`localhost:22300`, `127.0.0.1:22300` by default).
