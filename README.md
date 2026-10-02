# Fluxo Solar

Automação em Python que sincroniza dados de inversores solares de múltiplas APIs externas para um banco de dados MySQL (`fluxo-solar`). O sistema consulta cada fabricante de forma independente, normaliza os dados e atualiza status, geração diária e geração mensal na tabela `clientes`. Um dashboard em Streamlit lê essa tabela e exibe status em tempo real.

---

## Como funciona

O `main.py` lê a tabela `clientes`, detecta automaticamente quais marcas estão presentes e conecta apenas às APIs necessárias. Em seguida, percorre cada cliente, localiza a usina correspondente na API (via correspondência fuzzy de nomes) e atualiza status e geração.

**Etapas de execução:**

1. **Sincronização com APIs** — baixa o cache completo de cada marca detectada na tabela `clientes`
2. **Processamento e salvamento** — cruza cada cliente com o cache, resolve o status e grava (`UPDATE`) direto no MySQL

O `app.py` (Streamlit) só lê a tabela `clientes` — não faz chamadas às APIs de marca, essas ficam por conta do `main.py`.

---

## Marcas suportadas

| Marca       | API                              | Autenticação          | Geração Diária | Geração Mensal |
|-------------|-----------------------------------|-----------------------|:--------------:|:--------------:|
| Solis       | soliscloud.com:13333             | HMAC-SHA1 + MD5       | Sim            | Sim            |
| Growatt     | openapi.growatt.com              | Token                 | —              | —              |
| Fronius     | api.solarweb.com (Solar.web)     | AccessKeyId/Value     | Sim            | Sim            |
| Solplanet   | aisweicloud.com                  | HMAC-SHA256 + Nonce   | Sim            | Sim            |
| Hypontech   | api.hypon.cloud                  | Bearer (login/senha)  | Sim            | —              |
| Leveros     | api-solar.cloudmrg.win:8443      | X-API-Key             | Sim            | Sim            |
| Canadian    | sep-api.csisolar.com             | appId/appSecret→Bearer| Sim            | —              |

> Geração mensal Growatt, Hypontech e Canadian não são expostas pela respectiva API na versão atual.
> Leveros é a integração própria: inversores com stick Wi-Fi com firmware customizado que fala RS485 direto com o inversor e publica na `api` (NestJS) própria, hospedada na mesma VPS deste deploy.

**Status padronizados retornados:** `On-line`, `Off-line`, `Alarme`, `Sem dados`, `Não encontrado`

---

## Estrutura do projeto

```text
Fluxo-Solar/
├── main.py               # Orquestrador principal (lê, roteia, grava no MySQL)
├── app.py                # Dashboard Streamlit (lê do MySQL)
├── db/
│   └── schema.sql         # DDL da tabela `clientes`
├── .env                   # Credenciais das APIs + acesso MySQL (não versionado)
│
├── modules/
│   ├── db.py              # Engine SQLAlchemy compartilhada
│   ├── Solis.py           # Integração SolisCloud
│   ├── Growatt.py         # Integração Growatt OpenAPI
│   ├── Fronius.py         # Integração Fronius Solar.web
│   ├── Solplanet.py       # Integração Solplanet/Aiswei
│   ├── Hypontech.py       # Integração Hypontech Cloud
│   ├── Leveros.py         # Integração Leveros (stick RS485 próprio)
│   ├── Canadian.py        # Integração Canadian Solar (Smart Energy Platform)
│   └── utils.py           # Correspondência fuzzy de nomes
│
└── tests/
    └── ...
```

---

## Colunas da tabela `clientes`

| Coluna                | Conteúdo              |
|------------------------|-----------------------|
| `status`                | Status                |
| `ultima_atualizacao`    | Última Atualização    |
| `geracao_hoje_kwh`      | Geração Hoje (kWh)    |
| `geracao_mensal_kwh`    | Geração Mensal (kWh)  |

---

## Configuração

**1. Instale as dependências:**

```bash
pip install -r requirements.txt
```

**2. Crie o banco e rode o schema:**

```sql
CREATE DATABASE `fluxo-solar`;
-- crie um usuário dedicado com grants só em `fluxo-solar` (least privilege)
```

```bash
mysql -h <host> -u <user> -p fluxo-solar < db/schema.sql
```

**3. Configure o `.env`** (veja `.env.example`) com acesso ao MySQL e as credenciais de cada marca utilizada.

**4. Execute:**

```bash
python main.py          # sincroniza uma vez
streamlit run app.py    # sobe o dashboard
```

---

## Rodando em container

```bash
cp .env.example .env    # preencha as credenciais
docker compose build
docker compose up -d
```

Isso sobe dois serviços:
- `sync` — roda `main.py` em loop (intervalo configurável via `SYNC_INTERVAL_SECONDS`, default 300s)
- `web` — dashboard Streamlit em `:8501`

O MySQL **não** é criado pelo compose — é o mesmo servidor MySQL que já roda a `api` na VPS, só com um banco (`fluxo-solar`) e usuário dedicados. Rode `db/schema.sql` nele antes do primeiro `docker compose up`.

### Login do dashboard

O dashboard pede usuário e senha (`modules/auth.py`). Os usuários ficam em `usuarios.toml`, versionado, e o arquivo guarda **só hashes bcrypt**, nunca a senha. Para gerenciar, rode no seu computador:

```bash
python scripts/gerar_senha.py admin            # cria o usuário ou troca a senha (pede a senha no terminal)
python scripts/gerar_senha.py maria --remover  # remove um usuário
```

Depois faça commit e push do `usuarios.toml`. O deploy automático publica a mudança, sem precisar mexer na VPS.

---

## Correspondência de nomes

O módulo `utils.py` usa três estratégias em cascata para vincular o nome do cliente ao nome retornado pela API:

1. **Substring bidirecional** — verifica se um nome contém o outro (após normalização)
2. **Token majority overlap** — compara conjuntos de tokens, tolerando ordem diferente e abreviações
3. **Fuzzy ratio** (threshold 0.75) — `difflib.SequenceMatcher` como último recurso

Acentos, stopwords jurídicas (`ltda`, `me`, `eireli`) e termos genéricos (`usina`, `microgeracao`) são removidos antes da comparação.

---

## Observações técnicas

- **Fronius** realiza buscas em paralelo com `ThreadPoolExecutor` (20 workers) para minimizar o tempo de coleta de dados por usina.
- **Solis** usa campos `dayEnergy1` / `monthEnergy1` (sempre em kWh), evitando a normalização para MWh aplicada nos campos sem sufixo em usinas de grande geração.
- **Leveros**: uma chamada só busca todas as usinas da conta; dados mudam a cada 60s no stick, então sincronizar com mais frequência que isso não traz informação nova.
- `ultima_atualizacao` é `VARCHAR`, não `DATETIME` — cada marca retorna esse campo num formato de texto diferente (nunca foi normalizado) e nunca foi tratado como data de fato, só exibido.
- O `main.py` detecta marcas presentes na tabela `clientes` antes de conectar às APIs — marcas ausentes não geram chamadas desnecessárias.
