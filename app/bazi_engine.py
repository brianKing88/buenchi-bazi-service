"""Deterministic BaZi (Four Pillars) calculation engine using lunar-python.

Never delegates astrological/calendar math to an LLM.
"""

from __future__ import annotations

from datetime import datetime, timedelta
import math
from typing import Literal, Optional, Union

from lunar_python import Solar
from pydantic import BaseModel, Field

from app.cities import resolve_city

WUXING_MAP = {
    "木": "Madera",
    "火": "Fuego",
    "土": "Tierra",
    "金": "Metal",
    "水": "Agua",
}

CRYSTAL_BY_ELEMENT = {
    "Madera": "Aventurina Verde o Jade — nutre tu crecimiento, claridad y nuevos proyectos.",
    "Fuego": "Cuarzo Rosa o Cornalina — canaliza tu calidez, carisma y expresión sin desgaste.",
    "Tierra": "Ojo de Tigre o Citrino — fortalece tu estabilidad, enfoque y materialización.",
    "Metal": "Cuarzo Blanco o Pirita — aporta estructura, discernimiento y límites sanos.",
    "Agua": "Amatista o Aguamarina — potencia tu intuición, calma mental y adaptabilidad.",
}


class Pillar(BaseModel):
    gan: str
    zhi: str
    gan_zhi: str
    wu_xing: str
    na_yin: str
    shi_shen_gan: str


class BaZiChart(BaseModel):
    birth_date: str
    birth_time: Optional[str] = None
    birth_time_unknown: bool = False
    city_resolved: str
    longitude: float
    utc_offset: float
    solar_correction_minutes: float
    true_solar_datetime: str
    gender: Literal["female", "male"]
    day_master: str
    day_master_element: str
    year_pillar: Pillar
    month_pillar: Pillar
    day_pillar: Pillar
    hour_pillar: Optional[Pillar] = None
    element_counts: dict[str, int]
    weakest_element: str
    recommended_crystal: str
    dayun_cycles: list[dict[str, Union[str, int]]] = Field(default_factory=list)


def equation_of_time_minutes(dt: datetime) -> float:
    """Compute the Equation of Time in minutes (Spencer 1971 approximation)."""
    day_of_year = dt.timetuple().tm_yday
    b = 2.0 * math.pi * (day_of_year - 1) / 365.0
    eot_rad = 229.18 * (
        0.000075
        + 0.001868 * math.cos(b)
        - 0.032077 * math.sin(b)
        - 0.014615 * math.cos(2 * b)
        - 0.040849 * math.sin(2 * b)
    )
    return round(eot_rad, 2)


def compute_true_solar_time(
    local_dt: datetime, longitude: float, utc_offset: float
) -> tuple[datetime, float]:
    """Adjust local civil time to True Solar Time using longitude and Equation of Time."""
    standard_meridian = utc_offset * 15.0
    longitude_offset_min = (longitude - standard_meridian) * 4.0
    eot_min = equation_of_time_minutes(local_dt)
    total_offset_min = round(longitude_offset_min + eot_min, 2)
    return local_dt + timedelta(minutes=total_offset_min), total_offset_min


def _parse_birth_datetime(birth_date: str, birth_time: Optional[str]) -> tuple[datetime, bool]:
    """Strictly validate Gregorian date (rejecting invalid dates like 2025-02-30)."""
    try:
        date_part = datetime.strptime(birth_date.strip(), "%Y-%m-%d")
    except ValueError as exc:
        raise ValueError(f"Invalid birth_date '{birth_date}': {exc}") from exc

    if not birth_time:
        return date_part.replace(hour=12, minute=0), True

    norm_time = birth_time.strip().lower()
    if norm_time in {"unknown", "no se", "no sé", "desconocida", ""}:
        return date_part.replace(hour=12, minute=0), True

    try:
        parsed_time = datetime.strptime(norm_time, "%H:%M")
    except ValueError as exc:
        raise ValueError(
            f"Invalid birth_time '{birth_time}'. Use HH:MM (24h) or 'unknown'."
        ) from exc

    return date_part.replace(hour=parsed_time.hour, minute=parsed_time.minute), False


def calculate_bazi_chart(
    birth_date: str,
    birth_time: Optional[str] = None,
    birth_city: str = "Ciudad de México",
    gender: Literal["female", "male"] = "female",
    longitude: Optional[float] = None,
    utc_offset: Optional[float] = None,
) -> BaZiChart:
    """Compute a deterministic BaZi chart using lunar-python and True Solar Time."""
    local_dt, time_unknown = _parse_birth_datetime(birth_date, birth_time)
    city = resolve_city(birth_city)
    lon = longitude if longitude is not None else city.longitude
    tz = utc_offset if utc_offset is not None else city.utc_offset

    solar_dt, correction_min = compute_true_solar_time(local_dt, lon, tz)

    solar = Solar.fromYmdHms(
        solar_dt.year,
        solar_dt.month,
        solar_dt.day,
        solar_dt.hour,
        solar_dt.minute,
        0,
    )
    eight_char = solar.getLunar().getEightChar()
    # Standardize 23:00-24:00 day pillar boundary (setSect(2): late zi counts as same day's night zi).
    eight_char.setSect(2)

    year_pillar = Pillar(
        gan=eight_char.getYearGan(),
        zhi=eight_char.getYearZhi(),
        gan_zhi=eight_char.getYear(),
        wu_xing=eight_char.getYearWuXing(),
        na_yin=eight_char.getYearNaYin(),
        shi_shen_gan=eight_char.getYearShiShenGan(),
    )
    month_pillar = Pillar(
        gan=eight_char.getMonthGan(),
        zhi=eight_char.getMonthZhi(),
        gan_zhi=eight_char.getMonth(),
        wu_xing=eight_char.getMonthWuXing(),
        na_yin=eight_char.getMonthNaYin(),
        shi_shen_gan=eight_char.getMonthShiShenGan(),
    )
    day_pillar = Pillar(
        gan=eight_char.getDayGan(),
        zhi=eight_char.getDayZhi(),
        gan_zhi=eight_char.getDay(),
        wu_xing=eight_char.getDayWuXing(),
        na_yin=eight_char.getDayNaYin(),
        shi_shen_gan=eight_char.getDayShiShenGan(),
    )

    hour_pillar: Optional[Pillar] = None
    if not time_unknown:
        hour_pillar = Pillar(
            gan=eight_char.getTimeGan(),
            zhi=eight_char.getTimeZhi(),
            gan_zhi=eight_char.getTime(),
            wu_xing=eight_char.getTimeWuXing(),
            na_yin=eight_char.getTimeNaYin(),
            shi_shen_gan=eight_char.getTimeShiShenGan(),
        )

    element_counts = {es: 0 for es in WUXING_MAP.values()}
    pillars_for_count = [year_pillar, month_pillar, day_pillar]
    if hour_pillar is not None:
        pillars_for_count.append(hour_pillar)

    for p in pillars_for_count:
        for ch in p.wu_xing:
            if ch in WUXING_MAP:
                element_counts[WUXING_MAP[ch]] += 1

    day_master_zh = day_pillar.wu_xing[0] if day_pillar.wu_xing else "木"
    day_master_element = WUXING_MAP.get(day_master_zh, "Madera")
    weakest_element = min(element_counts, key=lambda k: element_counts[k])
    recommended_crystal = CRYSTAL_BY_ELEMENT[weakest_element]

    yun = eight_char.getYun(1 if gender == "male" else 0)
    dayun_cycles = []
    for dy in yun.getDaYun()[:5]:
        if dy.getGanZhi():
            dayun_cycles.append(
                {
                    "start_year": dy.getStartYear(),
                    "start_age": dy.getStartAge(),
                    "gan_zhi": dy.getGanZhi(),
                }
            )

    return BaZiChart(
        birth_date=birth_date,
        birth_time=None if time_unknown else birth_time,
        birth_time_unknown=time_unknown,
        city_resolved=city.name,
        longitude=lon,
        utc_offset=tz,
        solar_correction_minutes=correction_min,
        true_solar_datetime=solar_dt.strftime("%Y-%m-%d %H:%M"),
        gender=gender,
        day_master=day_pillar.gan,
        day_master_element=day_master_element,
        year_pillar=year_pillar,
        month_pillar=month_pillar,
        day_pillar=day_pillar,
        hour_pillar=hour_pillar,
        element_counts=element_counts,
        weakest_element=weakest_element,
        recommended_crystal=recommended_crystal,
        dayun_cycles=dayun_cycles,
    )
