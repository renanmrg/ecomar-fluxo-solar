import os
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import requests
from dotenv import load_dotenv

from modules.utils import limpar_e_comparar_nomes

env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

API_KEY  = os.getenv("LEVERUS_API_KEY")
BASE_URL = os.getenv("LEVERUS_BASE_URL", "https://api-solar.cloudmrg.win:8443")
ENDPOINT = "/api/v1/plants"
LOCAL_TZ = ZoneInfo("America/Sao_Paulo")


# ─── COLETA DE DADOS ─────────────────────────────────────────────────────────

def buscar_dados_completos():
    """Uma chamada, todas as usinas. Retorna a lista crua da API Leverus."""
    if not API_KEY:
        print("[Leverus] LEVERUS_API_KEY não configurada. Abortando busca.")
        return []

    try:
        r = requests.get(
            f"{BASE_URL}{ENDPOINT}",
            headers={"X-API-Key": API_KEY},
            timeout=15,
        )
    except Exception as e:
        print(f"[Leverus] Erro de conexão: {e}")
        return []

    if r.status_code == 401:
        print("[Leverus] Chave de API inválida ou ausente. Conferir o .env.")
        return []
    if r.status_code == 402:
        print("[Leverus] Conta suspensa por pagamento. Não é erro técnico — avisar o responsável.")
        return []
    if r.status_code == 500:
        print("[Leverus] Erro no servidor da Leverus. Tentar novamente mais tarde.")
        return []

    try:
        r.raise_for_status()
    except Exception as e:
        print(f"[Leverus] Erro ao buscar usinas: {e}")
        return []

    todas = r.json()
    print(f"[Leverus] Cache pronto: {len(todas)} usinas carregadas.")
    return todas


def _para_horario_local(iso_utc):
    """Converte last_update (ISO 8601 UTC) para horário local, mesmo formato dos demais módulos."""
    if not iso_utc:
        return ""
    dt_utc = datetime.fromisoformat(iso_utc.replace("Z", "+00:00")).astimezone(timezone.utc)
    dt_local = dt_utc.astimezone(LOCAL_TZ)
    return dt_local.strftime("%d/%m/%Y %H:%M:%S")


# ─── TRADUÇÃO DE STATUS ───────────────────────────────────────────────────────

def traduzir_status(nome_cliente, lista_leverus):
    """
    Localiza a usina pelo nome e retorna (status, last_update, etoday, e_month).

    O campo 'status' da API Leverus já vem no padrão do Fluxo Solar
    (On-line / Off-line / Alarme / Sem dados) — não precisa traduzir.
    """
    for usina in lista_leverus:
        nome_api = usina.get("plant_name") or ""

        if limpar_e_comparar_nomes(nome_cliente, nome_api):
            status      = usina.get("status") or "Sem dados"
            last_update = _para_horario_local(usina.get("last_update"))
            etoday      = usina.get("etoday")
            e_month     = usina.get("e_month")
            return status, last_update, etoday, e_month

    return "Não encontrado", "", None, None
