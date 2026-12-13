"""Major Mexican city coordinates and standard UTC offsets for True Solar Time correction."""

from __future__ import annotations

from dataclasses import dataclass
import unicodedata


@dataclass(frozen=True)
class CityLocation:
    name: str
    longitude: float
    latitude: float
    utc_offset: float


# Standard UTC offsets in Mexico (Mexico abolished DST in 2022 outside border zones).
MEXICO_CITIES: dict[str, CityLocation] = {
    "ciudad de mexico": CityLocation("Ciudad de México", -99.1332, 19.4326, -6.0),
    "cdmx": CityLocation("Ciudad de México", -99.1332, 19.4326, -6.0),
    "mexico city": CityLocation("Ciudad de México", -99.1332, 19.4326, -6.0),
    "guadalajara": CityLocation("Guadalajara", -103.3496, 20.6597, -6.0),
    "monterrey": CityLocation("Monterrey", -100.3161, 25.6866, -6.0),
    "puebla": CityLocation("Puebla", -98.2063, 19.0414, -6.0),
    "tijuana": CityLocation("Tijuana", -117.0382, 32.5149, -8.0),
    "leon": CityLocation("León", -101.6822, 21.1250, -6.0),
    "juarez": CityLocation("Ciudad Juárez", -106.4245, 31.6904, -7.0),
    "ciudad juarez": CityLocation("Ciudad Juárez", -106.4245, 31.6904, -7.0),
    "zapopan": CityLocation("Zapopan", -103.3889, 20.7214, -6.0),
    "merida": CityLocation("Mérida", -89.5926, 20.9674, -6.0),
    "queretaro": CityLocation("Querétaro", -100.3899, 20.5888, -6.0),
    "cancun": CityLocation("Cancún", -86.8515, 21.1619, -5.0),
    "hermosillo": CityLocation("Hermosillo", -110.9559, 29.0729, -7.0),
    "chihuahua": CityLocation("Chihuahua", -106.0691, 28.6330, -6.0),
    "oaxaca": CityLocation("Oaxaca", -96.7266, 17.0732, -6.0),
    "toluca": CityLocation("Toluca", -99.6557, 19.2826, -6.0),
    "san luis potosi": CityLocation("San Luis Potosí", -100.9855, 22.1565, -6.0),
    "aguascalientes": CityLocation("Aguascalientes", -102.2916, 21.8853, -6.0),
    "veracruz": CityLocation("Veracruz", -96.1342, 19.1738, -6.0),
    "morelia": CityLocation("Morelia", -101.1949, 19.7060, -6.0),
}


def _normalize(text: str) -> str:
    stripped = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return " ".join(stripped.lower().strip().split())


def resolve_city(city_input: str) -> CityLocation:
    """Resolve a Mexican city string (e.g. 'Ciudad de México, CDMX') to coordinates.

    Defaults to Ciudad de México (-99.1332, UTC-6) if no exact/prefix match is found.
    """
    norm = _normalize(city_input)
    primary = norm.split(",")[0].strip()

    if primary in MEXICO_CITIES:
        return MEXICO_CITIES[primary]

    for key, loc in MEXICO_CITIES.items():
        if key in norm:
            return loc

    return MEXICO_CITIES["cdmx"]
