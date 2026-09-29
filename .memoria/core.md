# .memoria/core.md — Histórico Técnico: main.py e Regras Globais

---

## [2026-09-29] — Login movido para dentro do Streamlit (nginx removido)

**Arquivos criados:** `modules/auth.py`, `scripts/gerar_senha.py`, `usuarios.toml`
**Arquivos alterados:** `app.py`, `requirements.txt` (+bcrypt), `docker-compose.yml`, `.gitignore`, `README.md`
**Arquivo removido:** `nginx.conf`

**Problema:** o Basic Auth via nginx (commit 5f98fde) nunca entrou em produção. O deploy só roda `docker compose pull && up` na VPS, sem enviar `docker-compose.yml`/`nginx.conf`, e o `.htpasswd` era gitignored. A configuração da VPS não é responsabilidade de quem mantém este repo.

**Solução:** autenticação dentro do `app.py`, que chega à VPS pela própria imagem Docker. `exigir_login()` roda antes de qualquer leitura do banco e chama `st.stop()` sem sessão autenticada. Os usuários ficam em `usuarios.toml` (repo privado, só hashes bcrypt) e são gerenciados com `scripts/gerar_senha.py`. Senha errada tem atraso fixo de 1,5s. `docker-compose.yml` voltou a publicar `8501:8501` (igual ao que roda na VPS).

**Limitações:** a sessão vale por aba do navegador (recarregar a página pede login de novo). Sem HTTPS, a senha trafega em texto.

---

## [2026-09-09] — Migração de armazenamento: Excel → MySQL + integração Leveros

**Arquivos alterados:** `main.py`, `app.py`
**Arquivos criados:** `modules/db.py`, `modules/Leveros.py`, `db/schema.sql`, `requirements.txt`, `.env.example`, `Dockerfile`, `docker-compose.yml`, `.dockerignore`

**Contexto:** o projeto foi unificado com o protótipo `fluxo-solar-leveros` (integração da 6ª marca, Leveros — stick com firmware RS485 próprio publicando numa API própria hospedada na mesma VPS de deploy) e containerizado pra rodar num VPS.

**Problema com o Excel:** `clientes.xlsx` não é versionado (está no `.gitignore`), vive só na máquina de quem roda o script, e não dá pra compartilhar estado entre containers `sync`/`web` sem volume. A VPS de destino já tem um MySQL rodando (usado pela `api` NestJS/Prisma) — decisão do responsável foi migrar `clientes.xlsx` para uma tabela `clientes` nesse mesmo servidor MySQL, em banco **separado** (`fluxo-solar`) do banco da `api` (evita conflito com as migrations do Prisma). O Python conecta direto no MySQL (sem passar pela `api` NestJS) — decisão explícita, ciente do trade-off de dois caminhos de escrita no mesmo servidor.

**O que mudou:**
- `main.py` não usa mais `openpyxl`/`clientes.xlsx`. Lê `SELECT id, nome, marca FROM clientes`, detecta marcas presentes a partir disso, e grava resultado via `UPDATE ... WHERE id = :id` (transação única, erro por linha não derruba as demais).
- `app.py` não usa mais `pd.read_excel` nem a lógica de `find_col` (adivinhação de coluna) — schema é fixo agora, lê via `pd.read_sql` com a engine de `modules/db.py`.
- **`ultima_atualizacao` é `VARCHAR`, não `DATETIME`** — cada marca retorna esse campo num formato de texto diferente e incompatível entre si (Solis `"%d/%m/%Y %H:%M"`, Growatt já `"YYYY-MM-DD HH:MM:SS"`, Fronius/Solplanet/Hypontech cru da API). Nunca foi normalizado porque só ia pra uma célula de Excel. Se um dia quiser fazer isso ser um `DATETIME` de verdade, precisa antes padronizar o retorno de **todos** os módulos de marca — não é uma migração trivial de coluna.
- `etoday`/`e_month`: alguns módulos (Growatt) retornam `""` como sentinela de "sem dado" em vez de `None` — `main.py` normaliza isso antes de gravar nas colunas `DECIMAL` (senão quebra o `INSERT`/`UPDATE`).
- **Dados reais importados em 2026-09-11** — ver entrada abaixo. Este parágrafo ficou desatualizado (a versão original dizia que o import ainda não existia).

**Não altere a assinatura** `traduzir_status(nome_cliente, lista_X)` nem `buscar_dados_completos()` dos módulos de marca — a migração de storage não mexeu nesse contrato, só em como `main.py`/`app.py` consomem o resultado.

---

## [2026-09-11] — Renomeia Leverus → Leveros, importa base real (778 clientes), corrige bug de locale

**Arquivos alterados:** `main.py`, `modules/Solis.py`, `db/schema.sql`, `.env.example`, `README.md`, `CLAUDE.md`
**Arquivos criados:** `scripts/import_clientes.py`
**Arquivo renomeado:** `modules/Leverus.py` → `modules/Leveros.py` (e `.memoria/leverus.md` → `.memoria/leveros.md`)

**Rename Leverus → Leveros:** a planilha real de clientes (recebida do dono do Fluxo-Solar em 2026-09-11) usa `"leveros"` como valor da coluna marca (72 clientes), não `"leverus"` como eu tinha codificado com base no título do doc `API_LEVERUS.md`. Renomeado em todo o código — módulo, `main.py`, variáveis de ambiente (`LEVERUS_*` → `LEVEROS_*`), docs — pra bater com o dado real em vez de exigir alteração na planilha.

**Import da base real:** `clientes.xlsx` do José tem 778 clientes (Fronius 233, Growatt 193, Solplanet 153, Leveros 72, Hypontech 68, Solis 59). Colunas reais: `Nome | ENDEREÇO | numero | Kit | Cidade | Marca inversor` — diferente do que eu tinha assumido no schema original (não existe "identificador"; existem `endereco`, `numero_endereco`, `kit`, adicionados à tabela). **Atenção**: a coluna `numero` da planilha é usada de forma inconsistente por quem preenche — em várias linhas tem telefone/observação em vez de número de endereço (até 45 caracteres). `numero_endereco` e `kit` foram dimensionados `VARCHAR(100)`/`VARCHAR(200)` pra caber o pior caso encontrado nos 778 registros. Import feito via `scripts/import_clientes.py` (idempotente — `DELETE FROM clientes` antes de inserir). **Importante**: rodar o `mysql` CLI com `--default-character-set=utf8mb4` ao importar/exportar SQL com acentos — sem isso, os nomes vêm com mojibake mesmo a tabela sendo `utf8mb4`.

**Bug crítico de locale corrigido:** `modules/Solis.py` chamava `locale.setlocale(locale.LC_TIME, 'en_US.UTF-8')` (com fallback pra `'en_US'`) pra formatar a data GMT exigida pela assinatura HMAC da SolisCloud. A imagem `python:3.12-slim` não tem nenhum locale `en_US` instalado — a chamada (e o fallback) lançavam `locale.Error`, **sem tratamento**, o que derrubava o `main.py` inteiro antes mesmo de processar qualquer cliente de qualquer marca. Corrigido formatando a data manualmente (tabela fixa de nomes de dia/mês em inglês), sem depender de locale do SO — mais robusto pra qualquer imagem minimalista.

**Blindagem do `main.py`:** cada chamada `<marca>_buscar()` na Etapa 1 agora está em `try/except` — uma falha numa marca (crash, timeout, bug) não derruba mais a sincronização das outras. Antes desse fix, o bug do Solis por si só já bastava pra nenhuma das 778 linhas ser processada, mesmo as de marcas sem problema nenhum.

---

## Padrão de Integração de Módulos no main.py

Todo novo módulo de marca segue este padrão de integração:

1. Import no topo: `from modules.NovaMarca import buscar_dados_completos as marca_buscar, traduzir_status as marca_status`
2. Inicialização: `base_novamarca = []` junto às outras bases
3. Bloco de sync: `if "novamarca" in marcas_presentes` → chama `marca_buscar()`
4. Bloco de processamento: `elif marca == "novamarca"` → chama `marca_status()`

## Padrão de Matching (Fuzzy — desde 2026-05-19)

Todos os módulos usam `limpar_e_comparar_nomes(nome_cliente, nome_api)` de `modules/utils.py`.
A função aplica 3 estratégias em cascata:
1. Substring bidirecional nos tokens normalizados (fast path)
2. Token majority overlap (cobre padrão Fronius "Microgeração {Nome}")
3. `difflib.SequenceMatcher` ratio ≥ 0.75 (cobre grafias divergentes)

A normalização inclui: lowercase, remoção de acentos (unicodedata NFD), remoção de
stopwords (`ltda`, `me`, `microgeracao`, preposições).

**Não altere a assinatura** `traduzir_status(nome_cliente, lista_X)` — o `main.py` depende dela.

## Status Padronizados

Os únicos valores válidos para a coluna de status no Excel são:
- `"On-line"`
- `"Off-line"`
- `"Alarme"`

---

## [2026-05-19] — Refatoração: Fuzzy Matching centralizado

**Arquivo criado:** `modules/utils.py`
**Arquivos alterados:** `Fronius.py`, `Hypontech.py`, `Solplanet.py`, `Solis.py`, `Growatt.py`

**Problema:** Matching por substring pura gerava falsos negativos quando a API abreviava
nomes (ex: Fronius usa "Microgeração Adelson" para "ADELSON CARVALHO FERREIRA"), quando
havia acentos diferentes ou sufixos jurídicos (LTDA).

**Solução:** `modules/utils.py` com `limpar_e_comparar_nomes(nome_planilha, nome_api, threshold=0.75)`.
Todos os módulos importam e usam essa função no lugar da comparação inline.
Teste de regressão: `tests/test_fuzzy_matching.py` (20 casos, sem dependência de API).

---

## [2026-05-07] — Bug global: str(None) no campo marca (main.py)

**Arquivo alterado:** `main.py`

**Problema:** `marca = str(sheet.cell(...).value).strip().lower()` — quando a célula está vazia
(None), `str(None)` gera a string `"none"`, que é truthy e não é pulada pelo `if not marca: continue`.
Resultado: linha sem marca cai como "Marca não mapeada".

**Correção:** `str(sheet.cell(...).value or "").strip().lower()` — garante string vazia (falsy),
e a linha é corretamente ignorada.

**Impacto:** Afeta todas as marcas. Fix aplicado globalmente no `main.py`.
