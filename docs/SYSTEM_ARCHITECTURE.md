# System Architecture — BioCompute: Biological Data Analysis (R02)

**Verification Status:** `IMPLEMENTED AND VERIFIED`

## 1. Architectural Style
BioCompute: Biological Data Analysis follows a decoupled client-server architecture with a dedicated API backend, persistent datastore(s), and an interactive frontend client.

## 2. High-Level Architecture Diagram
```mermaid
flowchart LR
    User["User / Operator"] --> UI["Frontend Client (@tailwindcss/vite, @testing-library/jest-dom, @testing-library/vue)"]
    UI -->|HTTP / JSON| API["Backend Service (PyJWT, asyncpg, biopython)"]
    API --> DB["Data Store (postgres:16-alpine)"]
```

## 3. Component Responsibilities
- **Frontend:** Located in `frontend/src/App.vue`, handles user workflows, forms, and live API state rendering.
- **Backend API:** Exposes REST/HTTP endpoints (10 detected) and executes domain logic.
- **Database & Infrastructure:** Provisioned via `docker-compose.yml` (postgres:16-alpine).

## 4. Error Handling & Recovery
- Input validation errors return HTTP `400` / `422` JSON responses.
- Database schema initialization is idempotent on startup or migration execution.
