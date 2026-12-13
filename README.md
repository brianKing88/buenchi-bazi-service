# BuenChi BaZi Microservice

FastAPI microservice for deterministic Chinese BaZi (Four Pillars) calculations using `lunar-python`, Mexican True Solar Time adjustment, Spanish LLM interpretation, PDF rendering, and Cloudflare R2 upload.

## Endpoints
- `GET /health`
- `POST /v1/bazi/chart`
- `POST /v1/bazi/report`

## Local Development & Tests
```bash
uv venv
source .venv/bin/activate
uv pip install -r requirements.txt
pytest -v
```
