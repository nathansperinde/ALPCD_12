# Alínea D — Frequência de equipamentos

## Objetivo

Contar as menções a equipamentos nas descrições inglesas dos exercícios de
uma categoria da wger e devolver as frequências por ordem decrescente.

## 1. Funções

### Implementadas em `fitlib/exercises.py`

| Função | Entrada | Saída | Funcionamento |
|---|---|---|---|
| `equipment_frequency(category)` | Nome da categoria | Lista de dicionários com as contagens | Obtém o ID da categoria, consulta os exercícios, reúne as descrições e chama `count_equipment()`. |
| `clean_description(description)` | Descrição em texto, que pode conter HTML | Texto limpo | Substitui as tags por espaços e uniformiza os espaços em branco. |
| `count_equipment(descriptions, limpar_html=True)` | Lista de descrições e opção de limpeza | Lista ordenada de dicionários `{equipamento: quantidade}` | Aplica os padrões de equipamento, soma as ocorrências e ordena as contagens. |

### Integração e funções reutilizadas

| Função | Ficheiro | Papel |
|---|---|---|
| `equipment(category)` | `fitcli.py` | Recebe e valida a categoria introduzida no terminal. Chama `equipment_frequency()` através de `run_action()`, que apresenta JSON. |
| `api.get_list()` | `fitlib/api.py` | Consulta e pagina o catálogo de categorias e os exercícios da categoria selecionada. |
| `_matching_ids(items, pattern)` | `fitlib/exercises.py` | Devolve os IDs cujos nomes correspondem à expressão regular. |
| `_format(exercise)` | `fitlib/exercises.py` | Normaliza o exercício e seleciona a descrição em inglês. |
| `exercise_menu()` | `tcli.py` | Disponibiliza a opção «Frequência de equipamento», chama `equipment_frequency()` e apresenta o resultado com `show_exercises()`. |

## 2. Funcionamento e ligação entre as funções

### Obter as descrições da categoria

```mermaid
flowchart TD
    inicio["Categoria introduzida"] --> freq["equipment_frequency"]
    freq --> catalogo["api.get_list: exercisecategory/"]
    catalogo --> matching["_matching_ids: procurar nome completo"]
    matching --> achou{"Encontrou ID?"}
    achou -->|Não| erro["Lançar ValueError"]
    achou -->|Sim| query["api.get_list: exerciseinfo/, usando o primeiro ID"]
    query --> format["_format: selecionar tradução inglesa"]
    format --> descricoes["Reunir descriptions"]
    descricoes --> contar["count_equipment"]
    contar --> resultado["Lista de frequências"]
```

A expressão regular utilizada para resolver a categoria inclui `^` e `$`,
procurando o nome completo sem distinguir maiúsculas de minúsculas e
ignorando os espaços nas extremidades. Os exercícios sem tradução inglesa
são excluídos por `_format()`.

### Limpar e contar as menções

```mermaid
flowchart TD
    inicio["count_equipment"] --> loop{"Restam descrições?"}
    loop -->|Sim| limpar{"limpar_html está ativo?"}
    limpar -->|Sim| clean["clean_description"]
    limpar -->|Não| patterns["Percorrer EQUIPMENT_PATTERNS"]
    clean --> patterns
    patterns --> ocorrencias["findall: contar correspondências de cada padrão"]
    ocorrencias --> somar["Acumular ocorrências por equipamento"]
    somar --> loop
    loop -->|Não| ordenar["Ordenar por quantidade decrescente"]
    ordenar --> saida["Devolver lista com nomes em minúsculas"]
```

O dicionário `EQUIPMENT_PATTERNS` contém uma expressão regular por equipamento.
Todos os padrões utilizam `re.IGNORECASE`. `HTML_TAGS` é o padrão que
`clean_description()` utiliza para identificar tags HTML.

| Equipamento | Formas reconhecidas |
|---|---|
| Barbell | barbell, barbells |
| Bench | bench, benches, exceto quando precedidos por «incline » |
| Cable machine | cable, cables, cable machine, cable machines |
| Dumbbell | dumbbell, dumbbells |
| Gym mat | gym mat, exercise mat e respetivos plurais |
| Incline bench | incline bench, incline benches |
| Kettlebell | kettlebell, kettlebells |
| Pull-up bar | pull-up bar, pull up bar e respetivos plurais |
| Resistance band | resistance band, resistance bands |
| SZ-Bar | SZ-Bar, EZ-Bar e variantes com espaço |
| Swiss Ball | swiss ball, stability ball e respetivos plurais |
| none (bodyweight exercise) | bodyweight, body weight |

Cada ocorrência textual contribui para a contagem, incluindo várias menções
na mesma descrição. Equipamentos com zero ocorrências ficam fora da lista.
Em caso de empate, a ordenação estável mantém a ordem relativa anterior.

## 3. Exemplo de entrada e saída

### Chamada da função

```python
descriptions = [
    "<p>Use dumbbells and an incline bench.</p>",
    "A dumbbell near the incline bench.",
    "Finish on an incline bench."
]

count_equipment(descriptions)
```

`clean_description()` retira as tags da primeira descrição.
Depois, `count_equipment()` soma três menções a incline bench e duas a dumbbell.

```json
[
    {"incline bench": 3},
    {"dumbbell": 2}
]
```

### Execução no FITCLI

```bash
uv run python fitcli.py equipment chest
```

O resultado corresponde às frequências calculadas nas descrições da categoria
selecionada.
