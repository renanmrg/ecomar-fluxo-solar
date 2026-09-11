-- Schema do banco `fluxo-solar` — roda uma vez, na criação do banco.
-- Ver .memoria/core.md (migração Excel -> MySQL) para o histórico dessa decisão.

CREATE TABLE IF NOT EXISTS clientes (
  id                  INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  nome                VARCHAR(160) NOT NULL,
  endereco            VARCHAR(200) NULL,
  numero_endereco     VARCHAR(100) NULL,       -- texto livre: planilha original mistura número de casa, telefone e observações nessa coluna
  kit                 VARCHAR(200) NULL,
  cidade              VARCHAR(120) NULL,
  marca               VARCHAR(40)  NOT NULL,
  identificador       VARCHAR(80)  NULL,      -- reservado p/ nº de série/id externo por marca, se um dia sair do fuzzy-match
  status              VARCHAR(20)  NOT NULL DEFAULT 'Sem dados',
  -- VARCHAR (não DATETIME): cada marca retorna last_update num formato de texto
  -- diferente (Solis "%d/%m/%Y %H:%M", Growatt já "YYYY-MM-DD HH:MM:SS", outras
  -- cruas da API) — nunca foi normalizado, só era jogado numa célula do Excel.
  ultima_atualizacao  VARCHAR(40)  NULL,
  geracao_hoje_kwh    DECIMAL(10,2) NULL,
  geracao_mensal_kwh  DECIMAL(10,2) NULL,
  created_at          DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at          DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_marca (marca)
);
