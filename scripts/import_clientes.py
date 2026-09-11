"""
Importa a base real de clientes (clientes.xlsx do José) para a tabela `clientes`.

Uso:
    python scripts/import_clientes.py /caminho/para/clientes.xlsx

Espera as colunas (nessa ordem, linha 1 = cabeçalho):
    Nome | ENDEREÇO | numero | Kit | Cidade | Marca inversor

Idempotente: apaga o conteúdo atual de `clientes` antes de importar (a tabela
antes disso só tem, no máximo, linhas de teste manual).
"""
import sys

import openpyxl
from sqlalchemy import text

from modules.db import get_engine


def importar(caminho_xlsx: str) -> None:
    wb = openpyxl.load_workbook(caminho_xlsx, data_only=True)
    ws = wb.active

    linhas = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        nome = row[0]
        if not nome or not str(nome).strip():
            continue
        endereco, numero, kit, cidade, marca = row[1], row[2], row[3], row[4], row[5]
        linhas.append(
            {
                "nome": str(nome).strip(),
                "endereco": str(endereco).strip() if endereco else None,
                "numero_endereco": str(numero).strip() if numero else None,
                "kit": str(kit).strip() if kit else None,
                "cidade": str(cidade).strip() if cidade else None,
                "marca": str(marca).strip().lower() if marca else None,
            }
        )

    print(f"{len(linhas)} clientes lidos da planilha.")

    engine = get_engine()
    with engine.begin() as conn:
        apagados = conn.execute(text("DELETE FROM clientes")).rowcount
        print(f"{apagados} linha(s) antiga(s) removida(s) (teste manual, se houver).")

        conn.execute(
            text(
                """
                INSERT INTO clientes (nome, endereco, numero_endereco, kit, cidade, marca)
                VALUES (:nome, :endereco, :numero_endereco, :kit, :cidade, :marca)
                """
            ),
            linhas,
        )

    print(f"{len(linhas)} clientes importados com sucesso.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Uso: python scripts/import_clientes.py /caminho/para/clientes.xlsx")
        sys.exit(1)
    importar(sys.argv[1])
