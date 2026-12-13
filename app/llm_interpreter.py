"""Spanish BaZi interpretation generator with programmatic validation and safe fallback."""

import os
import httpx

from app.bazi_engine import BaZiChart

SPANISH_DISCLAIMER = (
    "Aviso: Esta lectura BaZi se ofrece únicamente con fines de entretenimiento, "
    "autoconocimiento y referencia cultural; no sustituye asesoría médica, "
    "psicológica, legal ni financiera."
)

SYSTEM_PROMPT = """Eres un asesor de autoconocimiento cultural especializado en BaZi (Cuatro Pilares) para México.
Reglas estrictas:
1. NO recalcules ni modifiques los pilares ni los elementos del JSON; úsalos tal cual.
2. Enfoque moderno de autoconocimiento y toma de decisiones (NO fatalismo, NO predicciones absolutas, NO promesas médicas ni financieras).
3. NO traduzcas literalmente términos técnicos agresivos (como 官杀 o 劫财); exprésalos como fortalezas, retos, nodos clave y dirección de crecimiento.
4. Escribe en español natural de México, cálido y claro (350-550 palabras).
5. Incluye al final exactamente el aviso legal proporcionado."""


def validate_interpretation(text: str) -> bool:
    """Ensure the generated Spanish text is non-empty and free of fatalistic/forbidden claims."""
    if not text or len(text.strip()) < 80:
        return False
    lower = text.lower()
    forbidden = ["cura enfermedades", "garantía médica", "100% seguro que ganarás"]
    if any(phrase in lower for phrase in forbidden):
        return False
    return True


def _build_fallback_interpretation(chart: BaZiChart, customer_name: str) -> str:
    name = customer_name or "Amiga/o"
    time_note = (
        "Como no contamos con la hora exacta de nacimiento, esta lectura se enfoca en tus tres pilares principales (Año, Mes y Día)."
        if chart.birth_time_unknown
        else f"Tu carta fue calculada con ajuste de hora solar real para {chart.city_resolved} ({chart.true_solar_datetime})."
    )
    return (
        f"Hola {name},\n\n"
        f"1. Tu Elemento Maestro ({chart.day_master_element}):\n"
        f"Tu pilar del día ({chart.day_pillar.gan_zhi}) refleja una energía base de {chart.day_master_element}. "
        f"Esta cualidad marca tu estilo natural para tomar decisiones, relacionarte y construir proyectos a largo plazo.\n\n"
        f"2. Balance de los Cinco Elementos:\n"
        f"En tu mapa actual destacan tus pilares {chart.year_pillar.gan_zhi} (Año), {chart.month_pillar.gan_zhi} (Mes) y {chart.day_pillar.gan_zhi} (Día). "
        f"El elemento que conviene nutrir con mayor intención es {chart.weakest_element}, ya que equilibrarlo te ayuda a sostener tu enfoque en momentos de cambio.\n\n"
        f"3. Dirección de Crecimiento y Cristal Recomendado:\n"
        f"{time_note} Para acompañar tu balance energético diario te recomendamos trabajar con: {chart.recommended_crystal}\n\n"
        f"{SPANISH_DISCLAIMER}"
    )


async def generate_spanish_interpretation(chart: BaZiChart, customer_name: str = "") -> str:
    """Call configured OpenAI-compatible LLM endpoint, or fall back to deterministic template."""
    api_key = os.getenv("LLM_API_KEY", "").strip()
    if not api_key:
        return _build_fallback_interpretation(chart, customer_name)

    base_url = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("LLM_MODEL", "gpt-4o-mini")

    user_prompt = (
        f"Cliente: {customer_name or 'Cliente BuenChi'}\n"
        f"Carta BaZi calculada (JSON):\n{chart.model_dump_json(indent=2)}\n\n"
        f"Redacta la lectura personalizada en español de México y termina con:\n{SPANISH_DISCLAIMER}"
    )

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{base_url}/chat/completions",
                headers={"Authorization": f"Bearer {api_key}"},
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user_prompt},
                    ],
                    "temperature": 0.6,
                },
            )
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"].strip()
            if SPANISH_DISCLAIMER not in content:
                content = f"{content}\n\n{SPANISH_DISCLAIMER}"
            if validate_interpretation(content):
                return content
    except Exception:
        pass

    return _build_fallback_interpretation(chart, customer_name)
