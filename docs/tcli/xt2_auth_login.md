# XTCLI — Login e sessão guardada

## Objetivo

Obter um access token através do login com credenciais ou da renovação da
sessão guardada, para que o TCLI possa executar operações autenticadas.

## 1. Funções

### Implementadas em `tcli.py`

| Função | Entrada | Saída | Funcionamento |
|---|---|---|---|
| `connection_questionary()` | Escolhas e credenciais introduzidas no terminal | Access token ou `None` | Permite escolher login ou registo. Tenta renovar a sessão do nome indicado e, quando necessário, pede a palavra-passe. |
| `login_account(dados)` | Dicionário com `username` e `password` | Dicionário da resposta de login | Chama `post_data()` no endpoint `allauth/app/v1/auth/login`. |
| `refresh_login(name)` | Nome de utilizador ou `None` | Novo access token ou `None` | Lê o refresh token do keyring, solicita a renovação e verifica o access token recebido. |
| `verify_access_token(token)` | Access token | `True`, `False` ou exceção | Envia POST a `api/v2/token/verify`. Devolve `False` para HTTP 400 ou 401, e `True` quando a resposta é bem-sucedida. Outros erros originam `RuntimeError`. |
| `save_token(name, token)` | Chave e valor a guardar | Booleano | Guarda o valor no keyring, no serviço `FITCLI-wger`. Devolve `False` e apresenta mensagem se a gravação falhar. |

### Funções reutilizadas

| Função | Papel |
|---|---|
| `post_data(url, dados)` | Envia o POST de login ou renovação e devolve a resposta como dicionário. |
| `creation_questionary()` | Executa o registo quando o utilizador escolhe «Criar conta». |
| `main()` | Utiliza o token obtido para abrir `authenticated_menu()`. |

O refresh token é guardado com o nome do utilizador como chave. O valor
`last_username` identifica a última conta guardada e é também uma chave no
keyring. O access token fica na memória da sessão. A palavra-passe é utilizada
no pedido de login.

## 2. Funcionamento e ligação entre as funções

### Escolha do login e renovação

```mermaid
flowchart TD
    inicio["connection_questionary"] --> ligar{"Deseja conectar-se?"}
    ligar -->|Não| fim["Devolver None"]
    ligar -->|Sim| escolha{"Escolha"}
    escolha -->|Criar conta| registo["creation_questionary"]
    escolha -->|Fazer login| nome["Pedir nome e limpar espaços"]
    escolha -->|Cancelar| fim
    nome --> valido{"Nome preenchido e diferente de last_username?"}
    valido -->|Não| nome
    valido -->|Sim| refresh["refresh_login"]
    refresh --> token{"Resultado da renovação"}
    token -->|Access token| sucesso["Devolver access token"]
    token -->|Erro| retry
    token -->|None| password["Pedir palavra-passe"]
    password --> preenchida{"Palavra-passe preenchida?"}
    preenchida -->|Não| nome
    preenchida -->|Sim| login["login_account e post_data"]
    login -->|Erro| retry
    login -->|Resposta| meta{"Meta autenticada e tokens textuais?"}
    meta -->|Sim| verify["verify_access_token"]
    verify -->|Erro| retry
    verify -->|Resposta| aceite{"Token aceite?"}
    aceite -->|Sim| save["save_token"]
    save --> sucesso
    aceite -->|Não| retry{"Tentar novamente?"}
    meta -->|Não| retry
    retry -->|Sim| nome
    retry -->|Não| fim
    registo --> final["Devolver resultado do registo"]
```

Em `connection_questionary()`, um nome vazio ou reservado volta a ser pedido.
Se a palavra-passe estiver vazia, retorna às perguntas de login. Depois do
pedido, a função verifica se `meta.is_authenticated` é `True` e se
`access_token` e `refresh_token` são strings preenchidas. Um token
verificado permite concluir o login, mesmo se a gravação no keyring falhar.
O cancelamento devolve `None`.

### Renovar uma sessão guardada

```mermaid
flowchart TD
    inicio["refresh_login"] --> nome{"Nome válido?"}
    nome -->|Não| fim["Devolver None"]
    nome -->|Sim| ler["keyring.get_password"]
    ler --> existe{"Existe refresh token textual e preenchido?"}
    existe -->|Não| fim
    existe -->|Sim| post["post_data para tokens/refresh"]
    post --> resposta{"Resultado do pedido"}
    resposta -->|HTTP 400 ou 401| fim
    resposta -->|Erro diferente| erro["Propagar RuntimeError"]
    resposta -->|Sucesso| dados{"Data e tokens válidos?"}
    dados -->|Não| erro
    dados -->|Sim| guardar["save_token: guardar refresh recebido ou anterior"]
    guardar --> verify["verify_access_token"]
    verify --> aceite{"Token aceite?"}
    aceite -->|Não| fim
    aceite -->|Sim| saved{"Refresh guardado?"}
    saved -->|Sim| ultima["save_token para last_username"]
    ultima --> access["Devolver access token"]
    saved -->|Não| access
```

A renovação recebe os tokens no campo `data`. Quando a resposta não contém
um novo refresh token, utiliza o anterior. A gravação é tentada antes de
verificar o access token para conservar o refresh token atualizado.
`last_username` é atualizado após a verificação, se a gravação do refresh
token tiver sido bem-sucedida.

No login manual, os tokens chegam em `meta` e a verificação ocorre antes de
`save_token()`. Os erros de login são apresentados por
`connection_questionary()`, que permite ao utilizador tentar novamente.

## 3. Exemplo de entrada e saída

Exemplo estrutural do dicionário recebido por `login_account()`, com valores
ilustrativos.

```python
{
    "username": "<nome>",
    "password": "<palavra-passe>"
}
```

Uma resposta autenticada contém, entre outros campos, uma estrutura deste tipo.

```json
{
    "meta": {
        "is_authenticated": true,
        "access_token": "<access_token>",
        "refresh_token": "<refresh_token>"
    }
}
```

Se `verify_access_token()` devolver `True`, `connection_questionary()`
tenta guardar o refresh token e apresenta a mensagem seguinte.

```text
Login realizado com sucesso!
```

O retorno é o access token, utilizado por `main()` para chamar
`authenticated_menu()`.
