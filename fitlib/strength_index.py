import re

from bs4 import BeautifulSoup

from .strength_http import get_html, get_json


# [BASE] EXPRESSÕES REGULARES

EXERCISE_PATTERN = re.compile(
    r"/strength-standards/([a-z0-9]+(?:-[a-z0-9]+)*)/?"
)


# [SUPORTE A1] PROCESSAMENTO DO HTML

def _parse_index(html: str) -> list[dict[str, str | None]]:
    """Extrair os exercícios agrupados por equipamento."""

    soup = BeautifulSoup(html, "html.parser")

    section = soup.find("div", id="exerciseSelectorNoJs")

    if section is None:
        raise RuntimeError("Secção de exercícios não encontrada.")

    content = section.find("div", class_="content")

    if content is None:
        raise RuntimeError("Conteúdo da secção não encontrado.")

    results = []
    seen = set()
    equipment = None

    total = 0
    incomplete = 0

    elements = content.find_all()

    for element in elements:

        if element.name == "h3":
            equipment = element.get_text(" ", strip=True) or None

        elif element.name == "ul":

            links = element.find_all("a", href=True)

            for link in links:

                href = link.get("href", "")
                match = EXERCISE_PATTERN.fullmatch(href)

                if match is None:
                    continue

                total += 1

                slug = match.group(1)
                name = link.get_text(" ", strip=True) or None

                if slug in seen:
                    continue

                if name is None or equipment is None:
                    incomplete += 1

                results.append({
                    "slug": slug,
                    "name": name,
                    "equipment": equipment
                })

                seen.add(slug)

    if not results:
        raise RuntimeError("Nenhum exercício encontrado.")

    print(f"Total disponibilizado no HTML: {total}")
    print(f"Total extraído: {len(results)}")
    print(f"Exercícios incompletos: {incomplete}")

    if len(results) != total:
        print("Aviso: alguns registos foram ignorados.")

    return results


# [A1] ÍNDICE ESTÁTICO

def scrape_index() -> list[dict[str, str | None]]:
    html = get_html()

    return _parse_index(html)


# [A2] CATÁLOGO COMPLETO

def fetch_full_index() -> list[dict[str, str | None]]:
    params = {
        "limit": 1,
        "exercise.fields": "category,name_url",
        "standard": "true"
    }

    data = get_json("api/exercises", params)
    total = data["meta"]["count"]

    if len(data["data"]) < total:

        params["limit"] = total

        data = get_json("api/exercises", params)

        total = data["meta"]["count"]

    results = []
    seen = set()
    incomplete = 0

    exercises = data["data"]

    for exercise in exercises:

        slug = exercise.get("name_url") or None
        name = exercise.get("name") or None
        equipment = exercise.get("category") or None

        if slug and slug in seen:
            continue

        if slug is None or name is None or equipment is None:
            incomplete += 1

        results.append({
            "slug": slug,
            "name": name,
            "equipment": equipment
        })

        if slug:
            seen.add(slug)

    print(f"Total disponibilizado: {total}")
    print(f"Total extraído: {len(results)}")
    print(f"Exercícios incompletos: {incomplete}")

    if len(results) != total:
        print("Aviso: o catálogo obtido está incompleto.")

    return results