"""Unit and API tests for BuenChi BaZi microservice."""

from datetime import datetime
from unittest.mock import patch

from fastapi.testclient import TestClient
import pytest

from app.bazi_engine import calculate_bazi_chart, compute_true_solar_time
from app.main import app

client = TestClient(app)


def test_valid_chart_deterministic():
    chart = calculate_bazi_chart(
        birth_date="1998-05-15",
        birth_time="14:30",
        birth_city="Ciudad de México",
        gender="female",
    )
    assert chart.city_resolved == "Ciudad de México"
    assert len(chart.year_pillar.gan_zhi) == 2
    assert len(chart.month_pillar.gan_zhi) == 2
    assert len(chart.day_pillar.gan_zhi) == 2
    assert chart.hour_pillar is not None
    assert len(chart.hour_pillar.gan_zhi) == 2
    assert chart.birth_time_unknown is False
    assert sum(chart.element_counts.values()) == 8


@pytest.mark.parametrize("bad_date", ["2025-02-30", "2025-13-01", "2023-04-31", "not-a-date"])
def test_invalid_dates_rejected(bad_date):
    with pytest.raises(ValueError):
        calculate_bazi_chart(birth_date=bad_date, birth_time="10:00", birth_city="CDMX")


def test_late_zi_23_hour_set_sect_2():
    """Verify 23:00-24:00 (after True Solar Time) keeps the same day pillar under setSect(2)."""
    # Use exact standard meridian (-90.0, UTC-6) so 23:30 civil is near 23:30 solar.
    chart_evening = calculate_bazi_chart(
        birth_date="2000-06-10",
        birth_time="20:00",
        birth_city="Ciudad de México",
        longitude=-90.0,
        utc_offset=-6.0,
    )
    chart_late_zi = calculate_bazi_chart(
        birth_date="2000-06-10",
        birth_time="23:30",
        birth_city="Ciudad de México",
        longitude=-90.0,
        utc_offset=-6.0,
    )
    assert chart_late_zi.day_pillar.gan_zhi == chart_evening.day_pillar.gan_zhi


def test_true_solar_time_correction_mexico():
    # CDMX (-99.1332) is 9.1332 degrees west of -90 -> ~ -36.53 min before EoT.
    local_dt = datetime(2025, 3, 20, 12, 0)
    solar_dt, offset_min = compute_true_solar_time(local_dt, longitude=-99.1332, utc_offset=-6.0)
    assert -53.0 <= offset_min <= -20.0
    assert solar_dt < local_dt

    # Monterrey (-100.3161) is further west than CDMX.
    _, mty_offset = compute_true_solar_time(local_dt, longitude=-100.3161, utc_offset=-6.0)
    assert mty_offset < offset_min


def test_unknown_birth_time_omits_hour_pillar():
    chart = calculate_bazi_chart(
        birth_date="1999-08-20",
        birth_time="unknown",
        birth_city="Guadalajara",
        gender="female",
    )
    assert chart.birth_time_unknown is True
    assert chart.hour_pillar is None
    assert sum(chart.element_counts.values()) == 6


def test_health_and_chart_endpoints():
    health_resp = client.get("/health")
    assert health_resp.status_code == 200
    assert health_resp.json()["status"] == "ok"

    bad_resp = client.post(
        "/v1/bazi/chart",
        json={"birth_date": "2025-02-30", "birth_time": "12:00", "birth_city": "CDMX"},
    )
    assert bad_resp.status_code == 422


def test_report_pdf_generation_and_mocked_r2_upload():
    mock_r2 = {
        "bucket": "buenchi-pdf",
        "key": "reports/bazi-ord_test_123.pdf",
        "url": "https://media.buenchi.mx/reports/bazi-ord_test_123.pdf",
    }
    with patch("app.main.upload_pdf_to_r2", return_value=mock_r2) as mocked_upload:
        resp = client.post(
            "/v1/bazi/report",
            json={
                "birth_date": "1997-11-03",
                "birth_time": "09:15",
                "birth_city": "Monterrey",
                "gender": "female",
                "customer_name": "Sofía Test",
                "order_id": "ord_test_123",
                "upload_to_r2": True,
                "include_pdf_base64": True,
            },
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["pdf_size_bytes"] > 500
    assert data["r2"] == mock_r2
    assert "Aviso:" in data["interpretation"]
    mocked_upload.assert_called_once()
    uploaded_bytes = mocked_upload.call_args[0][0]
    assert uploaded_bytes.startswith(b"%PDF-1.")
