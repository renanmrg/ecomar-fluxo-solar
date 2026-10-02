from sqlalchemy import text

from modules.db import get_engine
from modules.Solis import buscar_dados_completos as solis_buscar, traduzir_status as solis_status
from modules.Growatt import buscar_dados_completos as growatt_buscar, traduzir_status as growatt_status
from modules.Fronius import buscar_dados_completos as fronius_buscar, traduzir_status as fronius_status
from modules.Solplanet import buscar_dados_completos as solplanet_buscar, traduzir_status as solplanet_status
from modules.Hypontech import buscar_dados_completos as hypontech_buscar, traduzir_status as hypontech_status
from modules.Leveros import buscar_dados_completos as leveros_buscar, traduzir_status as leveros_status
from modules.Canadian import buscar_dados_completos as canadian_buscar, traduzir_status as canadian_status

SEP = "─" * 50


def _log(mensagem):
    print(f"  {mensagem}")


def main():
    engine = get_engine()

    # ── Abertura da base ──────────────────────────────────────
    print(f"\n{SEP}")
    print("  SINCRONIZADOR DE STATUS DE USINAS")
    print(SEP)

    try:
        with engine.connect() as conn:
            clientes = conn.execute(
                text("SELECT id, nome, marca FROM clientes")
            ).mappings().all()
        _log(f"Base 'fluxo-solar' carregada: {len(clientes)} clientes.")
    except Exception as e:
        _log(f"[ERRO] Não foi possível conectar ao MySQL: {e}")
        return

    # ── Detecção de marcas presentes ─────────────────────────
    marcas_presentes = {
        str(c["marca"]).strip().lower() for c in clientes if c["marca"]
    }

    # ── Sincronização com as APIs ─────────────────────────────
    print(f"\n{SEP}")
    print("  ETAPA 1 — Sincronização com APIs")
    print(SEP)

    base_solis = []
    base_growatt = []
    base_fronius = []
    base_solplanet = []
    base_hypontech = []
    base_leveros = []
    base_canadian = []

    if "solis" in marcas_presentes:
        _log("Conectando ao SolisCloud...")
        try:
            base_solis = solis_buscar()
            _log(f"Solis: {len(base_solis)} usinas carregadas.")
        except Exception as e:
            _log(f"[ERRO] Falha ao buscar Solis: {e}")

    if "fronius" in marcas_presentes:
        _log("Conectando ao Fronius Solar.web (status + geração por usina)...")
        try:
            base_fronius = fronius_buscar()
            _log(f"Fronius: {len(base_fronius)} usinas prontas (status, etoday, e_month).")
        except Exception as e:
            _log(f"[ERRO] Falha ao buscar Fronius: {e}")

    if "solplanet" in marcas_presentes:
        _log("Conectando ao Solplanet...")
        try:
            base_solplanet = solplanet_buscar()
            _log(f"Solplanet: {len(base_solplanet)} usinas carregadas.")
        except Exception as e:
            _log(f"[ERRO] Falha ao buscar Solplanet: {e}")

    if "hypontech" in marcas_presentes:
        _log("Conectando ao Hypontech...")
        try:
            base_hypontech = hypontech_buscar()
            _log(f"Hypontech: {len(base_hypontech)} usinas carregadas.")
        except Exception as e:
            _log(f"[ERRO] Falha ao buscar Hypontech: {e}")

    if "growatt" in marcas_presentes:
        _log("Conectando ao Growatt OpenAPI...")
        try:
            base_growatt = growatt_buscar()
            _log(f"Growatt: {len(base_growatt)} usinas carregadas.")
        except Exception as e:
            _log(f"[ERRO] Falha ao buscar Growatt: {e}")

    if "leveros" in marcas_presentes:
        _log("Conectando à API Leveros...")
        try:
            base_leveros = leveros_buscar()
            _log(f"Leveros: {len(base_leveros)} usinas carregadas.")
        except Exception as e:
            _log(f"[ERRO] Falha ao buscar Leveros: {e}")

    if "canadian" in marcas_presentes:
        _log("Conectando à Smart Energy Platform (Canadian)...")
        try:
            base_canadian = canadian_buscar()
            _log(f"Canadian: {len(base_canadian)} usinas carregadas.")
        except Exception as e:
            _log(f"[ERRO] Falha ao buscar Canadian: {e}")

    # ── Processamento e salvamento ─────────────────────────────
    print(f"\n{SEP}")
    print("  ETAPA 2 — Processamento e salvamento")
    print(SEP)

    total_linhas = len(clientes)
    processados = 0

    with engine.begin() as conn:
        for cliente in clientes:
            nome = cliente["nome"]
            marca = str(cliente["marca"] or "").strip().lower()

            if not nome or not marca:
                continue

            if marca == "solis":
                status, last_update, etoday, e_month = solis_status(nome, base_solis)
            elif marca == "fronius":
                status, last_update, etoday, e_month = fronius_status(nome, base_fronius)
            elif marca == "solplanet":
                status, last_update, etoday, e_month = solplanet_status(nome, base_solplanet)
            elif marca == "hypontech":
                status, last_update, etoday, e_month = hypontech_status(nome, base_hypontech)
            elif marca == "growatt":
                status, last_update, etoday, e_month = growatt_status(nome, base_growatt)
            elif marca == "leveros":
                status, last_update, etoday, e_month = leveros_status(nome, base_leveros)
            elif marca == "canadian":
                status, last_update, etoday, e_month = canadian_status(nome, base_canadian)
            else:
                status, last_update, etoday, e_month = "Marca não mapeada", "", None, None

            # Alguns módulos (ex. Growatt) usam "" como sentinela de "sem dado"
            # em vez de None — normaliza pra não quebrar as colunas DECIMAL.
            etoday_db = None if etoday in (None, "") else etoday
            e_month_db = None if e_month in (None, "") else e_month

            try:
                conn.execute(
                    text(
                        """
                        UPDATE clientes
                        SET status = :status,
                            ultima_atualizacao = :ultima_atualizacao,
                            geracao_hoje_kwh = :etoday,
                            geracao_mensal_kwh = :e_month,
                            updated_at = NOW()
                        WHERE id = :id
                        """
                    ),
                    {
                        "status": status,
                        "ultima_atualizacao": last_update or None,
                        "etoday": etoday_db,
                        "e_month": e_month_db,
                        "id": cliente["id"],
                    },
                )
                processados += 1
            except Exception as e:
                _log(f"[ERRO] Cliente '{nome}' (id={cliente['id']}): {e}")

    _log(f"{processados}/{total_linhas} clientes processados.")
    print(f"\n{SEP}\n")


if __name__ == "__main__":
    main()
