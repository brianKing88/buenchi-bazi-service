"""FastAPI entrypoint for BuenChi BaZi calculation and PDF generation."""

import base64
from typing import Literal, Optional
import uuid

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.bazi_engine import BaZiChart, calculate_bazi_chart
from app.llm_interpreter import generate_spanish_interpretation
from app.pdf_generator import render_bazi_pdf
from app.r2_storage import upload_pdf_to_r2

app = FastAPI(title="BuenChi BaZi Service", version="0.1.0")


class ChartRequest(BaseModel):
    birth_date: str = Field(..., description="YYYY-MM-DD")
    birth_time: Optional[str] = Field(None, description="HH:MM (24h) or 'unknown'")
    birth_city: str = Field("Ciudad de México", description="Birth city in Mexico")
    gender: Literal["female", "male"] = "female"
    longitude: Optional[float] = None
    utc_offset: Optional[float] = None


class ReportRequest(ChartRequest):
    customer_name: str = "Cliente BuenChi"
    order_id: Optional[str] = None
    upload_to_r2: bool = True
    include_pdf_base64: bool = False


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "buenchi-bazi-service"}


@app.post("/v1/bazi/chart", response_model=BaZiChart)
def create_chart(req: ChartRequest) -> BaZiChart:
    try:
        return calculate_bazi_chart(
            birth_date=req.birth_date,
            birth_time=req.birth_time,
            birth_city=req.birth_city,
            gender=req.gender,
            longitude=req.longitude,
            utc_offset=req.utc_offset,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/v1/bazi/report")
async def create_report(req: ReportRequest) -> dict:
    try:
        chart = calculate_bazi_chart(
            birth_date=req.birth_date,
            birth_time=req.birth_time,
            birth_city=req.birth_city,
            gender=req.gender,
            longitude=req.longitude,
            utc_offset=req.utc_offset,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    interpretation = await generate_spanish_interpretation(chart, req.customer_name)
    pdf_bytes = render_bazi_pdf(chart, interpretation, req.customer_name)

    r2_result = None
    if req.upload_to_r2:
        prefix = req.order_id or uuid.uuid4().hex[:12]
        object_key = f"reports/bazi-{prefix}.pdf"
        r2_result = upload_pdf_to_r2(pdf_bytes, object_key)

    response = {
        "chart": chart.model_dump(),
        "interpretation": interpretation,
        "pdf_size_bytes": len(pdf_bytes),
        "r2": r2_result,
    }
    if req.include_pdf_base64:
        response["pdf_base64"] = base64.b64encode(pdf_bytes).decode("ascii")
    return response
