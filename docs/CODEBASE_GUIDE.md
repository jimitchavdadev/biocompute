# Codebase Guide — BioCompute: Biological Data Analysis (R02)

**Verification Status:** `IMPLEMENTED AND VERIFIED`

## 1. Directory & File Inventory
Total tracked source/config files (excluding `node_modules`, `.next`, `.git`, build caches): **48**

```text
.dockerignore
.env.example
.gitignore
API.md
CHANGELOG.md
DATABASE.md
DECISIONS.md
DEPLOYMENT.md
DEVELOPMENT.md
PROJECT_STATUS.md
README.md
ROADMAP.md
SYSTEM_DESIGN.md
TESTING.md
docker-compose.yml
backend/.coverage
backend/Dockerfile
backend/pytest.ini
backend/requirements-dev.txt
backend/requirements.txt
backend/app/main.py
backend/app/schemas.py
backend/app/api/router.py
backend/app/core/config.py
backend/app/core/database.py
backend/app/core/security.py
backend/app/engine/bio_engine.py
backend/app/engine/seeder.py
backend/app/models/__init__.py
backend/tests/test_biocompute.py
frontend/Dockerfile
frontend/index.html
frontend/nginx.conf
frontend/package-lock.json
frontend/package.json
frontend/tsconfig.json
frontend/tsconfig.tsbuildinfo
frontend/vite.config.ts
frontend/src/App.vue
frontend/src/index.css
frontend/src/main.ts
frontend/src/api/client.ts
frontend/src/components/AuthCard.vue
frontend/src/components/PipelineWorkbench.vue
frontend/src/test/App.test.ts
frontend/src/test/setup.ts
frontend/src/types/bio.ts
scripts/check_line_limits.py
```

## 2. Entry Points & Key Files
- **Frontend entry/pages:**
- `frontend/src/App.vue`
- **Test suites:**
- `backend/tests/test_biocompute.py`
- `frontend/src/test/App.test.ts`

## 3. Dependency Management
- **Backend packages:** PyJWT, asyncpg, biopython, fastapi, polars, pwdlib[argon2], pydantic-settings, python-multipart, sqlalchemy[asyncio], uvicorn[standard]
- **Frontend packages:** @tailwindcss/vite, @testing-library/jest-dom, @testing-library/vue, @vitejs/plugin-vue, jsdom, lucide-vue-next, tailwindcss, typescript, vite, vitest, vue, vue-tsc
