# Strength Level — Pedidos HTTP

## Objetivo

Centralizar os pedidos HTTP realizados ao website **Strength Level**, disponibilizando funções comuns para a obtenção de páginas HTML e dados em formato JSON.

## 1. Metodologia

Foi desenvolvido um módulo responsável pela
comunicação com a fonte de dados externa.

Durante a análise do website Strength Level, verificou-se
que os dados necessários à implementação do trabalho são
disponibilizados em dois formatos distintos:

- **HTML** — utilizado na estrutura das páginas do website,
  incluindo o índice estático e as páginas individuais
  dos exercícios.
- **JSON** — utilizado pelo endpoint responsável pelo
  carregamento dinâmico do catálogo completo de exercícios.

Esta diferença motivou a implementação de duas funções:

- `get_html()` — destinada à obtenção de páginas HTML,
  permitindo o posterior processamento através de
  Beautiful Soup.
- `get_json()` — destinada à obtenção de dados estruturados
  em formato JSON, permitindo a sua conversão direta
  numa estrutura de dados Python.

Apesar de devolverem formatos distintos, ambas as funções
partilham o mesmo processo de comunicação com o website.

Por este motivo, foi desenvolvida a função interna
`_request()`, responsável pela construção da URL,
configuração dos cabeçalhos, realização dos pedidos HTTP
e verificação do estado da resposta.

Esta abordagem permite separar a comunicação HTTP do
processamento dos dados, evitando a duplicação de código
e facilitando a reutilização das funções pelas restantes
alíneas do trabalho.

## 2. Configuração dos pedidos

Os pedidos são realizados através da biblioteca `requests`, utilizando as seguintes configurações:

| Configuração | Valor | Finalidade |
|---|---|---|
| `BASE_URL` | `https://strengthlevel.com` | Definir o endereço base do website |
| `User-Agent` | `ALPCD-Grupo12/0.1` | Identificar a aplicação responsável pelo pedido |
| `Accept` | `text/html` ou `application/json` | Indicar o formato de resposta pretendido |
| `timeout` | 15 segundos | Limitar o tempo de espera por uma resposta |
| `time.sleep(1)` | 1 segundo | Introduzir um intervalo antes de cada pedido |

## 3. Funcionamento do algoritmo

```mermaid
flowchart TD
    A([Receber pedido]) --> B{Formato pretendido?}
    B -->|HTML| C[get_html]
    B -->|JSON| D[get_json]
    C --> E[Construir endpoint da página]
    D --> F[Receber endpoint e parâmetros]
    E --> G[Executar _request]
    F --> G
    G --> H[Construir URL e cabeçalhos]
    H --> I[Aguardar 1 segundo]
    I --> J[Realizar pedido HTTP GET]
    J --> K{Resposta HTTP válida?}
    K -->|Não| L([Lançar exceção])
    K -->|Sim| M{Formato pretendido?}
    M -->|HTML| N[Obter response.text]
    M -->|JSON| O[Obter response.json]
    N --> P([Devolver HTML])
    O --> Q([Devolver dados Python])
```

O algoritmo utiliza uma única função para realizar os pedidos HTTP, independentemente do formato pretendido.

A distinção entre HTML e JSON é realizada pelas funções `get_html()` e `get_json()`, responsáveis por devolver os dados no formato adequado.

O método `raise_for_status()` permite identificar respostas HTTP com códigos de erro, evitando que estas sejam utilizadas nas etapas seguintes do processamento.

## 4. Funções implementadas

| Função | Responsabilidade |
|---|---|
| `_request()` | Construir e realizar os pedidos HTTP |
| `get_html()` | Obter o conteúdo HTML de uma página |
| `get_json()` | Obter e converter uma resposta JSON |

### Obtenção de HTML

A função `get_html()` permite obter tanto a página principal dos strength standards como a página individual de um exercício.

O funcionamento depende do parâmetro `slug`:

- **Sem slug** — consulta a página principal dos strength standards.
- **Com slug** — consulta a página correspondente ao exercício.

A função devolve o conteúdo HTML através de `response.text`.

### Obtenção de JSON

A função `get_json()` recebe o endpoint pretendido e, opcionalmente, os parâmetros do pedido.

A resposta é convertida numa estrutura de dados Python através de `response.json()`, permitindo a utilização direta dos dados nas restantes funções do trabalho.

## 5. Exemplos de utilização

**Obtenção do índice de exercícios:**

```python
from fitlib.strength_http import get_html

html = get_html()
```

**Obtenção da página de um exercício:**

```python
html = get_html("bench-press")
```

Neste caso, é consultada a página:

`https://strengthlevel.com/strength-standards/bench-press`

**Obtenção de dados JSON:**

```python
from fitlib.strength_http import get_json

params = {
    "limit": 1,
    "exercise.fields": "category,name_url",
    "standard": "true"
}

data = get_json("api/exercises", params)
```

Neste caso, é consultado o endpoint responsável pelo catálogo dinâmico de exercícios.

## Funções e ficheiros

As funções `_request()`, `get_html()` e `get_json()` encontram-se em [strength_http.py](../../fitlib/strength_http.py).

O módulo é independente das funções responsáveis pela extração e pelo processamento dos dados, podendo ser reutilizado pelas diferentes alíneas.

## Verificação

Validar a obtenção de HTML e JSON através do interpretador Python:

```bash
uv run python
```

```python
from fitlib.strength_http import get_html, get_json

html = get_html()
print(type(html))

data = get_json("api/exercises", {"limit": 1})
print(type(data))
```

A primeira função deverá devolver uma string (`str`) e a segunda um dicionário (`dict`), considerando o endpoint utilizado neste exemplo.
