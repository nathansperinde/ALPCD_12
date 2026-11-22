# XTcli — Menus dos treinos e templates

> **Código da interação:** `tcli.py` · **Dados e operações:** `fitlib/workouts.py`

## Funcionamento

### Separação de responsabilidades

| No TCLI | No módulo workouts |
|---|---|
| Perguntar e apresentar opções | Validar o formato do treino |
| Escolher equipamentos, músculos e exercícios | Filtrar candidatos e escolher nomes portugueses |
| Perguntar séries | Guardar e carregar JSON |
| Confirmar exportação | Executar a criação de templates privados |
| Mostrar nomes, sessões e séries | Converter estruturas remotas para formato local |

O código de dados está explicado em [operações dos treinos](xt5_workout_operations.md). Este fluxo não
é o comando `fitcli.py workout`: o plano da alínea E tem um [guia próprio](../fitcli/exercises/e_workout.md).

### Criar um treino local

```mermaid
flowchart TD
start(["Criar treino"]) --> base["Pedir nome e número de sessões; consultar catálogos"]
    base --> session["Pedir nome da sessão, equipamento e músculos"]
    session --> muscles{"Há músculos selecionados?"}
    muscles -->|Não| invalid["Erro: treino não guardado"]
    muscles -->|Sim| select["Filtrar candidatos e selecionar exercícios"]
    select --> entries{"Há exercícios selecionados?"}
    entries -->|Não| invalid
    entries -->|Sim| sets["Pedir séries e acrescentar a sessão"]
    sets --> more{"Restam sessões?"}
    more -->|Sim| session
    more -->|Não| save["Apresentar, guardar JSON e devolver treino"]
    classDef action fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef stop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class base,session,select,sets action
    class save ok
    class invalid stop
```

A criação consulta os catálogos uma vez antes do ciclo das sessões. Exercícios
aparecem em português, com inglês como alternativa; nomes de músculos não são
traduzidos automaticamente para português.

### Importar e apresentar

```mermaid
flowchart TD
start(["Importar treino"]) --> list["Listar JSON de workouts/"]
    list --> choice{"Foi escolhido um ficheiro?"}
    choice -->|Não| finish(["Voltar sem treino"])
    choice -->|Sim| load["Validar caminho, ler JSON e validar treino"]
    load --> show["Apresentar nomes, sessões e séries"]
    show --> result["Devolver treino para o menu de ações"]
    classDef action fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef stop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class list,load,show action
    class result ok
    class finish stop
```

A apresentação tenta atualizar o nome do exercício a partir dos detalhes públicos.
Se não houver tradução ou ocorrer RuntimeError de HTTP/JSON, conserva o nome
já guardado. Importar não regrava nem duplica o JSON.

### Escolher exportar

```mermaid
flowchart TD
start(["Ações do treino"]) --> action{"Exportar ou voltar?"}
    action -->|Voltar| finish(["Regressar ao menu"])
    action -->|Exportar| list["Consultar templates da conta"]
    list --> same{"Encontrou nome igual e confirmou reutilização?"}
    same -->|Sim| reuse["Devolver template existente"]
    same -->|Não| confirm{"Confirmou criar um novo?"}
    confirm -->|Não| finish
    confirm -->|Sim| create["Chamar workouts.create_template e mostrar ID"]
    classDef action fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef stop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class list action
    class reuse,create ok
    class finish stop
```

O nome igual não prova que dois treinos tenham conteúdo igual: o código pede
confirmação e não substitui nem compara automaticamente as estruturas.
Se recusar reutilizar um nome, pode ainda confirmar a criação de outro template.

### Consultar templates privados

```mermaid
flowchart TD
start(["Ver templates exportados"]) --> list["Consultar templates com o token atual"]
    list --> empty{"A lista está vazia?"}
    empty -->|Sim| message["Informar ausência de templates"]
    empty -->|Não| read["Ler a estrutura do próximo template"]
    read --> valid{"Estrutura suportada?"}
    valid -->|Não: ValueError| incompatible["Mostrar incompatibilidade"]
    valid -->|Sim| show["Apresentar o treino"]
    incompatible --> more{"Restam templates?"}
    show --> more
    more -->|Sim| read
    more -->|Não| finish(["Voltar ao menu"])
    classDef action fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef stop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class list,read,show action
    class finish ok
    class message,incompatible stop
```

### Persistência, cache e limites

- Treinos concluídos são guardados em `workouts/` sem sobrescrever nomes existentes.

- O JSON local não contém tokens nem pertence a uma conta específica.

- Catálogos e detalhes públicos usam `disk`; templates e escritas privadas não
  usam a cache pública. Ver [cache](../shared/cache.md).

- Uma falha/cancelamento antes da gravação pode deixar o treino por guardar.

- A exportação remota pode ficar incompleta se um POST intermédio falhar; não
  existe rollback nem repetição automática.

- O menu não oferece ativação de rotinas, repetição semanal ou registo de execuções.

## Exemplo de entrada, processamento e saída

- **Entrada:** Criar o treino `Treino A`, com uma sessão `Costas`, músculos e equipamento escolhidos, e um exercício com três séries.
- **Processamento:** Filtrar candidatos pelo equipamento disponível, recolher a escolha, validar e apresentar o treino.
- **Saída:** JSON guardado em `workouts/` e menu com a opção de exportar como template. A gravação local não executa a exportação.

Voltar ao [README](../../README.md).
