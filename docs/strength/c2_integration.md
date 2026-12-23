# Alínea C — Integração com FITCLI e TCLI

## Objetivo

Disponibilizar o enriquecimento e a análise dos níveis de força através das
interfaces existentes. O FITCLI utiliza IDs de exercícios e treinos em CSV.
O TCLI utiliza treinos locais organizados por sessões.

## 1. Funções

### Implementadas em `fitlib/exercises.py`

| Função | Entrada | Saída | Funcionamento |
|---|---|---|---|
| `get_exercise(exercise_id)` | ID da wger | Dicionário normalizado do exercício | Chama `api.get_data()` com `exerciseinfo/{id}/` e utiliza `_format()` para selecionar a tradução inglesa. Lança `ValueError` quando falta o nome inglês. |
| `read_workout_csv(path)` | Caminho de um CSV com `target`, `id` e carga facultativa | Dicionário de grupos com listas de IDs e cargas | Valida as colunas, os alvos e os IDs positivos; converte a carga para `float` quando preenchida e agrupa por alvo. Um CSV sem exercícios origina `ValueError`. |
| `resolve_workout_exercises(workout)` | Grupos de exercícios identificados por ID | Dicionário agrupado de exercícios normalizados | Recupera cada ID com `get_exercise()`, guarda-o em `fetched` e copia-o para cada ocorrência, incluindo a carga facultativa. |

### Implementadas em `fitcli.py`

| Função | Entrada | Saída | Funcionamento |
|---|---|---|---|
| `enrich_exercise(exercise_id)` | ID inteiro positivo da wger | JSON do exercício enriquecido, impresso no terminal | Obtém o exercício, o índice e uma cache vazia; chama `strength_enrich.enrich_exercise()`. |
| `analyse_workout(workout_path, gender="male", bodyweight_lb=180)` | Caminho do CSV, género e peso corporal em lb | JSON com a análise por grupo | Valida os argumentos, chama `read_workout_csv()` e `resolve_workout_exercises()), e entrega os dados a `strength_enrich.analyse_workout()`. |

### Implementadas ou adaptadas em `tcli.py`

| Função | Entrada | Saída | Funcionamento |
|---|---|---|---|
| `workout_actions(workout, token)` | Treino local e token da sessão | `None` | Apresenta as opções de exportação, análise de força e retorno; encaminha a escolha para a função correspondente. |
| `analyse_local_workout(workout)` | Treino local com sessões | `None`, com resultados impressos por sessão | Pede género e peso corporal, organiza os IDs por sessão, chama `resolve_workout_exercises()` e o motor de análise. |

### Funções reutilizadas

| Função | Papel |
|---|---|
| `api.get_data(endpoint, params=None, refresh=False, *, cache_mode="disk")` | Obtém os detalhes públicos da wger através da cache existente. |
| `_format(exercise)` | Devolve `id`, `name`, `category`, `equipment`, `muscles`, `muscles_secondary` e `description`. |
| `build_workout()`, `write_workout_csv()` | Geram o plano original do FITCLI e exportam o CSV. |
| `create_workout()`, `import_workout()` | Devolvem os treinos locais ao menu do TCLI. |
| `run_action()`, `print_json()` | Executam a operação do FITCLI, tratam erros e apresentam o JSON. |
| `strength_index.fetch_full_index()`, `strength_exercise.scrape_exercise()` | Fornecem o índice e as tabelas de standards. |
| `strength_enrich.enrich_exercise()`, `strength_enrich.analyse_workout()` | Executam o motor comum da alínea C. |

## 2. Funcionamento e ligação entre as funções

### Preparar as estruturas de treino

| Aspeto | FITCLI | TCLI |
|---|---|---|
| Origem | CSV criado pelo comando `workout` | JSON de treino local |
| Agrupamento | Coluna `target` | Lista `sessions` |
| Registo original | `target`, `id`, `name`, `category`, `equipment`, `type` | `id`, `name`, `sets` |
| Preparação | `read_workout_csv()` | `analyse_local_workout()` agrupa os IDs por sessão |
| Carga de referência | Coluna facultativa `reference_load_lb` | Análise por género e peso corporal |
| Recuperação de detalhes | `resolve_workout_exercises()` | `resolve_workout_exercises()` |

No TCLI, a chave de cada grupo combina a posição e o nome da sessão, como
`Sessão 1 — Peito`. Isto permite manter sessões distintas com o mesmo nome.
Em ambos os fluxos, o resultado da preparação contém os grupos originais e
os exercícios normalizados.

### Fluxo do FITCLI

```mermaid
flowchart TD
    inicio["Comando FITCLI"] --> escolha{"Qual comando?"}
    escolha -->|enrich-exercise| id["Validar ID; get_exercise"]
    id --> indice["fetch_full_index e standards_cache"]
    indice --> enrich["strength_enrich.enrich_exercise"]
    escolha -->|analyse-workout| validar["Validar caminho, género e peso"]
    validar --> ler["read_workout_csv"]
    ler --> resolver["resolve_workout_exercises"]
    resolver --> analyse["strength_enrich.analyse_workout"]
    enrich --> resultado["run_action e print_json"]
    analyse --> resultado
    resultado --> stdout["JSON em stdout"]
```

Os dois comandos executam as operações dentro de `redirect_stdout(sys.stderr)`.
Assim, as mensagens informativas do índice seguem para stderr e `run_action()`
apresenta o resultado JSON em stdout.

### Fluxo do TCLI

```mermaid
flowchart TD
    menu["authenticated_menu"] --> criar["create_workout"]
    menu --> importar["import_workout"]
    criar --> actions["workout_actions"]
    importar --> actions
    actions --> escolha{"Opção selecionada"}
    escolha -->|Exportar| exportar["export_template"]
    escolha -->|Voltar| fim["Regressar ao menu"]
    escolha -->|Analisar níveis de força| analisar["analyse_local_workout"]
    analisar --> perfil["Selecionar género e introduzir peso corporal"]
    perfil --> agrupar["Construir grupos por sessão numerada"]
    agrupar --> resolver["resolve_workout_exercises"]
    resolver --> motor["strength_enrich.analyse_workout"]
    motor --> mostrar["Apresentar resultados por sessão"]
    mostrar --> fim
    exportar --> fim
```

`analyse_local_workout()` repete a pergunta do peso se o valor introduzido
não for numérico e positivo. Para cada exercício, apresenta o nome, o peso da
linha de standards e os cinco níveis. A apresentação utiliza o valor de
`reference_standards` devolvido pelo motor.

### Motor comum

```mermaid
flowchart TD
    csv["FITCLI: CSV"] --> leitura["read_workout_csv"]
    json["TCLI: JSON"] --> sessao["Agrupar IDs por sessão"]
    leitura --> resolver["resolve_workout_exercises"]
    sessao --> resolver
    resolver -.-> wger["get_exercise"]
    wger --> cache["api.get_data e cache pública"]
    resolver --> motor
    individual["FITCLI: ID individual"] --> obter["Preparar exercício, índice e cache"]
    obter -.-> wger
    obter --> enrich
    subgraph comum["strength_enrich.py"]
        motor["analyse_workout"] -.->|Para cada exercício| enrich["enrich_exercise"]
        motor -.-> select["select_standards"]
        motor -.->|Com carga| classify["classify_strength"]
    end
    motor --> resultados["Análise agrupada"]
    resultados -->|FITCLI| jsonout["JSON"]
    resultados -->|TCLI| terminal["Terminal por sessão"]
    enrich -->|Enriquecimento individual| isolado["JSON enriquecido"]
```

`api.get_data()` reutiliza respostas públicas válidas durante 14 dias.
`fetched` evita recuperar o mesmo ID várias vezes na preparação, e
`standards_cache` reutiliza os standards pelo slug durante a análise.

Os exercícios são copiados durante a preparação, e o motor constrói um novo
resultado. O CSV é aberto para leitura e o treino local JSON é adaptado em
memória, preservando os dados originais.

## 3. Exemplos de entrada e saída

### FITCLI

| Comando | Argumentos e opções |
|---|---|
| `enrich-exercise` | ID inteiro positivo obrigatório. |
| `analyse-workout` | Caminho CSV obrigatório. `--gender` aceita `male` ou `female` e tem valor predefinido `male`. `--bodyweight-lb` recebe o peso em libras, predefinido 180. |

```bash
uv run python fitcli.py enrich-exercise 73
uv run python fitcli.py workout chest,back any 3 --csv treino.csv
uv run python fitcli.py analyse-workout treino.csv
uv run python fitcli.py analyse-workout treino.csv --gender female --bodyweight-lb 150
```

Exemplo de CSV de demonstração com uma carga fictícia de referência.

```csv
target,id,reference_load_lb
chest,73,169
```

`read_workout_csv()` devolve o seguinte dicionário, que é entregue a
`resolve_workout_exercises()`.

```python
{"chest": [{"id": 73, "reference_load_lb": 169.0}]}
```

A análise com os standards masculinos de Bench Press para 180 lb devolve,
entre os campos do resultado, `"coverage": true`, `"strengthlevel_slug":
"bench-press"` e `"strength_level": "Novice"`.

### TCLI

Exemplo de treino local.

```json
{
    "version": 1,
    "name": "Treino A",
    "sessions": [
        {
            "name": "Peito",
            "muscles": ["Chest"],
            "exercises": [
                {"id": 73, "name": "Bench Press", "sets": 3}
            ]
        }
    ]
}
```

Selecionar «Analisar níveis de força» em `workout_actions()`, escolher
`male` e aceitar o peso predefinido de 180 lb.

```text
Treino A — male, 180 lb

Sessão 1 — Peito
  Bench Press
    Peso corporal de referência: 180 lb
    Beginner: 127 lb
    Novice: 169 lb
    Intermediate: 220 lb
    Advanced: 277 lb
    Elite: 339 lb
```

Os valores do exemplo correspondem aos standards obtidos para Bench Press.
Quando a análise não encontra uma linha de standards, a identificação do
resultado é feita através de `coverage`, `strength_error` e
`reference_standards`. O TCLI apresenta a mensagem correspondente.
