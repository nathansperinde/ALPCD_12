# XTCLI — Lógica e navegação do terminal

## Objetivo

Gerir o arranque do TCLI, a sessão autenticada, as perguntas partilhadas e os
menus que encaminham as operações para as funções do projeto.

## 1. Funções

### Implementadas em `tcli.py`

| Função | Entrada | Saída | Funcionamento |
|---|---|---|---|
| `main()` | Sem argumentos | `None` | Cria a pasta de treinos, tenta restaurar a última sessão, estabelece ligação à conta e executa o menu autenticado. |
| `authenticated_menu(token)` | Access token | Ação escolhida ou `None` | Mantém o menu da conta, encaminha as consultas e os treinos e trata os erros e cancelamentos das operações. |
| `text(prompt, maximum=1000)` | Pergunta e comprimento máximo | String sem espaços nas extremidades | Repete a pergunta até obter texto com 1 a `maximum` caracteres. |
| `number(prompt, maximum)` | Pergunta e valor máximo | Inteiro entre 1 e `maximum` | Converte a resposta para inteiro e repete a pergunta se for inválida. |
| `choose(prompt, items, multiple=False, selected=False)` | Pergunta, lista de dicionários e opções de seleção | Dicionário, lista de dicionários, `False` ou `None` | Constrói escolhas com nome e ID, utilizando seleção simples ou múltipla. |
| `exercise_menu()` | Escolhas e argumentos introduzidos no terminal | `None` | Encaminha cada opção de exercício para a função de `exercises` ou `extras` correspondente. |
| `show_exercises(result)` | Resultado de uma consulta | `None`, com JSON apresentado | Percorre os exercícios, tenta obter o nome português e utiliza `print_json()`. |
| `post_data(url, dados)` | URL e dicionário de dados | Dicionário da resposta HTTP | Executa o POST de autenticação com os cabeçalhos e timeout de 15 segundos; chama `raise_for_status()` e interpreta o JSON. |

`text()`, `number()` e a seleção múltipla de `choose()` lançam
`KeyboardInterrupt` quando a resposta é cancelada. Na seleção simples,
`choose()` inclui a opção «Voltar» com valor `False`. Uma lista de opções
vazia devolve `[]` para seleção múltipla ou `None` para seleção simples.
A função `post_data()` converte falhas HTTP, de rede e de JSON em
`RuntimeError`, conservando a exceção original como causa.

### Funções reutilizadas

| Função | Papel |
|---|---|
| `refresh_login()`, `connection_questionary()` | Obter um access token para `main()`. |
| `create_workout()`, `import_workout()`, `workout_actions()` | Preparar o treino e disponibilizar as suas ações. |
| `template_menu()` | Consultar os templates da conta. |
| `api.get_data()`, `workouts.exercise_name()` | Recuperar detalhes públicos e nomes dos exercícios. |
| `exercises.print_json()` | Apresentar os resultados de `show_exercises()`. |

## 2. Funcionamento e ligação entre as funções

### Arranque e sessão

```mermaid
flowchart TD
    inicio["main"] --> preparar["Criar workouts/ e apresentar cabeçalho"]
    preparar --> keyring["Ler last_username do keyring"]
    keyring --> refresh["refresh_login"]
    refresh --> token{"Existe access token?"}
    token -->|Não| connect["connection_questionary"]
    connect --> recebeu{"Recebeu access token?"}
    recebeu -->|Não| fim["Apresentar mensagem e terminar"]
    recebeu -->|Sim| menu["authenticated_menu"]
    token -->|Sim| menu
    menu --> limpar["Limpar access token em memória"]
    limpar --> acao{"Ação devolvida"}
    acao -->|Terminar sessão| mensagem["Apresentar mensagem de sessão terminada"]
    mensagem --> connect
    acao -->|Trocar de conta| connect
    acao -->|Sair ou cancelar| fim
```

Uma falha na restauração da sessão é apresentada no terminal e o fluxo
prossegue para a ligação. Quando o utilizador termina a sessão, o access token
é removido da memória e os dados guardados no keyring são mantidos.

### Menu autenticado

```mermaid
flowchart TD
    menu["authenticated_menu"] --> escolha{"Escolha do utilizador"}
    escolha -->|Exercícios FITCLI| exercicios["exercise_menu"]
    escolha -->|Criar treino| criar["create_workout"]
    escolha -->|Importar treino local| importar["import_workout"]
    criar --> treino{"Foi obtido um treino?"}
    importar --> treino
    treino -->|Sim| actions["workout_actions"]
    treino -->|Não| menu
    escolha -->|Ver templates exportados| templates["template_menu"]
    exercicios --> menu
    actions --> menu
    templates --> menu
    escolha -->|Terminar sessão, trocar de conta, sair ou cancelar| result["Devolver ação a main"]
```

`authenticated_menu()` apresenta erros `RuntimeError`, `ValueError` e
`OSError` e regressa ao menu. Se a causa da falha for HTTP 403 com o código
`token_not_valid`, devolve «Trocar de conta» a `main()`. Ctrl+C ou fim da
entrada durante uma operação apresenta «Operação cancelada.».

### Menu de exercícios

```mermaid
flowchart TD
    menu["exercise_menu"] --> escolha["Selecionar consulta"]
    escolha --> entrada["Pedir argumentos com text, number ou select"]
    entrada --> consulta["Chamar exercises ou extras"]
    consulta --> show["show_exercises"]
    show --> update["api.get_data e exercise_name para os registos com ID e nome"]
    update --> json["exercises.print_json"]
```

| Opção de exercise_menu | Função chamada | Argumentos pedidos |
|---|---|---|
| Recentes | `exercises.top_exercises()` | Quantidade |
| Pesquisar músculo/categoria | `exercises.search_exercises()` | Alvo e quantidade |
| Pesquisar por texto | `extras.find_exercises()` | Texto e quantidade |
| Classificar exercício | `exercises.exercise_type()` | ID |
| Comparar exercícios | `extras.compare_exercises()` | IDs separados por vírgulas |
| Frequência de equipamento | `exercises.equipment_frequency()` | Categoria |
| Plano por esforço | `exercises.build_workout()` | Alvos, esforço e quantidade por alvo |

`show_exercises()` atualiza os nomes nos dicionários recebidos quando
existem ID e nome. Caso a consulta dos detalhes falhe, conserva o nome
anterior. As regras de pesquisa e classificação são aplicadas antes
desta apresentação.

## 3. Exemplo de entrada e saída

```bash
uv run python tcli.py
```

Depois da ligação a uma conta, o menu autenticado encaminha a escolha
«Exercícios FITCLI» para `exercise_menu()`.

Ao escolher «Classificar exercício» e introduzir o ID 73,
`number()` devolve o inteiro 73, `exercise_type(73)` obtém a classificação
do exercício e `show_exercises()` apresenta o resultado em JSON.

```json
"compound"
```
