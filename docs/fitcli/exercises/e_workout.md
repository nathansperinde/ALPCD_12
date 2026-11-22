# Alínea E — Plano local por alvo e esforço

> **CLI:** `workout ALVOS ESFORCO N` · **TCLI:** “Plano por esforço” · **Saída:** JSON ou CSV na CLI

## Funcionamento

### Objetivo e argumentos

Criar um plano agrupado por alvo, com até N exercícios aceites para cada um.
A alínea reutiliza a [pesquisa B](b_search.md) e a [classificação C](c_type.md).

| Argumento/opção | Regra | Exemplo |
|---|---|---|
| `ALVOS` | Um ou mais alvos não vazios separados por vírgula | `biceps,back` |
| `ESFORCO` | String `compound`, `isolated` ou `any` | `compound` |
| `N` | Inteiro positivo, aplicado separadamente a cada alvo | `3` |
| `--csv CAMINHO` | Opcional e exclusivo da CLI | `--csv treino.csv` |

```bash
uv run python fitcli.py workout biceps,back compound 3
uv run python fitcli.py workout chest isolated 2 --csv treino.csv
uv run python fitcli.py workout --help
```

Os valores aceites para o esforço são `compound`, `isolated` e `any`.
No TCLI, o menu pede os mesmos valores e mostra JSON; não cria automaticamente
um treino no formato de `workouts/` nem o exporta para a conta.

### Preparar os alvos do plano

```mermaid
flowchart TD
start(["Alvos, esforço e N"]) --> validate["Validar N e esforço"]
    validate --> split["Separar alvos e remover espaços exteriores"]
    split --> empty{"Existe algum alvo vazio?"}
    empty -->|Sim| invalid["Apresentar erro"]
    empty -->|Não| target["Selecionar alvo ainda não presente no plano"]
    target --> search["Pesquisar exercícios do esforço: bloco B"]
    search --> add["Guardar a lista sob a chave do alvo"]
    add --> more{"Restam alvos por tratar?"}
    more -->|Sim| target
    more -->|Não| result["Devolver plano agrupado"]
    classDef action fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef stop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class validate,split,target,search,add action
    class result ok
    class invalid stop
```

Alvos repetidos com o mesmo texto, depois de remover espaços, são tratados uma
vez. Não há normalização de maiúsculas nas chaves do plano. O mesmo exercício
pode aparecer em alvos diferentes: a eliminação de repetições não é global ao plano.

### Reunir resultados suficientes para um alvo

```mermaid
flowchart TD
start(["Começar com limite de candidatos igual a N"]) --> query["Reutilizar a pesquisa B"]
    query --> filter["Classificar apenas IDs novos e aceitar o esforço pedido"]
    filter --> enough{"Já reuniu N exercícios aceites?"}
    enough -->|Sim| full["Devolver N exercícios"]
    enough -->|Não| exhausted{"Vieram menos candidatos que os pedidos?"}
    exhausted -->|Sim| partial["Devolver os aceites, mesmo que sejam menos"]
    exhausted -->|Não| expand["Aumentar o limite de candidatos em N"]
    expand --> query
    classDef action fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef stop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class query,filter,expand action
    class full,partial ok
```

Na caixa de filtragem, cada ID novo é classificado e guardado em `verificados`,
mesmo quando é rejeitado pelo esforço. Isso evita reclassificar os candidatos
que reaparecem quando o limite aumenta.

| Esforço pedido | Exercícios aceites |
|---|---|
| `compound` | Apenas os classificados como compound |
| `isolated` | Apenas os classificados como isolated |
| `any` | Todas as classificações, incluindo cardio e other |

A pesquisa não reclassifica um exercício só para preencher N: se o catálogo se
esgotar, devolve uma lista parcial ou vazia. O dicionário de verificados pertence
à pesquisa do alvo atual e não persiste entre execuções.

### Exemplo de contagem de ampliação

Para N = 2 e esforço `compound`:

| Tentativa | Candidatos | Decisão |
|---|---|---|
| Pedir 2 | ID 1 isolated; ID 2 compound | Aceitar apenas o ID 2 |
| Pedir 4 | IDs 1, 2, 3 e 4 | Ignorar os já vistos; se ID 3 for compound, completar N |

A apresentação pode atualizar os nomes para português no TCLI, mas só depois de
aplicar a seleção/classificação em inglês. As regras da alínea não são traduzidas.

### Apresentar JSON ou exportar CSV

```mermaid
flowchart TD
plan(["Plano calculado"]) --> csv{"Foi fornecido --csv na CLI?"}
    csv -->|Não| json["Apresentar JSON agrupado por alvo"]
    csv -->|Sim| header["Abrir ficheiro e escrever cabeçalho"]
    header --> rows["Escrever uma linha por exercício e alvo"]
    rows --> message["Informar caminho e número de registos"]
    classDef action fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef stop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class header,rows action
    class json,message ok
```

O CSV usa as colunas `target`, `id`, `name`, `category`, `equipment` e `type`.
Listas/dicionários de um campo são representados como texto JSON dentro da célula.
A exportação abre o ficheiro em modo `w`: **um CSV já existente nesse caminho é
substituído**. Isto é diferente dos treinos do TCLI guardados em modo exclusivo.

### Funções e limites

| Função | Papel |
|---|---|
| `build_workout` | Validar entrada e reunir listas por alvo |
| `search_by_category` | Ampliar candidatos e filtrar por esforço |
| `search_exercises` | Reutilizar a alínea B |
| `exercise_type` | Reutilizar a alínea C |
| `_csv_value`, `write_workout_csv` | Converter campos e gravar o CSV |

Respostas públicas usam `disk` e TTL de 14 dias; as classificações e planos não
criam outra cache. Não existe token de conta nestas consultas. O número N limita
cada alvo, não a soma de todos os alvos. O total disponível pode ser menor que N.

Ver [cache](../../shared/cache.md). Os treinos locais/templates são outro fluxo:
[menus de treinos](../../tcli/xt4_workout_menus.md).

## Exemplo de entrada, processamento e saída

- **Entrada:** Alvo `back`, esforço `compound`, N = 2; os primeiros candidatos são um isolated e um compound.
- **Processamento:** Aceitar o compound e ampliar a pesquisa de dois para quatro candidatos; ignorar os IDs já classificados e aceitar o próximo compound.
- **Saída:** JSON com a chave `back` e dois exercícios, se disponíveis. Com `--csv treino.csv`, gravar as linhas e informar o caminho e o total.

Voltar ao [README](../../../README.md).
