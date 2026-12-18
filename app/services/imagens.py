"""Imagens enviadas: equipamento, ocorrência e solicitação (SPEC-03 RF-012, RN-005; Issue #15).

Como o "guarda" trabalha:
1. Lê no máximo IMAGEM_MAX_MB (+1 byte, para saber se passou) → senão ImagemGrandeDemais (413).
2. Confere o CONTEÚDO com o Pillow, e não o nome do arquivo: só JPEG ou PNG.
   Texto renomeado para ".png" → ImagemInvalida (400). PNG renomeado ".jpg" é aceito.
3. Regrava a imagem do zero, sem EXIF (GPS, modelo do celular, data...) — LGPD, RNF-006.
   Antes, gira a foto conforme a orientação do EXIF, para ela não ficar "deitada".
4. Salva com nome aleatório (o nome original nunca é usado) em IMAGEM_DIR,
   fora de app/static. Quem mostra a imagem é a rota /imagens/<nome>, que exige login.

Este módulo não conhece Flask além da configuração: quem chama decide a resposta.
"""
import io
import os
import re
import secrets
import warnings

from flask import current_app
from PIL import Image, ImageOps, UnidentifiedImageError

from app.domain.erros import ImagemGrandeDemais, ImagemInvalida

# Formato que o Pillow reconhece pelo conteúdo → extensão com que gravamos.
EXTENSOES = {"JPEG": "jpg", "PNG": "png"}
QUALIDADE_JPEG = 90
_NOME_VALIDO = re.compile(r"[0-9a-f]{32}\.(jpg|png)")


def limite_bytes():
    return current_app.config["IMAGEM_MAX_MB"] * 1024 * 1024


def salvar(arquivo):
    """Valida, limpa e grava a imagem. Devolve o nome aleatório do arquivo gravado.

    `arquivo` é o que vem de request.files[...] (qualquer objeto com .read()).
    """
    limite = limite_bytes()
    dados = arquivo.read(limite + 1)
    if len(dados) > limite:
        raise ImagemGrandeDemais()
    if not dados:
        raise ImagemInvalida()

    imagem, formato = _abrir(dados)
    nome = f"{secrets.token_hex(16)}.{EXTENSOES[formato]}"
    pasta = current_app.config["IMAGEM_DIR"]
    os.makedirs(pasta, exist_ok=True)
    _gravar_sem_metadados(imagem, formato, os.path.join(pasta, nome))
    return nome


def nome_valido(nome):
    """Só nomes que o próprio salvar() cria (impede pedir "../config.py", por exemplo)."""
    return bool(_NOME_VALIDO.fullmatch(nome or ""))


def apagar(nome):
    """Apaga uma foto que deixou de ser usada (trocada ou removida). Chamar DEPOIS do commit.
    Nome estranho ou arquivo que já não existe: não faz nada."""
    if not nome_valido(nome):
        return
    try:
        os.remove(os.path.join(current_app.config["IMAGEM_DIR"], nome))
    except FileNotFoundError:
        pass


# --- Ajudantes ---------------------------------------------------------------------

def _abrir(dados):
    """Abre com o Pillow aceitando só JPEG e PNG. Imagem gigante em pixels
    (a "bomba de descompressão") também é recusada."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(dados), formats=list(EXTENSOES)) as original:
                original.load()                       # lê tudo: arquivo cortado dá erro aqui
                formato = original.format
                imagem = ImageOps.exif_transpose(original)   # cópia já "em pé"
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError,
            Image.DecompressionBombError, Image.DecompressionBombWarning):
        raise ImagemInvalida() from None
    return imagem, formato


def _gravar_sem_metadados(imagem, formato, caminho):
    """Grava só os pixels: o EXIF e os textos embutidos ficam para trás.
    Mantém apenas o que muda a aparência (transparência do PNG e perfil de cor)."""
    extras = {}
    if imagem.info.get("icc_profile"):
        extras["icc_profile"] = imagem.info["icc_profile"]
    if formato == "PNG" and "transparency" in imagem.info:
        extras["transparency"] = imagem.info["transparency"]
    if formato == "JPEG":
        extras["quality"] = QUALIDADE_JPEG

    imagem.info = {}
    imagem.getexif().clear()
    imagem.save(caminho, format=formato, **extras)
