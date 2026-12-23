# Alínea C — Motor de enriquecimento e níveis de força

## Objetivo

Associar os exercícios da wger aos do Strength Level, acrescentar as tabelas
de força e analisar um treino para um género e peso corporal. A classificação
de um atleta é calculada quando existe uma carga de referência.

## 1. Funções

### Implementadas em `fitlib/strength_enrich.py`

| Função | Entrada | Saída | Funcionamento |
|---|---|---|---|
| `normalize_name(name)` | Nome, slug ou equipamento, em texto | String normalizada | Converte para minúsculas, substitui sequências de caracteres fora de `a-z` e `0-9` por espaços e remove espaços das extremidades. |
| `match_exercise(ex, index)` | Exercício wger e índice do Strength Level | Slug ou `None` | Procura correspondências por nome ou slug, consulta aliases quando necessário e resolve empates pelo equipamento. |
| `enrich_exercise(ex, index, standards_cache)` | Exercício wger, índice e dicionário de cache | Dicionário enriquecido | Copia o exercício, procura o slug e acrescenta os standards obtidos da cache ou da alínea B. |
| `select_standards(ex, gender, bodyweight_lb)` | Exercício enriquecido, género e peso corporal em lb | Linha de standards ou `None` | Seleciona a tabela do género e a linha de peso mais próxima dentro do intervalo disponível. |
| `classify_strength(standards, load_lb)` | Linha de standards e carga em lb | Nível, `Below Beginner` ou `None` | Percorre os limites dos cinco níveis e devolve o último nível atingido. |
| `analyse_workout(workout, gender="male", bodyweight_lb=180)` | Exercícios agrupados, género e peso corporal em lb | Dicionário com género, peso e resultados por grupo | Obtém o índice e partilha uma cache de standards; enriquece, seleciona e, quando existe carga, classifica cada exercício. |

### Funções reutilizadas das alíneas A e B

| Função | Entrada | Saída | Papel |
|---|---|---|---|
| `fetch_full_index()` | Sem argumentos | Lista de registos com `slug`, `name`, `equipment` | A2, em `fitlib/strength_index.py`. Fornece o catálogo para a correspondência. |
| `scrape_exercise(slug)` | Slug do Strength Level | Dicionário com `name`, `slug`, `standards_male`, `standards_female`, `records` e `related` | B, em `fitlib/strength_exercise.py`. Consulta a página com sufixo `/lb` e extrai as tabelas. |
| `get_html(slug="")` | Slug facultativo | String HTML | `fitlib/strength_http.py`. Utilizada pela alínea B para obter a página. |
| `get_json(endpoint, params=None)` | Endpoint e parâmetros facultativos | Dados JSON convertidos para Python | `fitlib/strength_http.py`. Utilizada pela A2 para obter o catálogo. |

## 2. Funcionamento e ligação entre as funções

### Correspondência de exercícios

```mermaid
flowchart TD
    inicio["match_exercise"] --> normalizar["normalize_name do nome da wger"]
    normalizar --> vazio{"Nome vazio?"}
    vazio -->|Sim| nenhum["Devolver None"]
    vazio -->|Não| direta["Comparar nome e slug normalizados dos registos com slug"]
    direta --> tem{"Encontrou candidatos?"}
    tem -->|Não| alias["Consultar ALIASES e procurar slug no índice"]
    alias --> achou{"Encontrou candidato?"}
    achou -->|Não| nenhum
    achou -->|Sim| unico
    tem -->|Sim| unico{"Existe um único candidato?"}
    unico -->|Sim| escolhido["Devolver slug do candidato"]
    unico -->|Não| equipamento["normalize_name e EQUIPMENT para ambas as fontes"]
    equipamento --> igual{"Existe equipamento compatível?"}
    igual -->|Sim| primeiro["Devolver primeiro candidato compatível"]
    igual -->|Não| fallback["Devolver primeiro candidato do índice"]
```

`ALIASES` contém nomes alternativos normalizados da wger e os slugs a que
correspondem. É consultado quando a comparação direta não encontra candidatos.

| Chave em ALIASES | Slug |
|---|---|
| `barbell biceps curl` | `barbell-curl` |
| `barbell bench press`, `bench press barbell` | `bench-press` |
| `barbell squat`, `squat barbell` | `squat` |
| `barbell deadlift`, `deadlift barbell` | `deadlift` |

`EQUIPMENT` uniformiza o equipamento. A wger contém uma lista de equipamentos
e o índice do Strength Level apresenta uma categoria de equipamento por registo.

| Chaves em EQUIPMENT | Designação utilizada |
|---|---|
| `barbell` | `barbell` |
| `dumbbell`, `dumbbells` | `dumbbell` |
| `cable`, `cable machine` | `cable` |
| `machine` | `machine` |
| `bodyweight`, `none bodyweight exercise`, `pull up bar` | `bodyweight` |

Quando vários candidatos correspondem ao mesmo nome, `match_exercise()`
procura o primeiro equipamento compatível. Uma designação ausente de
`EQUIPMENT` conserva o seu texto normalizado.

### Enriquecimento e cache

```mermaid
flowchart TD
    inicio["enrich_exercise"] --> copia["Copiar ex e definir coverage = False"]
    copia --> match["match_exercise"]
    match --> existe{"Existe slug?"}
    existe -->|Não| result1["Devolver cópia sem cobertura"]
    existe -->|Sim| cobertura["coverage = True; acrescentar strengthlevel_slug"]
    cobertura --> cache{"Slug em standards_cache?"}
    cache -->|Sim| dados["Recuperar dados da cache"]
    cache -->|Não| scrape["scrape_exercise"]
    scrape --> ok{"Consulta bem-sucedida?"}
    ok -->|Não| erro["Acrescentar strength_error e devolver"]
    ok -->|Sim| guardar["Guardar dados pelo slug"]
    guardar --> dados
    dados --> resultado["Acrescentar standards_male e standards_female e devolver"]
```

A cópia do exercício preserva os campos originais da wger. O dicionário
`standards_cache` guarda o resultado de `scrape_exercise()` pela chave do
slug. Várias ocorrências da mesma correspondência reutilizam os dados durante
a operação. Uma falha de aquisição é registada em `strength_error` e a cache
é preenchida apenas após uma consulta bem-sucedida.

| Campo acrescentado | Quando aparece |
|---|---|
| `coverage` | Sempre. Indica se foi encontrado um slug. |
| `strengthlevel_slug` | Quando existe correspondência. |
| `standards_male`, `standards_female` | Quando os dados da B são obtidos com sucesso. |
| `strength_error` | Quando ocorre `RuntimeError`, `OSError` ou `ValueError` durante a obtenção dos standards. |

### Análise do workout

```mermaid
flowchart TD
    inicio["analyse_workout"] --> validar{"Género inválido ou peso menor ou igual a zero?"}
    validar -->|Sim| erro["Lançar ValueError"]
    validar -->|Não| preparar["fetch_full_index e criar standards_cache"]
    preparar --> grupos{"Restam grupos?"}
    grupos -->|Não| output["Devolver género, peso e workout analisado"]
    grupos -->|Sim| grupo["Criar lista de resultados do grupo"]
    grupo --> itens{"Restam exercícios neste grupo?"}
    itens -->|Não| grupos
    itens -->|Sim| enrich["enrich_exercise"]
    enrich --> select["select_standards"]
    select --> registo["Construir resultado com cobertura, slug, standards e erro quando disponíveis"]
    registo --> carga{"reference_load_lb diferente de None?"}
    carga -->|Sim| classify["classify_strength; acrescentar carga e nível"]
    carga -->|Não| acrescentar["Acrescentar resultado ao grupo"]
    classify --> acrescentar
    acrescentar --> itens
```

`select_standards()` consulta `standards_male` ou `standards_female`.
Calcula as diferenças absolutas entre o peso pretendido e os pesos da tabela.
Em caso de empate conserva a primeira linha encontrada. Devolve `None` se
a lista estiver vazia ou o peso ficar fora do intervalo da tabela.

`LEVELS` define a ordem de comparação utilizada por `classify_strength()`:
Beginner, Novice, Intermediate, Advanced e Elite. A função atualiza o nível
quando a carga é igual ou superior ao limite correspondente. Devolve
`Below Beginner` quando a carga não chega ao primeiro nível e `None`
quando algum limite necessário está indisponível.

## 3. Exemplos de entrada e saída

### Correspondência e enriquecimento

Exercício real da wger, com os campos necessários à correspondência.

```json
{
    "id": 73,
    "name": "Bench Press",
    "equipment": ["Barbell", "Bench"]
}
```

Registo correspondente do catálogo da A2.

```json
{
    "slug": "bench-press",
    "name": "Bench Press",
    "equipment": "Barbell"
}
```

`match_exercise()` devolve `"bench-press"`.
Excerto do resultado real de `enrich_exercise()`, com uma linha de cada
tabela de standards.

```json
{
    "id": 73,
    "name": "Bench Press",
    "equipment": ["Barbell", "Bench"],
    "coverage": true,
    "strengthlevel_slug": "bench-press",
    "standards_male": [
        {
            "bodyweight_lb": 180.0,
            "Beginner": 127.0,
            "Novice": 169.0,
            "Intermediate": 220.0,
            "Advanced": 277.0,
            "Elite": 339.0
        }
    ],
    "standards_female": [
        {
            "bodyweight_lb": 150.0,
            "Beginner": 48.0,
            "Novice": 77.0,
            "Intermediate": 114.0,
            "Advanced": 159.0,
            "Elite": 209.0
        }
    ]
}
```

Exemplo ilustrativo de desempate. Para um exercício com equipamento
`Barbell` e dois candidatos chamados `Shared Lift`, o candidato
`shared-barbell` é escolhido quando aparece depois de `shared-machine`
com equipamento `Machine`.

### Seleção e classificação

| Linhas disponíveis (lb), exemplo ilustrativo | Peso pretendido (lb) | Peso selecionado (lb) |
|---|---:|---:|
| 160, 180, 200 | 180 | 180 |
| 160, 180, 200 | 193 | 200 |
| 160, 180, 200 | 190 | 180 |
| 160, 180, 200 | 99 | `None` |

Com os standards masculinos de Bench Press para 180 lb, as cargas fictícias
100, 169, 200 e 350 lb correspondem, respetivamente, a `Below Beginner`,
`Novice`, `Novice` e `Elite`.

### Análise de um treino

Entrada simplificada de `analyse_workout(workout, "male", 180)`.

```python
workout = {
    "chest": [
        {
            "id": 73,
            "name": "Bench Press",
            "equipment": ["Barbell", "Bench"],
            "reference_load_lb": 169.0
        }
    ]
}
```

Saída com os valores de referência anteriormente obtidos para Bench Press.

```json
{
    "gender": "male",
    "bodyweight_lb": 180,
    "workout": {
        "chest": [
            {
                "id": 73,
                "name": "Bench Press",
                "coverage": true,
                "reference_standards": {
                    "bodyweight_lb": 180.0,
                    "Beginner": 127.0,
                    "Novice": 169.0,
                    "Intermediate": 220.0,
                    "Advanced": 277.0,
                    "Elite": 339.0
                },
                "strengthlevel_slug": "bench-press",
                "reference_load_lb": 169.0,
                "strength_level": "Novice"
            }
        ]
    }
}
```

O resultado conserva os grupos. O peso corporal pretendido aparece no nível
principal e o peso efetivo da linha selecionada em `reference_standards`.
Os campos `reference_load_lb` e `strength_level` são incluídos quando o
exercício contém uma carga de referência.
