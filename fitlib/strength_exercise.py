"""Alínea B: extrair os standards de carga de uma página do Strength Level."""

import re
from urllib.parse import urlsplit

from bs4 import BeautifulSoup

from .strength_http import get_html


# [BASE] EXPRESSÕES REGULARES E COLUNAS

SLUG_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
LINK_PATTERN = re.compile(
    r"/strength-standards/([a-z0-9]+(?:-[a-z0-9]+)*)(?:/lb)?/?"
)

FIELDS = [
    "bodyweight_lb", "Beginner", "Novice", "Intermediate", "Advanced", "Elite"
]


def _to_number(text: str) -> float | None:
    """Converter uma carga em lb para float; devolver None se não for numérica."""
    text = text.strip().replace("−", "-")
    match = re.fullmatch(r"([+-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)\s*(?:lbs?)?", text, re.I)
    if match is None:
        return None
    return float(match.group(1).replace(",", ""))


def _parse_table(table) -> list[dict]:
    """Converter as linhas de uma tabela por peso corporal em dicionários."""
    results = []

    for row in table.find_all("tr"):
        cells = row.find_all("td")
        if not cells:
            continue  # Ignorar o cabeçalho, composto por th.
        if len(cells) != len(FIELDS):
            raise RuntimeError("Linha de standards com número inesperado de colunas.")

        values = [_to_number(cell.get_text(" ", strip=True)) for cell in cells]
        if values[0] is None:
            raise RuntimeError("Peso corporal inválido na tabela de standards.")
        results.append(dict(zip(FIELDS, values)))

    return results


def _parse_standards(soup: BeautifulSoup) -> dict:
    """Encontrar as tabelas por peso corporal e separá-las por género."""
    standards = {"male": [], "female": []}
    gender = None
    section = ""

    for element in soup.find_all(["h2", "h3", "table"]):
        if element.name == "h2":
            text = element.get_text(" ", strip=True)
            match = re.match(r"^(Male|Female)\s+.+\bStandards\b", text, re.I)
            if match:
                gender = match.group(1).lower()
                section = ""

        elif element.name == "h3":
            section = element.get_text(" ", strip=True)

        elif element.name == "table" and gender:
            # Nos exercícios de peso corporal existem também tabelas de reps.
            if not re.fullmatch(r"By Weight and Age|1RM Weight(?:\s*\(lb\))?", section, re.I):
                continue

            row = element.find("tr")
            if row is None:
                continue

            headers = []
            for th in row.find_all("th"):
                abbr = th.find("abbr")
                title = abbr.get("title") if abbr else None
                headers.append(title or th.get_text(" ", strip=True))

            # Distinguir a tabela por peso corporal da tabela por idade.
            if headers != ["Bodyweight", *FIELDS[1:]]:
                continue

            if standards[gender]:
                raise RuntimeError(f"Mais de uma tabela de carga para {gender}.")
            standards[gender] = _parse_table(element)

    if not standards["male"] or not standards["female"]:
        raise RuntimeError("Não foram encontradas ambas as tabelas de carga em lb.")

    return standards


def _parse_records(soup: BeautifulSoup) -> dict:
    """Extrair recordes explicitamente identificados; None se não disponíveis."""
    records = {"male": None, "female": None}
    labels = {"male": "male", "men": "male", "female": "female", "women": "female"}
    sex = r"male|female|men|women"
    number = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
    record_level = None

    for tag in soup.find_all(["h2", "h3", "h4", "p", "tr", "li"]):
        text = tag.get_text(" ", strip=True)
        has_record = bool(re.search(r"\bworld records?\b", text, re.I))

        # Se houver uma secção de recordes, considerar também o seu conteúdo.
        if tag.name in ("h2", "h3", "h4"):
            level = int(tag.name[1])
            if has_record:
                record_level = level
            elif record_level is not None and level <= record_level:
                record_level = None

        if not has_record and record_level is None:
            continue

        # Exemplos de formatos: "739 lb (male)" ou "739 lb for men".
        after = list(re.finditer(rf"({number})\s*lbs?\s*(?:\(\s*|for\s+)({sex})\b", text, re.I))
        if after:
            for match in after:
                records[labels[match.group(2).lower()]] = _to_number(match.group(1))
            continue

        # Exemplo de formato: "Male world record: 739 lb".
        before = rf"\b({sex})\b(?:(?!\b(?:{sex})\b)[^\d.;]){{0,80}}?({number})\s*lbs?\b"
        for match in re.finditer(before, text, re.I):
            records[labels[match.group(1).lower()]] = _to_number(match.group(2))

    return records


def _parse_related(soup: BeautifulSoup, slug: str) -> list[str]:
    """Extrair slugs de Related Exercises, ou de More Exercises se não existir."""
    links = []
    heading = next((h for h in soup.find_all(["h2", "h3", "h4"])
                    if h.get_text(" ", strip=True).lower() == "related exercises"), None)

    if heading is not None:
        # Limitar a pesquisa à secção de exercícios relacionados.
        for element in heading.find_all_next(["a", heading.name]):
            if element.name == heading.name:
                break
            if element.get("href"):
                links.append(element)
    else:
        section = soup.find(id="exerciseSelectorContainer")
        if section is not None:
            links = section.find_all("a", href=True)

    results = []
    seen = {slug}  # Não incluir o exercício consultado nem duplicados.

    for link in links:
        url = urlsplit(link["href"])
        if url.netloc and url.netloc.lower() != "strengthlevel.com":
            continue
        match = LINK_PATTERN.fullmatch(url.path)
        if match and match.group(1) not in seen:
            related_slug = match.group(1)
            results.append(related_slug)
            seen.add(related_slug)

    return results


def _parse_exercise(html: str, slug: str) -> dict:
    """Interpretar o HTML e construir o dicionário especificado na alínea B."""
    soup = BeautifulSoup(html, "html.parser")
    title = soup.find("h1")
    if title is None:
        raise RuntimeError("Título do exercício não encontrado.")

    name = title.get_text(" ", strip=True)
    if re.search(r"\(kg\)\s*$", name, re.I):
        raise RuntimeError("A página devolvida está em kg em vez de lb.")
    name = re.sub(r"\s+(?:Strength\s+)?Standards(?:\s*\(lb\))?\s*$", "", name, flags=re.I)

    standards = _parse_standards(soup)

    return {
        "name": name,
        "slug": slug,
        "standards_male": standards["male"],
        "standards_female": standards["female"],
        "records": _parse_records(soup),
        "related": _parse_related(soup, slug)
    }


# [B] FUNÇÃO PRINCIPAL

def scrape_exercise(slug: str) -> dict:
    """Consultar um exercício pelo slug e devolver os standards de carga em lb."""
    if SLUG_PATTERN.fullmatch(slug) is None:
        raise ValueError(f"Slug inválido: {slug!r}")

    # O sufixo /lb fixa a unidade, sem alterar a função get_html da alínea A.
    html = get_html(f"{slug}/lb")
    return _parse_exercise(html, slug)


#if __name__ == "__main__":
    #ex = scrape_exercise("bench-press")
    #print(ex)