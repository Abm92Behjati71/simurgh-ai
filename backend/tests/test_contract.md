# API smoke-test contract

Run the service from `backend/` with `uvicorn app.main:app --reload`.

- `GET /health` returns HTTP 200 and `{"status":"ok", ...}`.
- `POST /api/v1/chat` with `{"message":"hello"}` and the mock provider returns HTTP 200.
- Empty messages and messages longer than 12,000 characters are rejected by request validation.
- An unknown provider returns HTTP 503; it must not silently route data elsewhere.

Automated tests will be added alongside the first CI workflow.
