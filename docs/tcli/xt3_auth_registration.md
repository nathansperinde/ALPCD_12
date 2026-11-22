# XTcli — Criação de contas

> **Código:** `tcli.py` · **Entrada interativa:** `creation_questionary()`

## Funcionamento

### Objetivo e limites do fluxo

Pedir nome e palavra-passe, enviar um pedido de criação e só abrir sessão se a
resposta fornecer tokens válidos e o access token for verificado. Não grava a
palavra-passe e não utiliza cache HTTP.

O registo segue quatro etapas: **entrada → pedido → confirmação → persistência**.

### Recolher dados válidos

```mermaid
flowchart TD
start(["Criar conta"]) --> name["Pedir nome e remover espaços exteriores"]
    name --> validname{"Nome preenchido e não reservado?"}
    validname -->|Não| name
    validname -->|Sim| password["Pedir palavra-passe oculta"]
    password --> validpassword{"Palavra-passe preenchida?"}
    validpassword -->|Não| name
    validpassword -->|Sim| request["Enviar registo: bloco B"]
    password -->|Cancelar| finish(["Devolver None"])
    name -->|Cancelar| finish
    classDef action fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef stop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class name,password action
    class request ok
    class finish stop
```

### Enviar o pedido uma vez

```mermaid
flowchart TD
start(["POST de criação de conta"]) --> result{"Resultado do pedido"}
    result -->|Resposta aceite| confirm["Confirmar sessão: bloco C"]
    result -->|HTTP 400| validation["Mostrar erros de validação"]
    validation --> retry{"Utilizador confirma nova tentativa?"}
    retry -->|Sim| input["Voltar ao bloco A com novos dados"]
    retry -->|Não| finish(["Devolver None"])
    result -->|Outro estado HTTP| explain["Mostrar orientação; terminar"]
    explain --> finish
    result -->|Rede ou resultado incerto| uncertain["Orientar para login antes de repetir; terminar"]
    classDef action fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef stop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class validation,explain,uncertain action
    class confirm,input ok
    class finish stop
```

> **Não há reenvio automático de registo.** Depois de uma falha de rede a conta
> pode já ter sido criada. Depois de um pedido aceite, uma falha de verificação
> também não provoca outro pedido de criação.

### Confirmar a resposta aceite

```mermaid
flowchart TD
response(["Resposta de registo aceite"]) --> meta{"Meta confirma autenticação?"}
    meta -->|Não| pending["Orientar para concluir passos e fazer login"]
    meta -->|Sim| tokens{"Access e refresh são textos não vazios?"}
    tokens -->|Não| invalid["Informar resposta inválida e terminar"]
    tokens -->|Sim| verify["Verificar access token"]
    verify --> accepted{"Verificação teve sucesso?"}
    accepted -->|Não ou erro| pending
    accepted -->|Sim| persist["Guardar a sessão: bloco D"]
    classDef action fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef stop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class verify action
    class persist ok
    class pending,invalid stop
```

### Persistência e conclusão

```mermaid
flowchart TD
start(["Sessão verificada"]) --> save["Tentar guardar refresh token no keyring"]
    save --> saved{"Foi guardado?"}
    saved -->|Sim| last["Tentar atualizar last_username"]
    saved -->|Não| memory["Manter apenas a sessão em memória"]
    last --> success["Informar sucesso e devolver access token"]
    memory --> success
    classDef action fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef stop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
    class save,last action
    class success,memory ok
```

### Mensagens de erro

| Resposta/situação | Tratamento |
|---|---|
| HTTP 400 | Ler `errors[].code`, mostrar mensagens específicas e oferecer repetição |
| `username_taken` | Informar que o nome já está ocupado |
| Códigos `password_*` conhecidos | Explicar o requisito de palavra-passe rejeitado |
| HTTP 401 | Informar que pode haver uma etapa adicional; não presumir falha definitiva do registo |
| HTTP 403, 409 ou 429 | Orientar sobre recusa, conflito ou espera e terminar a tentativa |
| Outros estados ou resultado incerto | Orientar para login antes de repetir |
| Falta de tokens ou token não verificado | Não ativar a sessão nem repetir o registo |
| Keyring indisponível | Avisar, conservando a sessão verificada em memória |

`last_username` é uma chave reservada e não pode ser nome de utilizador neste
programa. Ctrl+C e fim da entrada terminam o fluxo. O helper HTTP e a gravação de
tokens são explicados, respetivamente, em [navegação do TCLI](xt1_overwiew.md) e
[login e sessão](xt2_auth_login.md).

## Exemplo de entrada, processamento e saída

- **Entrada:** Escolher Criar conta e fornecer nome e palavra-passe válidos.
- **Processamento:** Enviar o registo; se a resposta confirmar autenticação e fornecer os dois tokens, verificar o access token e tentar guardar a sessão.
- **Saída:** Mensagem de conta criada e entrada no menu autenticado. Se houver uma etapa adicional, orientar para a conta wger e posterior login.

Voltar ao [README](../../README.md).
