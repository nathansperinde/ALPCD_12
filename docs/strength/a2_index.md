# Alínea A — Índice de exercícios do Strength Level

## Objetivo

Implementar uma função que permite obter um índice dos exercícios disponibilizados pelo website **Strength Level**, identificando o slug, o nome e o equipamento associado a cada exercício.

Adicionalmente, foi desenvolvida uma segunda abordagem que permite obter o catálogo completo de exercícios, incluindo aqueles que não estão presentes no índice estático da página.

## 1. Metodologia

A ideia inicial foi desenvolver o algoritmo a partir da estrutura HTML da página de strength standards, utilizando Beautiful Soup para localizar e extrair a informação dos exercícios.

Durante a análise do website, verificou-se a existência de duas formas de disponibilização dos exercícios:

- **Índice estático** — exercícios presentes na estrutura HTML da página, organizados por equipamento.
- **Catálogo dinâmico** — exercícios carregados através de pedidos adicionais realizados pelo website.

Consequentemente, foram desenvolvidas duas abordagens:

- **A1** — extração do índice estático através de Beautiful Soup.
- **A2** — obtenção do catálogo completo através do endpoint utilizado pelo website.

Ambas as abordagens devolvem os dados com a mesma estrutura, permitindo a sua reutilização pelas restantes alíneas do trabalho.

## 2. Análise dos dados

Antes da implementação das funções, foi realizada uma análise da estrutura da página e dos dados disponibilizados pelo website:

1. Identificação da secção HTML responsável pelo índice estático de exercícios.
2. Identificação dos títulos correspondentes aos equipamentos e das listas de exercícios.
3. Análise das hiperligações para identificar um padrão comum nos slugs.
4. Análise dos pedidos realizados pelo website durante o carregamento do catálogo dinâmico.
5. Identificação dos atributos e parâmetros necessários para obter o catálogo completo.

Durante esta análise, verificou-se que o índice estático disponibilizava 64 exercícios, enquanto o catálogo dinâmico disponibilizava 290.

A diferença entre os dois resultados está relacionada com a forma como os dados são disponibilizados pelo website.

## 3. Funcionamento do algoritmo — A1

```mermaid
flowchart TD
    A([Executar scrape_index]) --> B[Obter HTML com get_html]
    B --> C[Interpretar HTML com Beautiful Soup]
    C --> D{Secção e conteúdo encontrados?}
    D -->|Não| E([Lançar exceção])
    D -->|Sim| F[Percorrer elementos do conteúdo]
    F --> G{Tipo de elemento?}
    G -->|h3| H[Identificar equipamento]
    G -->|ul| I[Obter hiperligações dos exercícios]
    G -->|Outro| N{Existem mais elementos?}
    H --> N
    I --> J{Hiperligação corresponde ao regex?}
    J -->|Não| M{Existem mais hiperligações?}
    J -->|Sim| K[Extrair slug e nome]
    K --> L{Slug já registado?}
    L -->|Sim| M
    L -->|Não| O[Registar exercício e equipamento]
    O --> M
    M -->|Sim| J
    M -->|Não| N
    N -->|Sim| F
    N -->|Não| P{Foram encontrados exercícios?}
    P -->|Não| E
    P -->|Sim| Q[Apresentar totais]
    Q --> R([Devolver lista de exercícios])
```

O algoritmo utiliza a biblioteca Beautiful Soup para interpretar a estrutura HTML da página.

A extração é realizada através da identificação dos seguintes elementos:

| Elemento | Informação |
|---|---|
| `div` com ID `exerciseSelectorNoJs` | Secção do índice estático |
| `div` com classe `content` | Conteúdo da secção |
| `h3` | Nome do equipamento |
| `ul` | Lista de exercícios |
| `a` | Nome e hiperligação do exercício |

Os elementos são percorridos pela ordem em que aparecem no HTML. Sempre que é identificado um título `h3`, o equipamento atual é atualizado e posteriormente associado aos exercícios da respetiva lista.

O método `get_text(" ", strip=True)` permite obter o conteúdo textual dos elementos, removendo espaços desnecessários nas extremidades.

### Extração do slug

Para identificar as hiperligações correspondentes aos exercícios, é utilizada a seguinte expressão regular:

```python
EXERCISE_PATTERN = re.compile(
    r"/strength-standards/([a-z0-9]+(?:-[a-z0-9]+)*)/?"
)
```

O padrão permite identificar hiperligações que começam por `/strength-standards/`, seguidas de um identificador constituído por letras minúsculas, números e hífenes.

O método `fullmatch()` verifica se a hiperligação corresponde integralmente ao padrão definido.

O slug é extraído através de `group(1)`, que corresponde ao conteúdo do primeiro grupo de captura da expressão regular.

Por exemplo:

| Hiperligação | Slug |
|---|---|
| `/strength-standards/bench-press` | `bench-press` |
| `/strength-standards/squat` | `squat` |
| `/strength-standards/dumbbell-curl` | `dumbbell-curl` |

As hiperligações que não correspondem ao padrão são ignoradas.

## 4. Funcionamento do algoritmo — A2

```mermaid
flowchart TD
    A([Executar fetch_full_index]) --> B[Definir parâmetros iniciais]
    B --> C[Realizar pedido JSON com limit=1]
    C --> D[Obter total através de meta.count]
    D --> E{Número de registos inferior ao total?}
    E -->|Sim| F[Atualizar limit com o total]
    F --> G[Realizar novo pedido JSON]
    G --> H[Atualizar total disponibilizado]
    E -->|Não| I[Percorrer exercícios]
    H --> I
    I --> J[Extrair slug, nome e equipamento]
    J --> K{Slug existente e já registado?}
    K -->|Sim| M{Existem mais exercícios?}
    K -->|Não| L[Registar exercício]
    L --> M
    M -->|Sim| I
    M -->|Não| N[Apresentar totais]
    N --> O{Total extraído diferente do disponibilizado?}
    O -->|Sim| P[Apresentar aviso]
    O -->|Não| Q([Devolver lista de exercícios])
    P --> Q
```

Ao contrário da primeira abordagem, o catálogo completo é obtido a partir dos dados JSON disponibilizados pelo endpoint `/api/exercises`.

O pedido inicial utiliza os seguintes parâmetros:

| Parâmetro | Valor inicial | Finalidade |
|---|---|---|
| `limit` | `1` | Obter o total de exercícios sem solicitar inicialmente todo o catálogo |
| `exercise.fields` | `category,name_url` | Solicitar os atributos necessários à identificação do exercício |
| `standard` | `true` | Consultar exercícios associados aos strength standards |

A resposta disponibiliza o número total de exercícios através de `meta.count`.

Caso o número de exercícios recebidos seja inferior ao total indicado, o parâmetro `limit` é atualizado e é realizado um segundo pedido.

Desta forma, não é necessário definir previamente uma quantidade fixa de exercícios, permitindo que a função se adapte às alterações do catálogo.

### Normalização dos dados

Os atributos recebidos na resposta JSON são convertidos para a mesma estrutura utilizada na primeira abordagem.

| Atributo original | Atributo final |
|---|---|
| `name_url` | `slug` |
| `name` | `name` |
| `category` | `equipment` |

O atributo `category` corresponde à categoria de equipamento utilizada pelo Strength Level, não devendo ser confundido com as categorias de exercícios disponibilizadas pela API wger.

## 5. Validação e tratamento dos dados

Ambas as abordagens utilizam um conjunto `seen` para identificar exercícios duplicados através dos respetivos slugs.

Os atributos de texto indisponíveis são representados por `None`, evitando a exclusão de exercícios apenas por apresentarem informação incompleta.

**Regras:**

- Exercícios com slugs repetidos são ignorados.
- Exercícios com atributos indisponíveis são contabilizados como incompletos.
- Na abordagem A1, a hiperligação deve corresponder ao padrão definido para que o exercício seja considerado.
- Na abordagem A2, são preservados os exercícios sem slug, embora estes não possam ser utilizados diretamente para consultar uma página individual.
- Caso o número de exercícios extraídos seja diferente do total disponibilizado ou identificado, é apresentado um aviso.

As funções apresentam os totais de exercícios encontrados, extraídos e incompletos, devolvendo a lista de resultados obtida.

## 6. Comparação dos resultados

Durante a validação das duas abordagens, foram obtidos os seguintes resultados:

| Equipamento | A1 — Índice estático | A2 — Catálogo completo |
|---|---:|---:|
| Barbell | 27 | 106 |
| Bodyweight | 11 | 63 |
| Dumbbell | 12 | 61 |
| Machine | 11 | 28 |
| Cable | 3 | 32 |
| **Total** | **64** | **290** |

A comparação dos slugs permitiu verificar que os 64 exercícios identificados na primeira abordagem estavam presentes no catálogo completo.

A segunda abordagem permitiu, assim, obter 226 exercícios adicionais.

Apesar de utilizarem fontes de dados distintas, ambas as funções devolvem uma lista de dicionários com a mesma estrutura.

## 7. Exemplos de utilização

A partir da pasta principal do repositório, executar:

```bash
uv run python
```

**Obtenção do índice estático:**

```python
from fitlib.strength_index import scrape_index
from fitlib.exercises import print_json

exercises_a1 = scrape_index()

print_json(exercises_a1[:5])
```

**Obtenção do catálogo completo:**

```python
from fitlib.strength_index import fetch_full_index

exercises_a2 = fetch_full_index()

print_json(exercises_a2[:5])
```

Em ambos os casos, a função devolve uma lista de exercícios.

Exemplo de um exercício apresentado em JSON:

```json
{
    "slug": "bench-press",
    "name": "Bench Press",
    "equipment": "Barbell"
}
```

## Funções e ficheiros

As funções `_parse_index()`, `scrape_index()` e `fetch_full_index()` encontram-se em [strength_index.py](../../fitlib/strength_index.py).

| Função | Responsabilidade |
|---|---|
| `_parse_index()` | Interpretar o HTML e extrair os exercícios |
| `scrape_index()` | Obter o HTML e executar a extração do índice estático |
| `fetch_full_index()` | Obter e normalizar os dados do catálogo completo |
| `get_html()` | Realizar o pedido HTTP para obtenção do HTML |
| `get_json()` | Realizar o pedido HTTP para obtenção dos dados JSON |

A comunicação com o website é realizada através do módulo partilhado [strength_http.py](../../fitlib/strength_http.py), evitando a duplicação de código.

Ver [README_STRENGTH_HTTP.md](../shared/README_STRENGTH_HTTP.md).

## Verificação

Para além da verificação dos totais apresentados pelas funções, foi realizada uma comparação entre os slugs obtidos pelas duas abordagens.

```python
slugs_a1 = set()
slugs_a2 = set()

for exercise in exercises_a1:
    if exercise["slug"]:
        slugs_a1.add(exercise["slug"])

for exercise in exercises_a2:
    if exercise["slug"]:
        slugs_a2.add(exercise["slug"])

print("Exercícios comuns:", len(slugs_a1 & slugs_a2))
print("Exercícios adicionais:", len(slugs_a2 - slugs_a1))
print("A1 contida em A2:", slugs_a1.issubset(slugs_a2))
```

Resultados obtidos durante a validação:

```text
Exercícios comuns: 64
Exercícios adicionais: 226
A1 contida em A2: True
```

## Limitações

A primeira abordagem encontra-se limitada aos exercícios presentes no índice estático da página e depende da sua estrutura HTML.

A segunda abordagem depende da disponibilidade do endpoint utilizado pelo catálogo dinâmico e da estrutura dos dados JSON.

Embora o endpoint permita solicitar todos os exercícios através de um único limite, não existe garantia de que o website mantenha este comportamento no futuro.

O número de exercícios disponibilizados não é fixo, podendo variar de acordo com as atualizações realizadas pelo Strength Level.