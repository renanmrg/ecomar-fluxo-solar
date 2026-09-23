#!/usr/bin/env python3
"""Script para testar a conexão com o MySQL"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from modules.db import get_engine

try:
    print("🔄 Tentando conectar ao MySQL...")
    engine = get_engine()

    with engine.connect() as conn:
        result = conn.execute("SELECT 1")
        print("✅ Conexão com MySQL estabelecida com sucesso!")
        print(f"📊 Banco de dados: {engine.url.database}")
        print(f"🖥️  Host: {engine.url.host}:{engine.url.port}")
        print(f"👤 Usuário: {engine.url.username}")

except Exception as e:
    print(f"❌ Erro ao conectar: {e}")
    sys.exit(1)
