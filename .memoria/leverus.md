# .memoria/leverus.md — Integração Leverus (modules/Leverus.py)

## Origem

Leverus é a marca/stick próprio do responsável pelo Fluxo Solar (não é um fabricante terceiro como Solis/Growatt/etc.). O fluxo físico é:

```
inversor --(RS485)--> stick Wi-Fi (firmware customizado) --(HTTPS)--> api própria (NestJS/Prisma/MySQL) --(HTTPS)--> Fluxo Solar
```

A `api` roda separada (repo próprio `api/`), na mesma VPS onde o Fluxo Solar é implantado. **Não é alterada por este módulo** — Leverus só consome o endpoint que ela já expõe.

Esse módulo foi portado do protótipo isolado `fluxo-solar-leveros` (repo separado, sem Excel, que consumia a mesma API ao vivo pra validar a integração antes de entrar no Fluxo Solar principal).

## Contrato do módulo

```python
def buscar_dados_completos() -> list: ...   # GET {LEVERUS_BASE_URL}/api/v1/plants, header X-API-Key
def traduzir_status(nome: str, base: list) -> tuple: ...  # (status, last_update, etoday, e_month)
```

- Uma chamada só busca **todas** as usinas da conta (não faz polling por usina).
- `status` já vem pronto no padrão do Fluxo Solar (`On-line`/`Off-line`/`Alarme`/`Sem dados`) — não traduzir, só repassar.
- `last_update` vem em UTC ISO 8601 (`Z`) — o módulo converte pra horário local (`America/Sao_Paulo`) antes de retornar, mesmo formato de exibição que os outros módulos.
- Matching de nome usa `modules.utils.limpar_e_comparar_nomes`, igual todos os outros.
- Erros HTTP: 401 chave inválida/ausente, 402 conta suspensa (não é erro técnico, avisar responsável), 500 erro no servidor (tentar depois). Qualquer um desses retorna lista vazia e loga, sem lançar exceção — `main.py` trata isso como "0 usinas carregadas", igual aos outros módulos quando falham.
- Campos `null` da API (comum em `e_month`/`etoday` no primeiro mês/dia de uma usina nova, ou `power_active_w`/`energy_total_kwh` quando o stick está há mais de 7 dias sem reportar) viram `None` sem quebrar.

## Configuração (`.env`)

```env
LEVERUS_API_KEY=
LEVERUS_BASE_URL=https://api-solar.cloudmrg.win:8443   # opcional, esse é o default
```

A chave é única por conta (empresa inteira), não uma por inversor.

## Cadastro de clientes

O `plant_name` é cadastrado manualmente do lado da `api` (não é auto-descoberto). Pra o matching funcionar, o nome do cliente na tabela `clientes` precisa corresponder (via fuzzy match) ao `plant_name` cadastrado na API — mesma lógica que já vale pras outras 5 marcas.

## Referência completa

Especificação original recebida (contrato de API, exemplos de payload, tabela de status/erros): `fluxo-solar-leveros/API_LEVERUS (1).md` — mantida no repo protótipo, não duplicada aqui.
