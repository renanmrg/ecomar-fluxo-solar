import os
import re
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import requests
from dotenv import load_dotenv

from modules.utils import limpar_e_comparar_nomes

env_path = Path(__file__).parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

# Smart Energy Platform (Canadian Solar / CSI)
#   https://sep-api.csisolar.com      -> China/Internacional (Brasil)
#   https://sep-api-eu.csisolar.com   -> EMEA
APP_ID     = os.getenv("CANADIAN_API_ID")
APP_SECRET = os.getenv("CANADIAN_API_SECRET")
BASE_URL   = os.getenv("CANADIAN_BASE_URL", "https://sep-api.csisolar.com").rstrip("/")
PAGE_SIZE  = 100
TIMEOUT    = 30
LOCAL_TZ   = ZoneInfo("America/Sao_Paulo")

# A doc mostra code=0 nos exemplos e 200 na tabela de status; aceita ambos.
OK_CODES = {0, 200}

# 1 Online, 2 Offline, 3 Alarme, 4 Falha, 5 Alarme customizado,
# 6 Conectando (usina recém-cadastrada, ainda sem dado), 7 Parcialmente offline
MAPA_STATUS = {
    1: "On-line",
    2: "Off-line",
    3: "Alarme",
    4: "Alarme",
    5: "Alarme",
    6: "Sem dados",
    7: "Alarme",
}


class CSIError(Exception):
    pass


def _check(resp):
    resp.raise_for_status()
    body = resp.json()
    if body.get("code") not in OK_CODES:
        raise CSIError(f"code={body.get('code')} msg={body.get('msg')}")
    return body.get("data")


def _autenticar(session):
    r = session.post(
        f"{BASE_URL}/open-api/user/authority",
        json={"appId": APP_ID, "appSecret": APP_SECRET},
        timeout=TIMEOUT,
    )
    token = (_check(r) or {}).get("accessToken")
    if not token:
        raise CSIError("accessToken não retornado")
    return token


def _listar_usinas(session):
    usinas, page = [], 1
    while True:
        r = session.get(
            f"{BASE_URL}/open-api/plant/pageV2",
            params={"page": page, "size": PAGE_SIZE},
            timeout=TIMEOUT,
        )
        data = _check(r) or {}
        registros = data.get("records") or []
        usinas.extend(registros)

        total_pages = data.get("totalPages") or 1
        if page >= total_pages or not registros:
            break
        page += 1
        time.sleep(0.2)  # evita estourar rate limit
    return usinas


# ─── COLETA DE DADOS ─────────────────────────────────────────────────────────

def buscar_dados_completos():
    """Autentica e retorna a lista crua de usinas (pageV2, todas as páginas)."""
    if not APP_ID or not APP_SECRET:
        print("[Canadian] CANADIAN_API_ID/CANADIAN_API_SECRET não configurados. Abortando busca.")
        return []

    s = requests.Session()
    s.headers.update({"Accept-Language": "pt-BR"})

    try:
        token = _autenticar(s)
        s.headers["Authorization"] = f"Bearer {token}"
        usinas = _listar_usinas(s)
    except (requests.RequestException, CSIError, ValueError) as e:
        print(f"[Canadian] Erro ao buscar usinas: {e}")
        return []

    print(f"[Canadian] Cache pronto: {len(usinas)} usinas carregadas.")
    return usinas


def _para_horario_local(texto):
    """
    Converte lastReportTime ("2026-10-02 19:40:11 UTC+08:00") para horário local,
    mesmo formato dos demais módulos.
    """
    if not texto:
        return ""
    m = re.match(
        r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\s*(?:UTC([+-])(\d{2}):(\d{2}))?",
        str(texto).strip(),
    )
    if not m:
        return str(texto)
    dt = datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S")
    if m.group(2):
        offset = timedelta(hours=int(m.group(3)), minutes=int(m.group(4)))
        if m.group(2) == "-":
            offset = -offset
        dt = dt.replace(tzinfo=timezone(offset))
    else:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(LOCAL_TZ).strftime("%d/%m/%Y %H:%M:%S")


# ─── TRADUÇÃO DE STATUS ───────────────────────────────────────────────────────

def traduzir_status(nome_cliente, lista_canadian):
    """
    Localiza a usina pelo nome e retorna (status, last_update, etoday, e_month).

    A pageV2 não expõe geração mensal — e_month volta sempre None.
    """
    for usina in lista_canadian:
        nome_api = usina.get("plantName") or ""

        if limpar_e_comparar_nomes(nome_cliente, nome_api):
            status      = MAPA_STATUS.get(usina.get("status"), "Sem dados")
            last_update = _para_horario_local(usina.get("lastReportTime"))
            etoday      = usina.get("dayElectric")
            etoday      = round(float(etoday), 2) if etoday not in (None, "") else None
            return status, last_update, etoday, None

    return "Não encontrado", "", None, None
