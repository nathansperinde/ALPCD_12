# XTcli — Lógica e navegação do terminal

> **Código:** `tcli.py` · **Entrada:** `main()` · **Interface:** perguntas e menus

## Funcionamento

### Responsabilidades e leitura dos guias

O TCLI gere sessões, consultas de exercícios, treinos locais e templates privados.
O menu de exercícios reutiliza as funções da FITCLI; a interface por comandos
continua disponível em `fitcli.py`. As consultas não recebem token, embora a
navegação atual apresente esse menu depois do login.

| Guia | Parte que explica em detalhe |
|---|---|
| Este documento | Arranque, menus, entrada partilhada e POST de autenticação |
| [Login](xt2_auth_login.md) | Credenciais, renovação, verificação e keyring |
| [Criação de contas](xt3_auth_registration.md) | Registo e confirmação da sessão |
| [Treinos no terminal](xt4_workout_menus.md) | Perguntas, importação, apresentação e exportação |
| [Workouts](xt5_workout_operations.md) | Validação, JSON, filtros e operações de templates |

### Arranque e ligação à conta

```mermaid
flowchart TD
start(["Executar tcli.py"]) --> prepare["Criar pasta local e apresentar cabeçalho"]
    prepare --> restore["Tentar renovar a última sessão do keyring"]
    restore --> token{"Há access token?"}
    token -->|Sim| menu["Entrar no menu autenticado: bloco B"]
    token -->|Não| connect["Perguntar por login ou criação de conta"]
    connect --> verified{"Foi obtido um token?"}
    verified -->|Sim| menu
    verified -->|Não| finish(["Terminar o TCLI"])
    classDef action fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef stop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class prepare,restore,connect action
    class menu ok
    class finish stop
```

Sem autenticação, o código mostra uma mensagem e termina: não abre um menu
alternativo nem executa consultas públicas automaticamente.

### Ação no menu autenticado

```mermaid
flowchart TD
menu(["Menu da conta"]) --> action{"Escolha do utilizador"}
    action -->|Exercícios FITCLI| queries["Abrir menu público de consultas"]
    queries --> menu
    action -->|Criar ou importar| local["Obter treino local"]
    local --> export["Oferecer ações de exportação"]
    export --> menu
    action -->|Ver templates| templates["Consultar e apresentar templates privados"]
    templates --> menu
    action -->|Terminar, trocar ou sair| result["Devolver a ação a main: bloco C"]
    classDef action fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef stop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class local,export,templates action
    class result ok
```

### Saída e troca de conta

```mermaid
flowchart TD
result(["Receber ação do menu"]) --> clear["Limpar access token em memória"]
    clear --> action{"Qual foi a ação?"}
    action -->|Terminar sessão| message["Informar que o login automático fica guardado"]
    message --> connect["Voltar ao fluxo de ligação"]
    action -->|Trocar de conta| connect
    action -->|Sair ou cancelar| finish(["Terminar"])
    classDef action fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef stop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class clear,message action
    class connect ok
    class finish stop
```

> **Terminar sessão não apaga o keyring.** `main()` limpa a sessão em memória,
> mas a próxima execução pode autenticar automaticamente a última conta guardada.

### Falha de uma operação

```mermaid
flowchart TD
operation(["Operação em curso"]) --> error{"O que aconteceu?"}
    error -->|Erro de dados, rede ou ficheiro| show["Apresentar mensagem e inspecionar a causa"]
    show --> expired{"HTTP 403 com token_not_valid?"}
    expired -->|Sim| login["Sair do menu para voltar ao login"]
    expired -->|Não| menu["Voltar ao menu"]
    error -->|Ctrl+C ou fim da entrada| cancel["Informar cancelamento"]
    cancel --> menu
    classDef action fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef stop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class show,cancel action
    class menu ok
    class login stop
```

O código não repete POSTs depois de um erro. Nem todo HTTP 403 significa sessão
expirada: o retorno ao login depende também do código `token_not_valid`.

### Base partilhada

| Função | Entrada | Resultado |
|---|---|---|
| `post_data` | URL e dicionário JSON | Objeto de resposta ou RuntimeError |
| `text` | Pergunta e comprimento máximo | Texto limpo ou cancelamento |
| `number` | Pergunta e máximo | Inteiro de 1 até ao máximo |
| `choose` | Pergunta e lista de objetos | Objeto, lista de objetos ou retorno/cancelamento |

Autenticação e operações privadas não usam a cache pública. Os catálogos e detalhes
públicos dos treinos usam `disk`, conforme [cache](../shared/cache.md).

### Menu de exercícios: reutilizar as alíneas

```mermaid
flowchart TD
    start(["Exercícios FITCLI"]) --> choice{"Foi escolhida uma consulta?"}
    choice -->|Não ou Voltar| finish(["Regressar ao menu da conta"])
    choice -->|Sim| input["Pedir os argumentos com text e number"]
    input --> call["Chamar exercises ou extras"]
    call --> display["Mostrar nomes portugueses e resultado JSON"]
    display --> finish
```

| Opção | Função reutilizada |
|---|---|
| Recentes | `exercises.top_exercises` |
| Pesquisar músculo/categoria | `exercises.search_exercises` |
| Pesquisar por texto | `extras.find_exercises` |
| Classificar exercício | `exercises.exercise_type` |
| Comparar exercícios | `extras.compare_exercises` |
| Frequência de equipamento | `exercises.equipment_frequency` |
| Plano por esforço | `exercises.build_workout` |

O menu usa os parâmetros básicos das funções. Pesquisa profunda, descrição,
refresh, exportação CSV e os extras difficulty/ingredient continuam disponíveis
na CLI normal.
Os nomes são traduzidos depois da seleção/classificação, preservando as regras
inglesas das alíneas. Falhas de tradução mantêm o nome anterior.

## Exemplo de entrada, processamento e saída

- **Entrada:** Iniciar `uv run python tcli.py` sem sessão guardada e escolher Fazer login.
- **Processamento:** Recolher credenciais, verificar o token e abrir o menu; ao escolher Exercícios FITCLI, encaminhar a consulta para a função correspondente.
- **Saída:** Menu autenticado e resultado da consulta. Ao escolher Voltar, regressar ao menu da conta.

Voltar ao [README](../../README.md).
