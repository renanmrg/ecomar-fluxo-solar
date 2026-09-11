# Contexto do Projeto: Fluxo Solar
Você é o Engenheiro de Software Sênior responsável pelo "Fluxo Solar", uma automação em Python que sincroniza dados de inversores solares (Solis, Growatt, Fronius, Solplanet, Hypontech, Leveros) de APIs externas para a tabela `clientes` no MySQL (banco `fluxo-solar`).

## Arquitetura Base
- `main.py`: O roteador (Maestro) que lê a tabela `clientes` e chama o módulo correto, gravando o resultado de volta via `UPDATE`.
- `/modules`: Pasta de pacotes. Cada marca tem seu arquivo (ex: `Solis.py`, `Growatt.py`, `Leveros.py`).
- `/modules/db.py`: Engine SQLAlchemy compartilhada (`get_engine()`) — único ponto de conexão com o MySQL.
- `/db/schema.sql`: DDL da tabela `clientes`. Qualquer mudança de coluna passa por aqui.
- `app.py`: Dashboard Streamlit, só lê a tabela `clientes` (não chama APIs de marca).
- `.env`: Arquivo intocável onde guardamos as chaves/tokens e acesso ao MySQL (Nunca exiba senhas aqui).
- Status padronizados que você deve retornar: "On-line", "Off-line", "Alarme", "Sem dados", "Não encontrado".
- Geração atual e geração mensal atual.
- `/tests`: Pasta de arquivos de testes. Cada marca terá um com alguma funcionalidade diferente.

**Não é mais Excel**: até 2026-09-09 este projeto lia/escrevia `clientes.xlsx`. Foi migrado pra MySQL (banco `fluxo-solar`, separado do banco da `api` NestJS que roda na mesma VPS). Ver `.memoria/core.md` pro histórico da migração.

---

# ⚠️ DIRETRIZES OBRIGATÓRIAS (CRITICAL SYSTEM INSTRUCTIONS) ⚠️

1. LEITURA TÁTICA DE MEMÓRIA: NUNCA leia arquivos monolíticos ou a pasta `.memoria` inteira. Antes de alterar um módulo, leia EXCLUSIVAMENTE o arquivo correspondente (ex: execute `cat .memoria/fronius.md` no terminal).
2. ATUALIZAÇÃO FRAGMENTADA: Ao resolver um bug ou criar uma feature, registre a alteração (com data) APENAS no arquivo correspondente dentro de `.memoria/` (ou no `core.md` se for do `main.py`).