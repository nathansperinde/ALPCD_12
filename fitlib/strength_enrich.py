
import re

from .strength_exercise import scrape_exercise
from .strength_index import fetch_full_index


# [BASE] CONFIGURAÇÃO

LEVELS = (
    "Beginner",
    "Novice",
    "Intermediate",
    "Advanced",
    "Elite"
)

ALIASES = {
    "barbell biceps curl": "barbell-curl",
    "barbell bench press": "bench-press",
    "bench press barbell": "bench-press",
    "barbell squat": "squat",
    "squat barbell": "squat",
    "barbell deadlift": "deadlift",
    "deadlift barbell": "deadlift",
}

EQUIPMENT = {
    "barbell": "barbell",
    "dumbbell": "dumbbell",
    "dumbbells": "dumbbell",
    "cable": "cable",
    "cable machine": "cable",
    "machine": "machine",
    "bodyweight": "bodyweight",
    "none bodyweight exercise": "bodyweight",
    "pull up bar": "bodyweight",
}


# [C] NORMALIZAÇÃO

def normalize_name(name):
    """Normaliza nomes para comparação."""
    return re.sub(r"[^a-z0-9]+", " ", name.lower()).strip()


# [C] CORRESPONDÊNCIA
def match_exercise(ex, index):
    """Encontra o slug correspondente no Strength Level."""
    name = normalize_name(ex.get("name") or "")

    if not name:
        return None

    matches = []

    for item in index:
        slug = item.get("slug")

        if not slug:
            continue

        index_name = normalize_name(item.get("name") or "")

        if name == index_name or name == normalize_name(slug):
            matches.append(item)

    if not matches:
        alias = ALIASES.get(name)

        for item in index:
            if alias and item.get("slug") == alias:
                matches.append(item)

    if not matches:
        return None

    if len(matches) == 1:
        return matches[0]["slug"]

    equipment = []

    for item in ex.get("equipment") or []:
        if item:
            equipment_name = normalize_name(item)
            equipment.append(
                EQUIPMENT.get(equipment_name, equipment_name)
            )

    for item in matches:
        equipment_name = normalize_name(item.get("equipment") or "")
        index_equipment = EQUIPMENT.get(equipment_name, equipment_name)

        if index_equipment in equipment:
            return item["slug"]

    return matches[0]["slug"]


# [C] ENRIQUECIMENTO

def enrich_exercise(ex, index, standards_cache):
    """Enriquece um exercício da wger com os standards."""
    result = ex.copy()
    result["coverage"] = False

    slug = match_exercise(ex, index)

    if slug is None:
        return result

    result["coverage"] = True
    result["strengthlevel_slug"] = slug

    try:
        if slug not in standards_cache:
            standards_cache[slug] = scrape_exercise(slug)

        data = standards_cache[slug]

    except (RuntimeError, OSError, ValueError) as error:
        result["strength_error"] = str(error)
        return result

    result["standards_male"] = data["standards_male"]
    result["standards_female"] = data["standards_female"]

    return result


# [C] SELEÇÃO DOS STANDARDS

def select_standards(ex, gender, bodyweight_lb):
    """Seleciona os standards para o peso corporal mais próximo."""
    rows = ex.get(f"standards_{gender}") or []

    if not rows:
        return None

    weights = [row["bodyweight_lb"] for row in rows]

    if bodyweight_lb < min(weights) or bodyweight_lb > max(weights):
        return None

    closest = rows[0]

    for row in rows:
        distance = abs(row["bodyweight_lb"] - bodyweight_lb)

        closest_distance = abs(
            closest["bodyweight_lb"] - bodyweight_lb
        )

        if distance < closest_distance:
            closest = row

    return closest


# [C] CLASSIFICAÇÃO

def classify_strength(standards, load_lb):
    """Classifica a força quando existe uma carga de referência."""
    if not standards:
        return None

    result = "Below Beginner"

    for level in LEVELS:
        limit = standards.get(level)

        if limit is None:
            return None

        if load_lb >= limit:
            result = level

    return result


# [C] ANÁLISE DO WORKOUT

def analyse_workout(workout, gender="male", bodyweight_lb=180):
    """Analisa as cargas de referência de um treino."""
    if gender not in ("male", "female"):
        raise ValueError("Género inválido.")

    if bodyweight_lb <= 0:
        raise ValueError("Peso corporal inválido.")

    index = fetch_full_index()
    standards_cache = {}
    output = {}

    for target, items in workout.items():
        output[target] = []

        for ex in items:
            enriched = enrich_exercise(
                ex, index, standards_cache
            )

            standards = select_standards(
                enriched, gender, bodyweight_lb
            )

            result = {
                "id": ex.get("id"),
                "name": ex["name"],
                "coverage": enriched["coverage"],
                "reference_standards": standards
            }

            if enriched["coverage"]:
                result["strengthlevel_slug"] = enriched["strengthlevel_slug"]

            if "strength_error" in enriched:
                result["strength_error"] = enriched["strength_error"]

            load_lb = ex.get("reference_load_lb")

            if load_lb is not None:
                result["reference_load_lb"] = load_lb

                result["strength_level"] = classify_strength(
                    standards, load_lb
                )

            output[target].append(result)

    return {
        "gender": gender,
        "bodyweight_lb": bodyweight_lb,
        "workout": output
    }
