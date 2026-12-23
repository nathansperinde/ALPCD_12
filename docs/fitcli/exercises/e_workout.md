# Alínea E — Plano local por alvo e esforço

## Objetivo

Criar um plano de treino agrupado por músculo ou categoria, com até N exercícios
do esforço pretendido por alvo. A seleção reutiliza a pesquisa e a classificação
de exercícios do TP1.

## 1. Funções

### Implementadas em `fitlib/exercises.py`

| Função | Entrada | Saída | Funcionamento |
|---|---|---|---|
| `build_workout(targets, effort, limit)` | Alvos separados por vírgula, esforço e limite por alvo | Dicionário com listas de exercícios por alvo | Valida os parâmetros, separa os alvos e chama `search_by_category()` para cada alvo distinto. |
| `search_by_category(muscle, category, n)` | Alvo, esforço e quantidade pretendida | Lista de até N exercícios normalizados com o campo `type` | Pesquisa candidatos, classifica os IDs novos e aumenta o limite de pesquisa quando necessário. |
| `_csv_value(value)` | Valor de um campo do exercício | Valor original ou string JSON | Converte listas e dicionários em texto JSON para serem escritos numa célula do CSV. |
| `write_workout_csv(workout, path)` | Plano agrupado e caminho do ficheiro | `None`, com CSV escrito | Utiliza `CSV_FIELDS` e escreve uma linha por exercício e alvo, aplicando `_csv_value()`. |

### Integração e funções reutilizadas

| Função | Ficheiro | Papel |
|---|---|---|
| `workout(targets, effort, n, csv_path=None)` | `fitcli.py` | Valida os argumentos, chama `build_workout()` e apresenta JSON ou exporta o CSV. |
| `search_exercises(target, limit, refresh=False)` | `fitlib/exercises.py` | Pesquisa exercícios por músculo ou categoria (alínea B). |
| `exercise_type(exercise_id)` | `fitlib/exercises.py` | Classifica o esforço de cada exercício pelo ID (alínea C do TP1). |
| `run_action()`, `print_json()` | `fitcli.py`, `fitlib/exercises.py` | Executam a operação e apresentam o resultado. |
| `exercise_menu()` | `tcli.py` | A opção «Plano por esforço» recolhe os três parâmetros e chama `build_workout()`. `show_exercises()` apresenta o plano em JSON. |

Os valores de esforço aceites são `compound`, `isolated` e `any`.
O valor `any` aceita todas as classificações obtidas, incluindo `cardio`
e `other`.

## 2. Funcionamento e ligação entre as funções

### Preparar o plano por alvo

```mermaid
flowchart TD
    entrada["Alvos, esforço e N"] --> build["build_workout"]
    build --> validar{"Parâmetros válidos?"}
    validar -->|Não| erro["Lançar ValueError"]
    validar -->|Sim| alvos["Separar alvos por vírgula e limpar espaços"]
    alvos --> mais{"Resta um alvo ainda não tratado?"}
    mais -->|Não| plano["Devolver plano agrupado"]
    mais -->|Sim| pesquisar["search_by_category com limite N"]
    pesquisar --> guardar["Guardar lista sob a chave do alvo"]
    guardar --> mais
```

O limite é aplicado individualmente a cada alvo. Os alvos repetidos com o mesmo
texto são tratados uma vez. Um exercício pode aparecer em diferentes grupos.

### Reunir os exercícios do esforço pretendido

```mermaid
flowchart TD
    inicio["search_by_category"] --> limite["limite_pesquisa = N"]
    limite --> pesquisa["search_exercises com limite_pesquisa"]
    pesquisa --> items{"Restam candidatos?"}
    items -->|Sim| novo{"ID ainda não verificado?"}
    novo -->|Não| items
    novo -->|Sim| tipo["exercise_type e guardar em verificados"]
    tipo --> aceite{"Esforço corresponde ou é any?"}
    aceite -->|Não| items
    aceite -->|Sim| add["Copiar exercício e acrescentar type"]
    add --> completo{"Reuniu N exercícios?"}
    completo -->|Sim| resultado["Devolver resultado"]
    completo -->|Não| items
    items -->|Não| esgotado{"Vieram menos candidatos que o limite?"}
    esgotado -->|Sim| resultado
    esgotado -->|Não| aumentar["Aumentar limite_pesquisa em N"]
    aumentar --> pesquisa
```

O dicionário temporário `verificados` guarda a classificação de cada ID
consultado, mesmo quando o exercício é rejeitado. Quando o catálogo de
candidatos se esgota, é devolvida a lista já reunida.

### Apresentar ou exportar o plano

```mermaid
flowchart TD
    plano["Resultado de build_workout"] --> cli{"FITCLI recebeu --csv?"}
    cli -->|Não| json["run_action e print_json"]
    cli -->|Sim| csv["write_workout_csv"]
    csv --> linhas["_csv_value para campos de cada linha"]
    linhas --> ficheiro["Escrever CSV e apresentar total de registos"]
```

O CSV contém as colunas `target`, `id`, `name`, `category`, `equipment`
e `type`. Cada linha corresponde a um par alvo/exercício. A exportação utiliza
o modo de escrita `w`, que cria ou substitui o ficheiro indicado.

## 3. Exemplo de entrada e saída

### Ampliação da pesquisa

Para N = 2 e esforço `compound`, considere os seguintes candidatos simulados.

| Pesquisa | Candidatos | Decisão |
|---|---|---|
| Limite 2 | ID 1 isolated, ID 2 compound | Aceitar ID 2 e aumentar o limite. |
| Limite 4 | IDs 1, 2, 3 e 4 | Ignorar IDs 1 e 2 já verificados; aceitar ID 3 se for compound e terminar. |

### Execução no FITCLI

```bash
uv run python fitcli.py workout chest,back any 3
uv run python fitcli.py workout chest,back any 3 --csv treino.csv
```

Exemplo simplificado da estrutura de um plano. Cada exercício contém também os
restantes campos normalizados da wger.

```json
{
    "chest": [
        {
            "id": 73,
            "name": "Bench Press",
            "category": "Chest",
            "equipment": ["Barbell", "Bench"],
            "type": "compound"
        }
    ]
}
```

A linha correspondente no CSV tem a seguinte estrutura.

```csv
target,id,name,category,equipment,type
chest,73,Bench Press,Chest,"[""Barbell"", ""Bench""]",compound
```
