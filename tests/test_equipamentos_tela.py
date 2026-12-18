"""Testes da Issue #16 (P-016), Etapa 1: telas de equipamento do Administrador
(SPEC-03 RF-007, RF-012 — foto, texto mantido no 413 e aviso "não fotografar pessoas")."""
import io
import os
import re
from decimal import Decimal

import pytest
from PIL import Image

from app.models import Categoria, Equipamento, Perfil, Sala, TipoCategoria, Usuario

SENHA = "Segredo123"
MB = 1024 * 1024


def _pessoa(banco, email, perfil):
    usuario = Usuario(nome="Pessoa", email=email, perfil=perfil, ativo=True, confirmado=True)
    usuario.definir_senha(SENHA)
    banco.session.add(usuario)
    banco.session.commit()
    return usuario


def _req(cliente, metodo, url, **kwargs):
    with cliente.application.app_context():
        return getattr(cliente, metodo)(url, **kwargs)


def _csrf(html):
    return re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html).group(1)


def _postar(cliente, url, dados, pagina=None):
    csrf = _csrf(_req(cliente, "get", pagina or url).get_data(as_text=True))
    return _req(cliente, "post", url, data={**dados, "csrf_token": csrf},
                content_type="multipart/form-data")


def _texto(resposta):
    return resposta.get_data(as_text=True)


def _entrar(app, banco, email, perfil):
    _pessoa(banco, email, perfil)
    cliente = app.test_client()
    resposta = _postar(cliente, "/entrar", {"email": email, "senha": SENHA})
    assert resposta.status_code == 302
    return cliente


def _png():
    saida = io.BytesIO()
    Image.new("RGB", (30, 20), (10, 120, 40)).save(saida, format="PNG")
    return saida.getvalue()


def _equipamentos(banco):
    banco.session.expire_all()
    return banco.session.execute(banco.select(Equipamento).order_by(Equipamento.id)).scalars().all()


@pytest.fixture
def pasta(app, tmp_path):
    app.config["IMAGEM_DIR"] = str(tmp_path)
    return tmp_path


@pytest.fixture
def cenario(banco):
    sala = Sala(nome="Lab 1", bloco="Bloco C", largura_m=Decimal("12"), comprimento_m=Decimal("8"))
    computador = Categoria(nome="Computador", tipo=TipoCategoria.EQUIPAMENTO, icone="pc-display")
    mouse = Categoria(nome="Mouse", tipo=TipoCategoria.PERIFERICO, icone="mouse")
    banco.session.add_all([sala, computador, mouse])
    banco.session.commit()
    return {"sala": sala.id, "computador": computador.id, "mouse": mouse.id}


@pytest.fixture
def adm(app, banco):
    return _entrar(app, banco, "adm@ifpb.edu.br", Perfil.ADMINISTRADOR)


def _novo(cliente, cenario, foto=None, **campos):
    dados = {"nome": "PC-01", "categoria": str(cenario["computador"]), "descricao": "i5, 16 GB",
             "localizacao": "Bancada 3", "observacoes": "Teclado novo"}
    dados.update(campos)
    if foto is not None:
        dados["foto"] = (io.BytesIO(foto), "foto.png")
    return _postar(cliente, f"/admin/salas/{cenario['sala']}/equipamentos/novo", dados)


# --- Acesso e página da sala ---------------------------------------------------------------

@pytest.mark.parametrize("perfil", [Perfil.ESTUDANTE, Perfil.SERVIDOR])
def test_so_administrador_ve_a_pagina_da_sala_e_o_formulario(app, banco, cenario, perfil):
    cliente = _entrar(app, banco, "outro@ifpb.edu.br", perfil)
    assert _req(cliente, "get", f"/admin/salas/{cenario['sala']}").status_code == 403
    assert _req(cliente, "get", f"/admin/salas/{cenario['sala']}/equipamentos/novo").status_code == 403


def test_formulario_so_oferece_categorias_de_equipamento_e_avisa_sobre_pessoas(adm, cenario):
    html = _texto(_req(adm, "get", f"/admin/salas/{cenario['sala']}/equipamentos/novo"))
    assert "Computador" in html and "Mouse" not in html
    assert "Não fotografe pessoas" in html
    assert 'enctype="multipart/form-data"' in html


# --- Criar com foto ------------------------------------------------------------------------

def test_criar_com_foto_aparece_na_pagina_da_sala(adm, banco, cenario, pasta):
    resposta = _novo(adm, cenario, foto=_png())

    assert resposta.status_code == 302
    assert resposta.headers["Location"].endswith(f"/admin/salas/{cenario['sala']}")
    (equipamento,) = _equipamentos(banco)
    assert equipamento.foto and os.listdir(pasta) == [equipamento.foto]
    html = _texto(_req(adm, "get", f"/admin/salas/{cenario['sala']}"))
    assert "PC-01" in html and "Operacional" in html and f"/imagens/{equipamento.foto}" in html
    assert "1 de 200 equipamentos" in html


def test_criar_sem_foto_tambem_funciona(adm, banco, cenario, pasta):
    assert _novo(adm, cenario).status_code == 302
    assert _equipamentos(banco)[0].foto is None and os.listdir(pasta) == []


def test_categoria_de_periferico_pelo_formulario_e_recusada(adm, banco, cenario):
    resposta = _novo(adm, cenario, categoria=str(cenario["mouse"]))
    assert resposta.status_code == 400
    assert "Escolha uma categoria de equipamento." in _texto(resposta)
    assert _equipamentos(banco) == []


# --- Foto recusada: texto mantido (RF-012; SPEC-03 §8 cenário 4) -----------------------------

def test_foto_de_6_mb_da_413_e_mantem_o_texto(adm, banco, cenario, pasta):
    resposta = _novo(adm, cenario, foto=b"\0" * (6 * MB), nome="PC-Grande",
                     observacoes="Texto que não pode sumir")

    assert resposta.status_code == 413
    html = _texto(resposta)
    assert "Foto grande demais" in html and "5 MB" in html
    assert 'value="PC-Grande"' in html and "Texto que não pode sumir" in html
    assert _equipamentos(banco) == [] and os.listdir(pasta) == []


def test_arquivo_que_nao_e_imagem_da_400_e_mantem_o_texto(adm, banco, cenario, pasta):
    resposta = _novo(adm, cenario, foto=b"isto e texto", nome="PC-Texto")

    assert resposta.status_code == 400
    html = _texto(resposta)
    assert "Arquivo não aceito" in html and 'value="PC-Texto"' in html
    assert _equipamentos(banco) == [] and os.listdir(pasta) == []


def test_pedido_acima_de_20_mb_mostra_a_pagina_413_geral(adm, banco, cenario, pasta):
    resposta = _novo(adm, cenario, foto=b"\0" * (21 * MB))
    assert resposta.status_code == 413
    assert "Imagem grande demais" in _texto(resposta)
    assert _equipamentos(banco) == []


def test_folga_de_20_mb_vale_so_para_telas_com_foto(adm, cenario):
    """Outras telas continuam com o limite geral (~5 MB)."""
    resposta = _postar(adm, "/admin/salas/nova", {"nome": "X" * (6 * MB)},
                       pagina="/admin/salas/nova")
    assert resposta.status_code == 413


# --- Editar: trocar e remover a foto -------------------------------------------------------

def test_editar_troca_a_foto_e_apaga_a_antiga(adm, banco, cenario, pasta):
    _novo(adm, cenario, foto=_png())
    (equipamento,) = _equipamentos(banco)
    antiga = equipamento.foto

    url = f"/admin/equipamentos/{equipamento.id}/editar"
    resposta = _postar(adm, url, {"nome": "PC-01", "categoria": str(cenario["computador"]),
                                  "foto": (io.BytesIO(_png()), "nova.png")})

    assert resposta.status_code == 302
    (equipamento,) = _equipamentos(banco)
    assert equipamento.foto != antiga and os.listdir(pasta) == [equipamento.foto]


def test_editar_remove_a_foto(adm, banco, cenario, pasta):
    _novo(adm, cenario, foto=_png())
    (equipamento,) = _equipamentos(banco)
    url = f"/admin/equipamentos/{equipamento.id}/editar"
    assert "Remover a foto atual" in _texto(_req(adm, "get", url))

    resposta = _postar(adm, url, {"nome": "PC-01", "categoria": str(cenario["computador"]),
                                  "remover_foto": "y"})

    assert resposta.status_code == 302
    assert _equipamentos(banco)[0].foto is None and os.listdir(pasta) == []


def test_editar_com_foto_grande_mantem_texto_e_foto_antiga(adm, banco, cenario, pasta):
    _novo(adm, cenario, foto=_png())
    (equipamento,) = _equipamentos(banco)
    antiga = equipamento.foto

    resposta = _postar(adm, f"/admin/equipamentos/{equipamento.id}/editar",
                       {"nome": "Nome novo", "categoria": str(cenario["computador"]),
                        "foto": (io.BytesIO(b"\0" * (6 * MB)), "g.png")})

    assert resposta.status_code == 413 and 'value="Nome novo"' in _texto(resposta)
    (equipamento,) = _equipamentos(banco)
    assert equipamento.nome == "PC-01" and equipamento.foto == antiga
    assert os.listdir(pasta) == [antiga]


def test_equipamento_inexistente_da_404(adm, banco, cenario):
    assert _req(adm, "get", "/admin/equipamentos/999/editar").status_code == 404
    assert _req(adm, "get", "/admin/salas/999").status_code == 404
