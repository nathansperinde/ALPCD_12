import time

import requests


# [BASE] CONFIGURAÇÃO

BASE_URL = "https://strengthlevel.com"

HEADERS = {
    "User-Agent": "ALPCD-Grupo12/0.1"
}


# [HTTP] PEDIDOS

def _request(endpoint: str, accept: str, params: dict | None = None) -> requests.Response:
    url = f"{BASE_URL}/{endpoint.lstrip('/')}"

    headers = {
        "User-Agent": HEADERS["User-Agent"],
        "Accept": accept
    }

    time.sleep(1)

    response = requests.get(
        url,
        headers=headers,
        params=params,
        timeout=15
    )

    response.raise_for_status()

    return response


# [HTTP] HTML

def get_html(slug: str = "") -> str:
    endpoint = "strength-standards"

    if slug:
        endpoint += f"/{slug}"

    response = _request(endpoint, "text/html")

    return response.text


# [HTTP] JSON

def get_json(endpoint: str, params: dict | None = None) -> dict:
    response = _request(
        endpoint,
        "application/json",
        params
    )

    return response.json()