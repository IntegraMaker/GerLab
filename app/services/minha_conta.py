"""Alterar a própria senha em "Minha conta" (SPEC-02 RF-027, UC20; Issue #12).

Nenhuma função faz commit: quem chama (a rota) confirma tudo de uma vez.
"""
from app.services.recuperacao import validar_nova_senha


def alterar_senha(usuario, senha_atual, nova, confirmacao):
    """Troca a senha. Devolve {campo: [mensagens]}; {} quer dizer que trocou.

    Senha atual errada ou nova senha recusada → nada muda.
    Ao trocar, todas as sessões caem (sessao_versao + 1). A rota renova o
    cookie de quem está trocando, para essa sessão continuar valendo.
    """
    if not usuario.verificar_senha(senha_atual or ""):
        return {"senha_atual": ["A senha atual está incorreta."]}

    erros = validar_nova_senha(usuario, nova or "", confirmacao or "")
    if erros:
        return erros

    usuario.definir_senha(nova)
    usuario.encerrar_sessoes()
    return {}
