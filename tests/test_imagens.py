"""Testes da Issue #15 (P-015): serviço de upload de imagens (SPEC-03 RF-012, RN-005).

Ainda não existe tela com foto (chega na #16). Por isso o envio é testado por uma
rota que só existe aqui, durante o pytest, e chama o serviço de verdade
(decisão da Issue #15).
"""
import io
import os
import re

import pytest
from flask import request
from PIL import Image

from app.domain.erros import ImagemGrandeDemais, ImagemInvalida
from app.extensions import csrf
from app.models import Perfil, Usuario
from app.services import imagens

SENHA = "Segredo123"
MB = 1024 * 1024
NOME_ALEATORIO = re.compile(r"[0-9a-f]{32}\.(jpg|png)")


# --- Ajudantes ------------------------------------------------------------------------

def _foto(formato="PNG", tamanho=(40, 20), exif=True, orientacao=None):
    """Cria uma imagem na memória, com EXIF "pessoal" (celular e GPS) se pedido."""
    imagem = Image.new("RGB", tamanho, (200, 30, 30))
    dados = Image.Exif()
    if exif:
        dados[0x010F] = "MarcaDoCelular"      # Make
        dados[0x0110] = "CelularSecreto"      # Model
        dados[0x8825] = {1: "S", 2: (7.0, 7.0, 0.0)}   # GPS (latitude)
    if orientacao:
        dados[0x0112] = orientacao            # Orientation
    saida = io.BytesIO()
    imagem.save(saida, format=formato, exif=dados.tobytes())
    return saida.getvalue()


@pytest.fixture
def pasta(app, tmp_path):
    """Cada teste grava numa pasta temporária própria (nunca no volume real)."""
    app.config["IMAGEM_DIR"] = str(tmp_path)
    return tmp_path


@pytest.fixture
def envio(app, pasta):
    """Rota de envio SÓ DE TESTE: recebe o campo "foto" e chama imagens.salvar()."""
    @csrf.exempt
    def _enviar():
        return imagens.salvar(request.files["foto"]), 201

    app.add_url_rule("/_teste/enviar", "teste_enviar", _enviar, methods=["POST"])
    cliente = app.test_client()

    def enviar(conteudo, nome_arquivo="foto.png"):
        return cliente.post("/_teste/enviar", content_type="multipart/form-data",
                            data={"foto": (io.BytesIO(conteudo), nome_arquivo)})
    return enviar


def _arquivos(pasta):
    return sorted(os.listdir(pasta))


# --- Teste obrigatório 1: PNG válido gravado sem EXIF e com nome aleatório --------------

def test_png_valido_gravado_sem_exif_e_com_nome_aleatorio(envio, pasta):
    original = _foto("PNG")
    assert b"CelularSecreto" in original                     # o EXIF estava lá

    resposta = envio(original, "minha foto.png")

    assert resposta.status_code == 201
    nome = resposta.get_data(as_text=True)
    assert NOME_ALEATORIO.fullmatch(nome) and nome.endswith(".png")
    assert _arquivos(pasta) == [nome]                         # o nome original não é usado
    gravado = (pasta / nome).read_bytes()
    assert b"CelularSecreto" not in gravado and b"MarcaDoCelular" not in gravado
    with Image.open(io.BytesIO(gravado)) as imagem:
        assert imagem.format == "PNG" and imagem.size == (40, 20)
        assert len(imagem.getexif()) == 0 and "exif" not in imagem.info


def test_jpg_tambem_perde_o_exif_e_fica_em_pe(envio, pasta):
    # Orientação 6 = "foto tirada com o celular deitado": tem de ser girada antes.
    resposta = envio(_foto("JPEG", tamanho=(40, 20), orientacao=6), "foto.jpg")

    assert resposta.status_code == 201
    nome = resposta.get_data(as_text=True)
    assert nome.endswith(".jpg")
    with Image.open(pasta / nome) as imagem:
        assert imagem.size == (20, 40)                        # girada
        assert len(imagem.getexif()) == 0


def test_mesma_foto_duas_vezes_gera_dois_nomes(envio, pasta):
    a = envio(_foto()).get_data(as_text=True)
    b = envio(_foto()).get_data(as_text=True)
    assert a != b and len(_arquivos(pasta)) == 2


def test_png_renomeado_para_jpg_e_aceito_pelo_conteudo(envio, pasta):
    resposta = envio(_foto("PNG"), "foto.jpg")
    assert resposta.status_code == 201
    assert resposta.get_data(as_text=True).endswith(".png")   # vale o conteúdo, não o nome


# --- Teste obrigatório 2: texto renomeado .png → 400 -------------------------------------

@pytest.mark.parametrize("conteudo", [
    b"isto e um texto qualquer, nao uma imagem",
    b"",                                                       # arquivo vazio
    _foto("PNG")[:60],                                         # PNG cortado no meio
    _foto("GIF", exif=False),                                  # imagem, mas formato não aceito
])
def test_arquivo_que_nao_e_jpg_nem_png_da_400(envio, pasta, conteudo):
    resposta = envio(conteudo, "foto.png")

    assert resposta.status_code == 400
    html = resposta.get_data(as_text=True)
    assert "Arquivo não aceito" in html and "JPG ou PNG" in html and "5 MB" in html
    assert _arquivos(pasta) == []                             # nada gravado


# --- Teste obrigatório 3: 6 MB → 413 --------------------------------------------------

def test_envio_de_6_mb_da_413(envio, pasta):
    resposta = envio(b"\0" * (6 * MB), "grande.png")

    assert resposta.status_code == 413
    html = resposta.get_data(as_text=True)
    assert "Imagem grande demais" in html and "JPG ou PNG" in html and "5 MB" in html
    assert _arquivos(pasta) == []


def test_arquivo_logo_acima_de_5_mb_e_barrado_pelo_servico(app, pasta):
    """O pedido cabe na folga do MAX_CONTENT_LENGTH, mas a foto passa de 5 MB."""
    with app.app_context():
        with pytest.raises(ImagemGrandeDemais):
            imagens.salvar(io.BytesIO(b"\0" * (5 * MB + 1)))
        with pytest.raises(ImagemInvalida):                   # 5 MB certinho passa do tamanho,
            imagens.salvar(io.BytesIO(b"\0" * (5 * MB)))      # mas não é imagem
    assert _arquivos(pasta) == []


def test_413_em_pedido_htmx_vira_aviso(envio, app, pasta):
    cliente = app.test_client()
    resposta = cliente.post("/_teste/enviar", headers={"HX-Request": "true"},
                            content_type="multipart/form-data",
                            data={"foto": (io.BytesIO(b"\0" * (6 * MB)), "g.png")})
    assert resposta.status_code == 413
    assert resposta.headers["HX-Retarget"] == "#avisos"
    assert 'data-erro="413"' in resposta.get_data(as_text=True)


# --- Teste obrigatório 4: rota de imagem sem login → redireciona ao login ----------------

def _pessoa(banco, email="bia@academico.ifpb.edu.br"):
    usuario = Usuario(nome="Bia", email=email, perfil=Perfil.ESTUDANTE, ativo=True, confirmado=True)
    usuario.definir_senha(SENHA)
    banco.session.add(usuario)
    banco.session.commit()


def _entrar(app, email="bia@academico.ifpb.edu.br"):
    cliente = app.test_client()
    with app.app_context():
        html = cliente.get("/entrar").get_data(as_text=True)
    csrf_token = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html).group(1)
    with app.app_context():
        resposta = cliente.post("/entrar", data={"email": email, "senha": SENHA,
                                                 "csrf_token": csrf_token})
    assert resposta.status_code == 302
    return cliente


@pytest.fixture
def gravada(app, pasta):
    with app.app_context():
        return imagens.salvar(io.BytesIO(_foto()))


def test_imagem_sem_login_redireciona_ao_login(app, banco, gravada):
    resposta = app.test_client().get(f"/imagens/{gravada}")
    assert resposta.status_code == 302 and "/entrar" in resposta.headers["Location"]


def test_imagem_com_login_e_mostrada_sem_cache_compartilhado(app, banco, gravada):
    _pessoa(banco)
    cliente = _entrar(app)
    with app.app_context():
        resposta = cliente.get(f"/imagens/{gravada}")
    assert resposta.status_code == 200 and resposta.mimetype == "image/png"
    assert "private" in resposta.headers["Cache-Control"]
    assert resposta.headers["X-Content-Type-Options"] == "nosniff"


@pytest.mark.parametrize("nome", [
    "0" * 32 + ".png",            # formato certo, mas não existe
    "..%2Fconfig.py",             # tentativa de sair da pasta
    "foto.png",                   # nome que o serviço nunca cria
])
def test_nome_inexistente_ou_estranho_da_404(app, banco, gravada, nome):
    _pessoa(banco)
    cliente = _entrar(app)
    with app.app_context():
        assert cliente.get(f"/imagens/{nome}").status_code == 404
