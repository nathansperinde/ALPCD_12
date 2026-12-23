# XWorkouts — Dados e operações dos treinos

## Objetivo

Tratar a seleção dos exercícios, a validação e persistência dos treinos
locais e a comunicação com as estruturas de templates da wger.

## 1. Funções

### Implementadas em `fitlib/workouts.py`

| Função | Entrada | Saída | Funcionamento |
|---|---|---|---|
| `exercise_name(exercise)` | Resposta de um exercício da wger com traduções | Nome ou string vazia | Procura primeiro a tradução portuguesa (7) e depois a inglesa (2). |
| `validate_workout(workout)` | Dicionário do treino | O próprio dicionário validado ou `ValueError` | Verifica versão, nomes, sessões, músculos, IDs e séries. |
| `save_workout(workout)` | Treino a guardar | `Path` do JSON criado | Valida o treino, prepara o nome do ficheiro e grava em `WORKOUTS_DIR`, escolhendo um sufixo livre. |
| `load_workout(filename)` | Nome de ficheiro JSON | Dicionário validado | Verifica o caminho, lê o JSON e chama `validate_workout()`. |
| `filtered_exercises(equipment, muscles)` | Listas de objetos de equipamento e músculos selecionados | Lista de dicionários com `id` e `name` | Consulta candidatos por músculo e aceita os que têm os equipamentos necessários disponíveis e um nome português ou inglês. |
| `read_structure(ident, token)` | ID da rotina e token | Dicionário no formato de treino local | Consulta a estrutura privada, percorre dias e exercícios, converte as configurações de séries e recupera nomes e músculos. |
| `current_period(weekly=False)` | Booleano facultativo | Dicionário de datas `start` e `end` | Calcula o início na segunda-feira da semana atual e o fim seis ou 83 dias depois. |
| `create_template(workout, token)` | Treino local e token | Dicionário da rotina criada | Valida o treino, calcula o período e cria a rotina privada, dias, slots, entradas e configurações de séries. |

### Funções reutilizadas

| Função | Papel |
|---|---|
| `api.get_list()` | Consultar o catálogo público de candidatos. |
| `api.get_data()` | Obter os detalhes públicos de cada exercício pelo ID. |
| `api.request(method, endpoint, token, data=None)` | Executar os GET e POST autenticados da estrutura e dos templates. |
| `create_workout()`, `import_workout()`, `template_menu()`, `export_template()` | Funções de `tcli.py` que utilizam as operações do módulo. |

## 2. Funcionamento e ligação entre as funções

### Filtrar exercícios e escolher nomes

```mermaid
flowchart TD
    inicio["filtered_exercises"] --> ids["Extrair IDs de equipamento e músculos"]
    ids --> consulta["api.get_list: exerciseinfo por músculos"]
    consulta --> item{"Restam exercícios candidatos?"}
    item -->|Não| resultado["Devolver candidatos com ID e nome"]
    item -->|Sim| equip{"Equipamento exigido está disponível?"}
    equip -->|Não| item
    equip -->|Sim| name["exercise_name"]
    name --> valido{"Existe nome português ou inglês?"}
    valido -->|Não| item
    valido -->|Sim| guardar["Acrescentar ID e nome"]
    guardar --> item
```

`filtered_exercises()` compara os IDs de todos os equipamentos exigidos
pelo exercício com os IDs disponíveis. `exercise_name()` percorre as
traduções por ordem de preferência e devolve o primeiro nome preenchido.

### Validar e persistir JSON

```mermaid
flowchart TD
    guardar["save_workout"] --> validar1["validate_workout"]
    validar1 --> nome["Criar pasta e preparar nome de ficheiro"]
    nome --> livre{"O caminho já existe?"}
    livre -->|Sim| suffix["Experimentar sufixo numérico"]
    suffix --> livre
    livre -->|Não| write["Abrir em modo x e escrever JSON"]
    write --> path["Devolver Path"]
    load["load_workout"] --> check{"Nome JSON dentro de workouts/?"}
    check -->|Não| erro["Lançar ValueError"]
    check -->|Sim| read["Ler JSON"]
    read --> validar2["validate_workout"]
    validar2 --> workout["Devolver treino"]
```

`WORKOUTS_DIR` identifica a pasta `workouts/` do projeto.
`validate_workout()` verifica os seguintes campos.

| Campo | Validação |
|---|---|
| `version` | Inteiro exatamente igual a 1. |
| `name` do treino | String com 1 a 25 caracteres após remover espaços exteriores. |
| `sessions` | Lista com 1 a 7 sessões. |
| `name` da sessão | String com 1 a 20 caracteres após remover espaços exteriores. |
| `muscles` | Lista de strings. |
| `exercises` | Lista não vazia. |
| `id` do exercício | Inteiro positivo. |
| `name` do exercício | String não vazia. |
| `sets` | Inteiro de 1 a 50. |

`save_workout()` conserva os caracteres de palavra e hífenes do nome,
substitui os restantes por underscores e procura um nome livre, acrescentando
`_2`, `_3` e assim sucessivamente. A gravação em
modo exclusivo `x` preserva os ficheiros anteriores. `load_workout()`
verifica que o nome e o caminho resolvido correspondem a um JSON dentro da
pasta autorizada.

### Ler uma estrutura remota

```mermaid
flowchart TD
    inicio["read_structure"] --> get["api.request GET routine/{id}/structure/"]
    get --> dias["Percorrer dias ativos, slots e entradas"]
    dias --> cfg{"Configuração de séries fixa válida?"}
    cfg -->|Não| erro["Lançar ValueError"]
    cfg -->|Sim| detalhes["api.get_data: exerciseinfo/{id}/"]
    detalhes --> name["exercise_name"]
    name --> existe{"Nome disponível?"}
    existe -->|Não| erro
    existe -->|Sim| session["Construir sessões, exercícios e músculos"]
    session --> validar["validate_workout"]
    validar --> resultado["Devolver treino local"]
```

`read_structure()` ignora os dias de descanso e aceita uma configuração de
séries por entrada, com tipo normal, dia custom, iteração 1, operação `r`
e valor finito inteiro. Os campos `max_set_nr_configs`, `config` e
`requirements` devem estar ausentes ou vazios. Recupera o nome do exercício, transforma o número
de séries em inteiro e reúne os músculos principais e secundários sem repetir
nomes dentro da sessão. A estrutura final também inclui os identificadores
da rotina, do dia e da entrada do slot.

### Criar um template

```mermaid
flowchart TD
    inicio["create_template"] --> validar["validate_workout"]
    validar --> periodo["current_period"]
    periodo --> rotina["api.request POST routine/"]
    rotina --> mais_sessoes{"Restam sessões?"}
    mais_sessoes -->|Não| resultado["Devolver rotina"]
    mais_sessoes -->|Sim| day["POST day/"]
    day --> mais_exercicios{"Restam exercícios da sessão?"}
    mais_exercicios -->|Não| mais_sessoes
    mais_exercicios -->|Sim| slot["POST slot/"]
    slot --> entry["POST slot-entry/"]
    entry --> sets["POST sets-config/"]
    sets --> mais_exercicios
```

`current_period()` devolve a segunda-feira e o domingo da semana atual.
Com `weekly=True`, o fim é calculado 83 dias após a segunda-feira.

`create_template()` cria a rotina com `is_template=True`,
`is_public=False` e `fit_in_week=True`. Cria um dia para cada sessão,
e para cada exercício desse dia cria um slot, a entrada que referencia o
ID do exercício e a configuração fixa de séries. Os campos `order` preservam
a posição das sessões e exercícios. Se falhar uma operação após a criação
da rotina, a função lança `RuntimeError` com o identificador do template incompleto.

## 3. Exemplo de entrada e saída

Treino no formato recebido por `validate_workout()` e `save_workout()`.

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

Se já existir `workouts/Treino_A.json`, `save_workout()` pode devolver o
caminho `workouts/Treino_A_2.json` quando este estiver livre.
`load_workout("Treino_A_2.json")` devolve o dicionário validado.

Na criação do template, `create_template()` utiliza esta sessão e este
exercício para criar um dia, um slot, uma entrada para o ID 73 e uma
configuração fixa de três séries.
