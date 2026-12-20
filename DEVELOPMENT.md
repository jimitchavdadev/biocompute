# Development Guide — BioCompute

## Backend
```bash
.venv/bin/uvicorn app.main:app --app-dir backend --host 0.0.0.0 --port 22800 --reload
```
## Frontend
```bash
cd frontend && npm install && npm run dev -- --port 22300
```
## Tests
```bash
cd backend && ../.venv/bin/python -m pytest --cov=app --cov-report=term-missing
cd frontend && npm test && npm run build
```
