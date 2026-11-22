# XTcli — Login e sessão guardada

> **Código:** `tcli.py` · **Entrada interativa:** `connection_questionary()`

## Funcionamento

### Objetivo e dados da sessão

Entrar numa conta com credenciais ou renovar uma sessão previamente guardada.
A criação de conta tem um [guia próprio](xt3_auth_registration.md).

| Dado | Utilização | Persistência |
|---|---|---|
| Palavra-passe | Pedido de login | Não é guardada pelo código |
| Access token | Pedidos da sessão atual | Memória do processo |
| Refresh token | Renovar o access token | Keyring: serviço `FITCLI-wger`, chave do utilizador |
| `last_username` | Identificar a última conta | Outra entrada no mesmo serviço do keyring |

### Escolha e nome da conta

```mermaid
flowchart TD
start(["Ligar a uma conta?"]) --> choice{"Ação"}
    choice -->|Criar conta| register["Delegar no guia de criação de contas"]
    choice -->|Fazer login| ask["Pedir nome e remover espaços exteriores"]
    ask --> valid{"Nome preenchido e não reservado?"}
    valid -->|Não| ask
    valid -->|Sim| restore["Tentar renovação: bloco B"]
    choice -->|Não ou cancelar| finish(["Devolver None"])
    classDef action fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef stop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class ask,restore action
    class register ok
    class finish stop
```

### Tentar renovar a sessão guardada

```mermaid
flowchart TD
start(["refresh_login: nome válido"]) --> read["Ler refresh token do keyring"]
    read --> token{"Existe token textual não vazio?"}
    token -->|Não| manual["Avançar para login manual: bloco C"]
    token -->|Sim| renew["POST de renovação e validação da resposta"]
    renew --> result{"Resultado"}
    result -->|HTTP 400 ou 401| manual
    result -->|Tokens válidos| save["Guardar refresh token; verificar access token"]
    save --> verified{"Access token aceite?"}
    verified -->|Sim| ready["Devolver access token"]
    verified -->|Não| manual
    result -->|Outra falha| error["Propagar erro ao fluxo de login"]
    classDef action fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef stop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class read,renew,save action
    class ready ok
    class error stop
```

Este bloco trata um nome já validado. Antes de ler o keyring, a função também
rejeita nome ausente e a chave reservada `last_username`.

**Ordem importante:** guardar a rotação do refresh token acontece antes da
verificação do access token. Se o servidor já tiver substituído o token anterior,
adiar a gravação poderia perder a sessão renovável. A verificação usa o bloco D.

### Login com palavra-passe

```mermaid
flowchart TD
ask(["Pedir palavra-passe oculta"]) --> valid{"Está preenchida?"}
    valid -->|Não| retry["Recomeçar as perguntas de login"]
    valid -->|Sim| request["POST de login com username e password"]
    request --> result{"Meta autenticada e dois tokens válidos?"}
    result -->|Não ou erro| again["Mostrar mensagem e oferecer repetição"]
    result -->|Sim| verify["Verificar access token: bloco D"]
    verify --> accepted{"Token aceite?"}
    accepted -->|Sim| save["Guardar refresh token e última conta; devolver access token"]
    accepted -->|Não ou erro| again
    again -->|Confirmar| retry
    again -->|Cancelar| finish(["Devolver None"])
    classDef action fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef stop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class ask,request,verify action
    class save ok
    class finish stop
```

Uma falha de gravação no keyring não impede devolver um access token já verificado.
A tentativa de atualizar `last_username` ocorre apenas se o refresh token foi guardado.

### Verificação do access token

```mermaid
flowchart TD
start(["verify_access_token"]) --> request["POST em token/verify"]
    request --> status{"Resposta HTTP"}
    status -->|400 ou 401| rejected["Devolver False"]
    status -->|Sucesso| accepted["Devolver True"]
    status -->|Outro erro ou falha de rede| error["Lançar RuntimeError"]
    classDef action fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef stop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class request action
    class accepted ok
    class rejected,error stop
```

### Erros e cancelamento

| Situação | Comportamento atual |
|---|---|
| Nome vazio ou `last_username` | Voltar a perguntar, sem enviar credenciais |
| Token guardado rejeitado | Pedir palavra-passe |
| Palavra-passe vazia | Voltar às perguntas de login |
| Login incompleto ou token recusado | Mensagem e opção de nova tentativa |
| Erro HTTP/rede/JSON | Mensagem controlada; renovação não trata todo erro como token expirado |
| Falha de keyring | Permitir login manual ou manter a sessão já verificada em memória |
| Cancelar uma pergunta, Ctrl+C ou fim da entrada | Terminar o fluxo sem token |

MFA e outras etapas adicionais não são concluídas pelo programa. O login não
revela se a falha foi utilizador inexistente ou palavra-passe incorreta.
O helper `post_data` está explicado em [navegação do TCLI](xt1_overwiew.md).

## Exemplo de entrada, processamento e saída

- **Entrada:** Nome de uma conta com um refresh token válido no keyring.
- **Processamento:** Renovar a sessão, guardar o novo refresh token e verificar o access token.
- **Saída:** Sessão autenticada sem pedir palavra-passe. Se a renovação for rejeitada com HTTP 400/401, pedir as credenciais.

Voltar ao [README](../../README.md).
