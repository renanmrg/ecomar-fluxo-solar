import time
import tomllib
from pathlib import Path

import bcrypt
import streamlit as st

USUARIOS_PATH = Path(__file__).parent.parent / "usuarios.toml"


def carregar_usuarios() -> dict[str, str]:
    """Lê `usuarios.toml` ({usuario: hash_bcrypt}). Gerado por scripts/gerar_senha.py."""
    if not USUARIOS_PATH.exists():
        return {}
    with open(USUARIOS_PATH, "rb") as f:
        return tomllib.load(f).get("usuarios", {})


def senha_confere(usuario: str, senha: str) -> bool:
    hash_salvo = carregar_usuarios().get(usuario.strip().lower())
    if not hash_salvo:
        return False
    return bcrypt.checkpw(senha.encode(), hash_salvo.encode())


def exigir_login() -> None:
    """Mostra a tela de login e interrompe a página até o usuário se autenticar."""
    if st.session_state.get("usuario"):
        return

    _, centro, _ = st.columns([1, 1.2, 1])
    with centro:
        st.markdown("## ☀️ Fluxo Solar")
        with st.form("login"):
            usuario = st.text_input("Usuário")
            senha = st.text_input("Senha", type="password")
            entrar = st.form_submit_button("Entrar", use_container_width=True)

        if entrar:
            if senha_confere(usuario, senha):
                st.session_state["usuario"] = usuario.strip().lower()
                st.rerun()
            # Atraso fixo em tentativa errada: encarece força bruta.
            time.sleep(1.5)
            st.error("Usuário ou senha inválidos.")

    st.stop()


def botao_sair() -> None:
    if st.button("Sair"):
        st.session_state.pop("usuario", None)
        st.rerun()
