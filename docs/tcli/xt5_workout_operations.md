# XWorkouts — Dados e operações dos treinos

> **Código:** `fitlib/workouts.py` · **Interface que o utiliza:** `tcli.py`

## Funcionamento

### Objetivo e responsabilidades

Este módulo contém os dados e operações dos treinos: não faz as perguntas da
interface. Os menus estão em [menus de treinos](xt4_workout_menus.md).

| Área | Funções | Dados envolvidos |
|---|---|---|
| Nomes e seleção | `exercise_name`, `filtered_exercises` | Catálogo público e escolhas do utilizador |
| Persistência local | `validate_workout`, `save_workout`, `load_workout` | Dicionário do treino e JSON em workouts/ |
| Leitura remota | `read_structure` | Estrutura privada mais detalhes públicos dos exercícios |
| Exportação | `current_period`, `create_template` | Datas e POSTs autenticados do template |

### Filtrar candidatos e escolher nomes

```mermaid
flowchart TD
start(["Equipamentos e músculos selecionados"]) --> ids["Extrair os IDs para o filtro"]
    ids --> query["Consultar páginas públicas de exerciseinfo"]
    query --> item["Examinar o próximo exercício"]
    item --> allowed{"Todo equipamento exigido está disponível?"}
    allowed -->|Não| more{"Restam exercícios?"}
    allowed -->|Sim| name["Procurar português; depois inglês"]
    name --> valid{"Existe nome?"}
    valid -->|Sim| append["Acrescentar ID e nome"]
    valid -->|Não| more
    append --> more
    more -->|Sim| item
    more -->|Não| result["Devolver candidatos"]
    classDef action fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef stop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class ids,query,item,name action
    class append,result ok
```

A preferência é pelo idioma 7 (português), seguido do 2 (inglês). Os IDs mantêm-se;
traduzir o nome não altera a identidade do exercício. Um exercício que exige um
equipamento não disponível é excluído. A apresentação dos músculos continua a
usar os campos recebidos, sem tradução automática de todos os termos.

### Guardar JSON sem sobrescrever

```mermaid
flowchart TD
start(["save_workout"]) --> validate["Validar o dicionário do treino"]
    validate --> path["Criar workouts/ e preparar o nome do ficheiro"]
    path --> exists{"O caminho já existe?"}
    exists -->|Sim| suffix["Experimentar sufixo numérico seguinte"]
    suffix --> exists
    exists -->|Não| write["Abrir em modo exclusivo e gravar JSON UTF-8"]
    write --> result["Informar nome e devolver caminho"]
    classDef action fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef stop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class validate,path,suffix,write action
    class result ok
```

O modo `x` impede sobrescrita mesmo se outro processo criar o nome escolhido
antes da abertura. Esse caso pode resultar em erro; não existe nova tentativa
interna depois de uma falha na abertura.

### Carregar um JSON local

```mermaid
flowchart TD
start(["load_workout: nome do ficheiro"]) --> path["Construir o caminho dentro de workouts/"]
    path --> allowed{"Nome simples, extensão JSON e destino autorizado?"}
    allowed -->|Não| invalid["Lançar erro de caminho"]
    allowed -->|Sim| read["Abrir e descodificar JSON"]
    read --> validate["Validar o formato do treino"]
    validate --> result["Devolver o treino sem voltar a gravar"]
    classDef action fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef stop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class path,read,validate action
    class result ok
    class invalid stop
```

Validação e erros de leitura podem subir ao menu. A verificação do destino
resolvido também impede que um link simbólico aponte para fora da pasta autorizada.

### Ler uma estrutura privada

```mermaid
flowchart TD
start(["read_structure: ID e token"]) --> request["GET autenticado da estrutura da rotina"]
    request --> day["Percorrer dias ativos, slots e entradas"]
    day --> simple{"Tipo e séries fixas são suportados?"}
    simple -->|Não| invalid["Informar incompatibilidade"]
    simple -->|Sim| public["Ler detalhes públicos e escolher nome do exercício"]
    public --> name{"Há nome português ou inglês?"}
    name -->|Não| invalid
    name -->|Sim| build["Acrescentar exercícios e músculos às sessões"]
    build --> result["Validar e devolver o treino local"]
    classDef action fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef stop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class request,day,public,build action
    class result ok
    class invalid stop
```

A leitura percorre todas as entradas e ignora os dias de descanso. Quantidades de séries devem
ser finitas, inteiras, na iteração/operação suportadas, e respeitar a validação final.

**Duas origens de dados:** estrutura da conta sem cache; detalhes públicos dos
exercícios com a cache habitual. A estrutura privada nunca é guardada na cache pública.

### Criar um template privado

```mermaid
flowchart TD
start(["create_template"]) --> validate["Validar treino e calcular datas"]
    validate --> routine["POST da rotina: template privado"]
    routine --> day["Criar dia da sessão"]
    day --> slot["Criar slot e entrada do exercício"]
    slot --> sets["Criar configuração fixa de séries"]
    sets --> more{"Restam exercícios ou sessões?"}
    more -->|Sim| day
    more -->|Não| result["Devolver rotina criada"]
    classDef action fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef stop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class validate,routine,day,slot,sets action
    class result ok
```

É criado um dia por sessão, com slots e entradas para cada exercício.

Se ocorrer falha ou cancelamento depois de criar a rotina, o código informa o ID
possivelmente incompleto e não repete a exportação. **Não há rollback automático.**
Uma falha no primeiro POST propaga-se diretamente, antes de existir o bloco de
proteção da criação dos componentes.

`current_period()` calcula o intervalo da segunda-feira atual até domingo.
Com `weekly=True`, calcula 84 dias a partir dessa segunda-feira; essa opção
não está disponível nos menus.

### Formato e validação locais

```json
{
  "version": 1,
  "name": "Treino A",
  "sessions": [{
    "name": "Sessão A",
    "muscles": ["Back"],
    "exercises": [{"id": 1, "name": "Remada", "sets": 3}]
  }]
}
```

O ID 1 serve apenas para ilustrar o formato do JSON.

| Campo | Validação atual |
|---|---|
| `version` | Inteiro exatamente igual a 1; bool não é aceite |
| Nome do treino | Texto com 1–25 caracteres, desconsiderando espaços exteriores |
| `sessions` | Lista com 1–7 sessões |
| Nome da sessão | Texto com 1–20 caracteres, desconsiderando espaços exteriores |
| `muscles` | Lista de nomes textuais |
| `exercises` | Lista não vazia |
| ID do exercício | Inteiro positivo |
| Nome do exercício | Texto não vazio |
| `sets` | Inteiro de 1 a 50 |

A validação não elimina campos adicionais, não reescreve nomes e não significa
que os IDs tenham sido confirmados remotamente. Ficheiros locais são dados do
utilizador; não devem ser tratados como cache descartável.

## Exemplo de entrada, processamento e saída

- **Entrada:** Dicionário válido do treino `Treino A`, quando já existe `workouts/Treino_A.json`.
- **Processamento:** Validar o formato, preparar o nome e procurar um sufixo numérico livre; abrir o destino em modo exclusivo.
- **Saída:** `workouts/Treino_A_2.json`, se esse nome estiver livre, preservando o ficheiro anterior.

Voltar ao [README](../../README.md).
