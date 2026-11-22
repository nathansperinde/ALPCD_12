# Alínea D — Frequência de equipamentos

> **CLI:** `equipment CATEGORIA` · **TCLI:** “Frequência de equipamento” · **Saída:** lista JSON ordenada por frequência decrescente

## Funcionamento

### Objetivo e entrada

Contar menções textuais a equipamentos nas descrições inglesas dos exercícios pertencentes a uma categoria e apresentar os resultados por **ordem decrescente de frequência**.

A contagem não utiliza simplesmente o campo estruturado `equipment` do exercício: procura os nomes dos equipamentos através de expressões regulares (*regex*) nas descrições.

```bash
uv run python fitcli.py equipment chest
uv run python fitcli.py equipment --help
```

| Entrada | Regra | Saída |
|---|---|---|
| Categoria | Nome completo, sem distinguir maiúsculas; espaços exteriores removidos | Lista de contagens por equipamento |
| Categoria inexistente | Nenhum ID encontrado no catálogo | Mensagem de erro |
| Exercícios sem inglês | Rejeitados por `_format()` | Não contribuem para a contagem |
| Equipamentos encontrados | Contagem de todas as menções | Resultados ordenados por frequência decrescente |

### Resolver a categoria e consultar os exercícios

```mermaid
flowchart TD
    start(["Receber categoria"]) --> catalog["Consultar catálogo de categorias"]
    catalog --> match["Procurar nome completo com regex escapada"]
    match --> found{"Há ID correspondente?"}
    found -->|Não| invalid["Informar categoria não encontrada"]
    found -->|Sim| query["Usar o primeiro ID para consultar os exercícios"]
    query --> normalize["Paginar e normalizar os exercícios com inglês"]
    normalize --> descriptions["Reunir as descrições"]
    descriptions --> count["Contar e ordenar equipamentos: bloco B"]
    classDef action fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef stop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class catalog,match,query,normalize action
    class count ok
    class invalid stop
```

A pesquisa da categoria é exata: o padrão utiliza `^` e `$`. Se houver vários IDs com o nome correspondente, é escolhido apenas o primeiro.

A função `get_list()` trata da paginação e a função `_format()` seleciona os exercícios com tradução inglesa. Não existe um limite global de exercícios nesta alínea.

### Limpar, contar e ordenar as menções

```mermaid
flowchart TD
    start(["Lista de descrições"]) --> loop["Percorrer cada descrição"]
    loop --> clean["Remover tags HTML e uniformizar espaços"]
    clean --> patterns["Percorrer os padrões dos equipamentos"]
    patterns --> matches["Contar todas as correspondências"]
    matches --> total["Somar contagens por equipamento"]
    total --> sort["Ordenar por frequência decrescente"]
    sort --> result["Devolver nomes em minúsculas e contagens"]
    classDef action fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d
    class loop,clean,patterns,matches,total,sort action
    class result ok
```

A análise percorre cada descrição e, dentro dela, os padrões dos equipamentos. Uma mesma descrição pode contribuir com várias menções ao mesmo equipamento.

A limpeza é predefinida, mas `count_equipment(..., limpar_html=False)` permite desativá-la numa chamada Python. Essa opção não existe no comando do terminal.

Depois da contagem, os equipamentos são ordenados pelo número de menções, do maior para o menor. Quando existem frequências iguais, a ordenação estável do Python preserva a ordem relativa anterior.

### Padrões e tratamento do texto

| Aspeto | Comportamento |
|---|---|
| HTML | Remover tags e atributos, sem os contar como texto do exercício |
| Espaços | Uniformizar para separar os termos de forma consistente |
| Maiúsculas | Todas as regex utilizam `re.IGNORECASE` |
| Variações | Admitir formas como `dumbbell`/`dumbbells` e `barbell`/`barbells` |
| Bench / incline bench | O padrão de Bench evita o prefixo literal `incline `; a limpeza predefinida normaliza os espaços |
| Equipamento sem ocorrências | Não incluir no resultado |
| Ordenação | Frequência decrescente, com `sorted()` e `reverse=True` |

<details>
<summary><strong>Ver os padrões completos utilizados na contagem</strong></summary>

```python
EQUIPMENT_PATTERNS = {
    "Barbell": re.compile(
        r"\bbarbells?\b",
        re.IGNORECASE
    ),
    # Não reconhecer "bench" dentro de "incline bench".
    "Bench": re.compile(
        r"(?<!incline )\bbench(?:es)?\b",
        re.IGNORECASE
    ),
    "Cable machine": re.compile(
        r"\b(?:cable\s+machines?|cables?)\b",
        re.IGNORECASE
    ),
    "Dumbbell": re.compile(
        r"\bdumbbells?\b",
        re.IGNORECASE
    ),
    "Gym mat": re.compile(
        r"\b(?:gym|exercise)\s+mats?\b",
        re.IGNORECASE
    ),
    "Incline bench": re.compile(
        r"\bincline\s+bench(?:es)?\b",
        re.IGNORECASE
    ),
    "Kettlebell": re.compile(
        r"\bkettlebells?\b",
        re.IGNORECASE
    ),
    "Pull-up bar": re.compile(
        r"\bpull[- ]up\s+bars?\b",
        re.IGNORECASE
    ),
    "Resistance band": re.compile(
        r"\bresistance\s+bands?\b",
        re.IGNORECASE
    ),
    "SZ-Bar": re.compile(
        r"\b(?:sz|ez)[- ]bar\b",
        re.IGNORECASE
    ),
    "Swiss Ball": re.compile(
        r"\b(?:swiss|stability)\s+balls?\b",
        re.IGNORECASE
    ),
    "none (bodyweight exercise)": re.compile(
        r"\b(?:bodyweight|body\s+weight)\b",
        re.IGNORECASE
    )
}
```

</details>

A limpeza remove tags, mas não faz tradução nem descodifica entidades HTML. O sucesso da contagem continua a depender das palavras e variações contempladas nos padrões.

### Exemplo de contagem

Considere as seguintes descrições:

```text
<p>Use dumbbells and an incline bench.</p>
A dumbbell near the incline bench.
Finish on an incline bench.
```

Após a limpeza e a contagem, são identificadas três menções a *incline bench* e duas a *dumbbell*.

Resultado:

```json
[
  {"incline bench": 3},
  {"dumbbell": 2}
]
```

O resultado apresenta primeiro o equipamento mais frequente.

São contabilizadas **menções textuais**, não o número de exercícios diferentes que utilizam cada equipamento. Além disso, `bench` não é contado separadamente quando integra a expressão `incline bench`.

A ordenação altera apenas a apresentação dos resultados, preservando os valores calculados.

### Funções e dependências

| Função | Responsabilidade |
|---|---|
| `equipment_frequency()` | Resolver a categoria, consultar exercícios e recolher descrições |
| `_matching_ids()` | Encontrar IDs no catálogo |
| `_format()` | Selecionar a tradução inglesa e normalizar dados |
| `clean_description()` | Retirar HTML e uniformizar espaços |
| `count_equipment()` | Somar ocorrências, ordenar e construir a lista |

As consultas públicas utilizam o modo `disk`, com TTL de 14 dias e sem autenticação.

A cache armazena respostas HTTP, não uma segunda versão das contagens. Ver [cache](../../shared/cache.md) e [alínea B](b_search.md) para as funcionalidades reutilizadas.

## Exemplo de entrada, processamento e saída

- **Entrada:** Descrições `Use dumbbells and an incline bench.`, `A dumbbell near the incline bench.` e `Finish on an incline bench.`.
- **Processamento:** Limpar o HTML, contar todas as menções e ordenar as contagens por frequência decrescente.
- **Saída:** `[{"incline bench": 3}, {"dumbbell": 2}]`. A expressão `incline bench` não acrescenta uma ocorrência a `bench`.

Voltar ao [README](../../../README.md).
