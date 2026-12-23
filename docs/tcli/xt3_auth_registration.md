# XTCLI — Criação de contas

## Objetivo

Recolher os dados de registo na interface interativa, criar a conta na wger
e devolver um access token quando a sessão estiver confirmada.

## 1. Funções

### Implementadas em `tcli.py`

| Função | Entrada | Saída | Funcionamento |
|---|---|---|---|
| `creation_questionary()` | Nome e palavra-passe introduzidos no terminal | Access token ou `None` | Valida os dados introduzidos, chama `create_account()`, verifica a resposta e os tokens e tenta guardar a sessão. |
| `create_account(dados)` | Dicionário com `username` e `password` | Dicionário da resposta de registo | Encaminha os dados para `post_data()` no endpoint `allauth/app/v1/auth/signup`. |

### Funções reutilizadas

| Função | Papel |
|---|---|
| `connection_questionary()` | Chama `creation_questionary()` quando é escolhida a opção «Criar conta». |
| `post_data(url, dados)` | Envia o POST à wger e converte a resposta JSON num dicionário. |
| `verify_access_token(token)` | Confirma se o access token recebido é aceite pela wger. |
| `save_token(name, token)` | Guarda o refresh token e a chave `last_username` no keyring. |

## 2. Funcionamento e ligação entre as funções

### Recolher os dados e enviar o registo

```mermaid
flowchart TD
    inicio["creation_questionary"] --> nome["Pedir nome de utilizador"]
    nome --> valido{"Nome preenchido e diferente de last_username?"}
    valido -->|Não| nome
    valido -->|Sim| password["Pedir palavra-passe oculta"]
    password --> preenchida{"Palavra-passe preenchida?"}
    preenchida -->|Não| nome
    preenchida -->|Sim| create["create_account"]
    create --> post["post_data"]
    post --> resposta{"Resultado do POST"}
    resposta -->|HTTP 400| erros["Interpretar errors e apresentar mensagens"]
    erros --> retry{"Tentar novamente?"}
    retry -->|Sim| nome
    retry -->|Não| fim["Devolver None"]
    resposta -->|Outro erro| mensagem["Apresentar mensagem"]
    mensagem --> fim
    resposta -->|Sucesso| meta["Validar a resposta de registo"]
```

O nome é limpo de espaços nas extremidades e a palavra-passe tem de estar
preenchida. O cancelamento das perguntas termina a função com `None`.

Quando o pedido devolve HTTP 400, a função consulta os códigos de erro da
resposta e apresenta as mensagens correspondentes.

| Código | Informação apresentada |
|---|---|
| `username_taken` | Nome já utilizado. |
| `password_too_short` | Palavra-passe demasiado curta. |
| `password_too_common` | Palavra-passe demasiado comum. |
| `password_entirely_numeric` | Palavra-passe composta apenas por números. |
| `password_too_similar` | Palavra-passe demasiado semelhante ao nome. |

A opção de tentar novamente volta à introdução do nome e da palavra-passe.

### Confirmar e guardar a sessão

```mermaid
flowchart TD
    inicio["Resposta de create_account"] --> autenticado{"meta.is_authenticated é True?"}
    autenticado -->|Não| pendente["Apresentar mensagem e devolver None"]
    autenticado -->|Sim| tokens{"Access e refresh tokens preenchidos?"}
    tokens -->|Não| invalido["Apresentar erro e devolver None"]
    tokens -->|Sim| verify["verify_access_token"]
    verify --> aceite{"Token verificado?"}
    aceite -->|Não| pendente
    aceite -->|Sim| save["save_token do refresh token"]
    save --> guardou{"Refresh token guardado?"}
    guardou -->|Sim| ultima["save_token para last_username"]
    guardou -->|Não| sucesso["Apresentar sucesso e devolver access token"]
    ultima --> sucesso
```

A função verifica `meta` e os dois tokens antes de confirmar a sessão.
A gravação de `last_username` ocorre quando `save_token()` consegue
guardar o refresh token. O access token confirmado é devolvido à função
que iniciou a ligação.

## 3. Exemplo de entrada e saída

O menu «Criar conta» recolhe os dados e chama `create_account()` com
um dicionário desta estrutura, utilizando valores ilustrativos.

```python
{
    "username": "<nome>",
    "password": "<palavra-passe>"
}
```

Exemplo estrutural de uma resposta de registo autenticada.

```json
{
    "meta": {
        "is_authenticated": true,
        "access_token": "<access_token>",
        "refresh_token": "<refresh_token>"
    }
}
```

Quando a sessão é verificada, `creation_questionary()` apresenta

```text
Conta criada com sucesso!
```

e devolve o access token.
