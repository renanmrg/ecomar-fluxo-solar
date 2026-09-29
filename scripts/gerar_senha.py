"""
Cria, altera ou remove usuários do login do dashboard (arquivo `usuarios.toml`).

Uso:
    python scripts/gerar_senha.py <usuario>            # cria ou troca a senha (pede a senha no terminal)
    python scripts/gerar_senha.py <usuario> --remover  # remove o usuário

Depois: commit + push de `usuarios.toml`. O deploy automático publica a mudança.
O arquivo guarda só o hash bcrypt da senha, nunca a senha em si.
"""
import getpass
import sys
import tomllib
from pathlib import Path

import bcrypt

USUARIOS_PATH = Path(__file__).parent.parent / "usuarios.toml"

CABECALHO = (
    "# Usuários do login do dashboard (app.py).\n"
    "# NÃO edite à mão: use `python scripts/gerar_senha.py <usuario>`.\n"
    "# Valores são hashes bcrypt, não senhas.\n\n"
)


def carregar() -> dict[str, str]:
    if not USUARIOS_PATH.exists():
        return {}
    with open(USUARIOS_PATH, "rb") as f:
        return tomllib.load(f).get("usuarios", {})


def salvar(usuarios: dict[str, str]) -> None:
    linhas = [CABECALHO, "[usuarios]\n"]
    for nome in sorted(usuarios):
        linhas.append(f'{nome} = "{usuarios[nome]}"\n')
    USUARIOS_PATH.write_text("".join(linhas), encoding="utf-8")


def ler_senha(prompt: str) -> str:
    """getpass esconde a digitação (não mostra nem asteriscos). Em terminais onde ele
    não funciona (ex.: Git Bash/mintty no Windows, sem console real), cai para input()."""
    if sys.stdin.isatty():
        return getpass.getpass(prompt)
    return input(prompt)


def main() -> None:
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    usuario = sys.argv[1].strip().lower()
    if not usuario.replace("_", "").replace("-", "").isalnum():
        print("Usuário deve ter só letras, números, '-' ou '_'.")
        sys.exit(1)

    usuarios = carregar()

    if "--remover" in sys.argv[2:]:
        if usuarios.pop(usuario, None) is None:
            print(f"Usuário '{usuario}' não existe.")
            sys.exit(1)
        salvar(usuarios)
        print(f"Usuário '{usuario}' removido.")
        return

    if sys.stdin.isatty():
        print("A senha NÃO aparece enquanto você digita. Digite normalmente e tecle Enter.")
    else:
        print("Atenção: este terminal não esconde a senha, ela vai aparecer na tela.")
    senha = ler_senha(f"Senha para '{usuario}': ")
    if len(senha) < 8:
        print("A senha precisa ter pelo menos 8 caracteres.")
        sys.exit(1)
    if ler_senha("Repita a senha: ") != senha:
        print("As senhas não conferem.")
        sys.exit(1)

    acao = "alterada" if usuario in usuarios else "criado"
    usuarios[usuario] = bcrypt.hashpw(senha.encode(), bcrypt.gensalt()).decode()
    salvar(usuarios)
    print(f"Usuário '{usuario}' {acao}. Agora faça commit e push de usuarios.toml.")


if __name__ == "__main__":
    main()
