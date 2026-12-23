# XTCLI — Menus dos treinos e templates

## Objetivo

Permitir a criação, importação e apresentação de treinos locais, a análise
dos níveis de força e a exportação ou consulta de templates da conta wger.

## 1. Funções

### Implementadas em `tcli.py`

| Função | Entrada | Saída | Funcionamento |
|---|---|---|---|
| `create_workout()` | Nome, sessões, equipamento, músculos, exercícios e séries escolhidos no terminal | Dicionário do treino | Constrói a estrutura local e chama `show_workout()` e `workouts.save_workout()`. |
| `import_workout()` | Ficheiro JSON escolhido no terminal | Dicionário do treino ou `None` | Lista os ficheiros em `workouts/`, chama `workouts.load_workout()` e apresenta o treino. |
| `show_workout(workout)` | Dicionário do treino | `None`, com informação apresentada | Percorre as sessões e exercícios, tenta atualizar os nomes e apresenta séries e músculos. |
| `workout_actions(workout, token)` | Treino local e token | `None` | Apresenta «Exportar como template», «Analisar níveis de força» e «Voltar» e chama a função adequada. |
| `analyse_local_workout(workout)` | Treino local, género e peso introduzidos no terminal | `None`, com análise impressa | Organiza os IDs por sessão, recupera os exercícios e executa o motor de força da alínea C do TP2. |
| `export_template(workout, token)` | Treino e token da conta | Dicionário do template ou `None` | Consulta os templates pelo nome e permite reutilizar um existente ou confirmar a criação de um novo. |
| `template_menu(token)` | Token da conta | `None`, com templates apresentados | Obtém os templates privados e chama `workouts.read_structure()` e `show_workout()` para cada um. |

### Funções reutilizadas

| Função | Papel |
|---|---|
| `text()`, `number()`, `choose()` | Validar as respostas e construir as seleções interativas. |
| `api.get_list()`, `api.get_data()` | Consultar catálogos, templates e detalhes de exercícios. |
| `workouts.filtered_exercises()` | Obter candidatos segundo os músculos e equipamento selecionados. |
| `workouts.exercise_name()` | Selecionar o nome português ou inglês. |
| `workouts.save_workout()`, `workouts.load_workout()` | Guardar e importar o JSON local. |
| `workouts.create_template()`, `workouts.read_structure()` | Criar templates e converter a estrutura remota para o formato de treino. |
| `exercises.resolve_workout_exercises()`, `strength_enrich.analyse_workout()` | Preparar os exercícios e executar a análise de força comum ao FITCLI. |

## 2. Funcionamento e ligação entre as funções

### Criar ou importar um treino

```mermaid
flowchart TD
    menu["authenticated_menu"] --> escolha{"Origem do treino"}
    escolha -->|Criar| create["create_workout"]
    create --> dados["text e number: nome e número de sessões"]
    dados --> cats["api.get_list: equipamento e músculos"]
    cats --> session["text e choose: nome e seleções da sessão"]
    session --> filter["workouts.filtered_exercises"]
    filter --> choose["choose: selecionar exercícios"]
    choose --> sets["number: pedir séries para cada exercício"]
    sets --> mais{"Restam sessões?"}
    mais -->|Sim| session
    mais -->|Não| show["show_workout"]
    show --> save["workouts.save_workout"]
    save --> actions["workout_actions"]
    escolha -->|Importar| importw["import_workout"]
    importw --> pick["choose: listar e selecionar JSON"]
    pick --> load["workouts.load_workout"]
    load --> show2["show_workout"]
    show2 --> actions
```

`create_workout()` recolhe entre uma e sete sessões. Para cada sessão,
pede pelo menos um músculo e um exercício e um número de séries de 1 a 50 por
exercício. Guarda no treino o ID, nome e número de séries. Os catálogos de
equipamento e músculos são consultados no início da criação.

`import_workout()` seleciona um ficheiro local e utiliza
`workouts.load_workout()` para obter o treino validado. Se o utilizador
voltar ou não escolher um ficheiro, devolve `None`.

`show_workout()` apresenta os nomes, músculos e séries. Para cada exercício,
chama `api.get_data()` e `workouts.exercise_name()`. Se a atualização
falhar, utiliza o nome guardado.

### Menu de ações e análise de força

```mermaid
flowchart TD
    menu["workout_actions"] --> escolha{"Opção selecionada"}
    escolha -->|Voltar| fim["Regressar ao menu autenticado"]
    escolha -->|Analisar níveis de força| analyse["analyse_local_workout"]
    analyse --> genero["Selecionar male ou female"]
    genero -->|Selecionado| peso["Introduzir peso corporal, predefinido 180 lb"]
    genero -->|Cancelar| cancel["KeyboardInterrupt tratado pelo authenticated_menu"]
    peso -->|Cancelar| cancel
    cancel --> fim
    peso -->|Introduzido| valido{"Peso numérico e positivo?"}
    valido -->|Não| peso
    valido -->|Sim| grupos["Construir grupos de IDs por sessão numerada"]
    grupos --> resolve["exercises.resolve_workout_exercises"]
    resolve --> motor["strength_enrich.analyse_workout"]
    motor --> show["Apresentar nome, peso de referência e standards"]
    show --> fim
    escolha -->|Exportar como template| exportar["export_template"]
    exportar --> lista["api.get_list: templates/"]
    lista --> igual{"Existe nome igual e confirmou reutilizar?"}
    igual -->|Sim| reutilizar["Devolver template existente"]
    igual -->|Não| confirmar{"Confirmou criar novo template?"}
    confirmar -->|Sim| create["workouts.create_template"]
    confirmar -->|Não| fim
    create --> fim
    reutilizar --> fim
```

A numeração das sessões mantém os grupos distintos quando têm o mesmo nome.
`analyse_local_workout()` cria a estrutura temporária de análise e apresenta
os cinco standards disponíveis. Quando o motor devolve falta de cobertura,
erro de scraping ou ausência de standards para o peso escolhido, é apresentada
a mensagem correspondente.

A análise utiliza os dados públicos dos exercícios e conserva o JSON local.
`export_template()` utiliza o token para consultar ou criar templates privados.

### Consultar templates exportados

```mermaid
flowchart TD
    inicio["template_menu"] --> lista["api.get_list: templates/ com token"]
    lista --> mais{"Restam templates?"}
    mais -->|Não| fim["Regressar ao menu"]
    mais -->|Sim| read["workouts.read_structure"]
    read --> valido{"Estrutura válida?"}
    valido -->|Sim| show["show_workout"]
    valido -->|Não| erro["Apresentar incompatibilidade"]
    show --> mais
    erro --> mais
```

## 3. Exemplo de entrada e saída

Exemplo de escolhas para `create_workout()`: Treino A, uma sessão Peito,
músculo Chest, exercício Bench Press (ID 73) e três séries.

Estrutura simplificada do treino produzido, omitindo a seleção de equipamento.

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

Após guardar ou importar o treino, `workout_actions()` apresenta

```text
O que deseja fazer?

  Exportar como template
  Analisar níveis de força
  Voltar
```

Ao escolher análise, género masculino e peso de 180 lb, o motor apresenta
os standards de Bench Press dentro do grupo `Sessão 1 — Peito`.
