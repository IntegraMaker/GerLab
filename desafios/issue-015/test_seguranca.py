"""Testes do microdesafio da Issue #15. NÃO ALTERE este arquivo."""
import pytest

from seguranca import cabe_no_limite, tipo_pelo_conteudo

MB = 1024 * 1024


@pytest.mark.parametrize("dados, esperado", [
    (b"\x89PNG\r\n\x1a\n" + b"resto da imagem", "png"),
    (b"\xff\xd8\xff\xe0" + b"resto da imagem", "jpg"),
    (b"ola, sou um texto renomeado para .png", None),
    (b"", None),
    (b"\x89PN", None),                 # cortado antes do fim da assinatura
    (b"GIF89a...", None),              # imagem, mas formato não aceito
])
def test_tipo_pelo_conteudo(dados, esperado):
    assert tipo_pelo_conteudo(dados) == esperado


@pytest.mark.parametrize("tamanho, limite, esperado", [
    (1000, 5, True),
    (5 * MB, 5, True),                 # exatamente no limite: cabe
    (5 * MB + 1, 5, False),            # um byte a mais: não cabe
    (6 * MB, 5, False),
    (2 * MB, 1, False),
])
def test_cabe_no_limite(tamanho, limite, esperado):
    assert cabe_no_limite(tamanho, limite) is esperado
