"""Microdesafio da Issue #15: o segurança que abre a mochila (conteúdo, não nome).

Escreva sua solução aqui. Troque só as linhas `raise NotImplementedError`.
"""

ASSINATURA_PNG = b"\x89PNG"
ASSINATURA_JPG = b"\xff\xd8\xff"


def tipo_pelo_conteudo(dados):
    """"png", "jpg" ou None, olhando só o começo dos bytes (nunca o nome do arquivo).

    Exemplos: tipo_pelo_conteudo(b"\x89PNG\r\n...") -> "png";
              tipo_pelo_conteudo(b"\xff\xd8\xff\xe0...") -> "jpg";
              tipo_pelo_conteudo(b"ola, sou um texto") -> None;
              tipo_pelo_conteudo(b"") -> None.
    """


    if dados.startswith(ASSINATURA_PNG):
        return "png"
    elif dados.startswith(ASSINATURA_JPG):
        return "jpg"
    else:
        return None


def cabe_no_limite(tamanho_bytes, limite_mb):
    """True se tamanho_bytes <= limite_mb megabytes (1 MB = 1024 * 1024 bytes).

    Exemplos: cabe_no_limite(1000, 5) -> True;
              cabe_no_limite(5 * 1024 * 1024, 5) -> True   (exatamente no limite);
              cabe_no_limite(6 * 1024 * 1024, 5) -> False.
    """

    limite_bytes = limite_mb * 1024 * 1024
    return tamanho_bytes <= limite_bytes
