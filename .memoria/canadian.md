# Canadian Solar (Smart Energy Platform / CSI)

## [2026-10-02] — Integração inicial no main.py

**Arquivos:** `modules/Canadian.py`, `main.py`

- API: `https://sep-api.csisolar.com` (override via `CANADIAN_BASE_URL`; EMEA = `sep-api-eu`).
- Auth: `POST /open-api/user/authority` com `{appId, appSecret}` → `accessToken` (Bearer).
  Credenciais no `.env`: `CANADIAN_API_ID`, `CANADIAN_API_SECRET` (antes estavam hardcoded no script — removido).
- Usinas: `GET /open-api/plant/pageV2?page=&size=100`, paginado por `totalPages`. Resposta OK = `code` 0 ou 200.
- Marca na tabela `clientes`: `canadian`. Match por `plantName` via `limpar_e_comparar_nomes`.
- Mapa de status: 1→On-line, 2→Off-line, 3/4/5/7→Alarme (alarme, falha, alarme custom, parcialmente offline),
  6 (Conectando, usina recém-cadastrada)→Sem dados.
- `lastReportTime` vem como `"2026-10-02 19:40:11 UTC+08:00"` → convertido p/ America/Sao_Paulo.
- `etoday` = `dayElectric`. **Geração mensal não exposta na pageV2** → `e_month` sempre None.
