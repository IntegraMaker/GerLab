"""Testes da Issue #25 (P-025): registrar e ocultar ocorrência (SPEC-06 RF-015, UC08).

Obrigatórios: (1) ocorrência não muda status; (2) periférico de outro equipamento → recusado;
(3) ocorrência oculta some para Estudante e não é "última ocorrência".
"""
import io
import json
import os
from decimal import Decimal as D

import pytest
from PIL import Image

from app.domain.erros import ConflitoDeEstado
from app.models import (Categoria, Equipamento, LogEvento, Ocorrencia, Perfil, Periferico, Sala,
                        StatusEquipamento, TipoCategoria, Usuario)
from app.services import equipamentos, historico, layout, ocorrencias, perifericos
from tests.test_layout import HTMX, Tela


class Lab:
    """Lab 1 com PC-01 (Mouse USB) e PC-02 (Teclado). Ana é Administradora."""

    def __init__(self, banco):
        self.banco = banco
        self.ana = Usuario(nome="Ana", email="ana@ifpb.edu.br", perfil=Perfil.ADMINISTRADOR,
                           ativo=True, confirmado=True)
        self.ana.definir_senha("Segredo123")
        pc = Categoria(nome="Computador", tipo=TipoCategoria.EQUIPAMENTO, icone="pc-display")
        mouse = Categoria(nome="Mouse", tipo=TipoCategoria.PERIFERICO, icone="mouse")
        self.sala, self.outra = (Sala(nome=n, bloco="Bloco C", largura_m=D(12), comprimento_m=D(8))
                                 for n in ("Lab 1", "Lab 2"))
        banco.session.add_all([self.ana, pc, mouse, self.sala, self.outra])
        banco.session.flush()
        self.pc1, self.pc2 = (Equipamento(sala_id=self.sala.id, categoria_id=pc.id, nome=nome,
                                          pos_x=D(x), pos_y=D(2)) for nome, x in (("PC-01", 2), ("PC-02", 6)))
        banco.session.add_all([self.pc1, self.pc2])
        banco.session.flush()
        self.mouse = Periferico(equipamento_id=self.pc1.id, categoria_id=mouse.id, nome="Mouse USB")
        self.teclado = Periferico(equipamento_id=self.pc2.id, categoria_id=mouse.id, nome="Teclado")
        banco.session.add_all([self.mouse, self.teclado])
        banco.session.commit()

    def nova(self, texto="Cabo solto", pc=None, **extras):
        ocorrencia, erros = ocorrencias.registrar(self.ana, pc or self.pc1, texto, **extras)
        assert erros == {}
        self.banco.session.commit()
        return ocorrencia

    def ocultar(self, ocorrencia, justificativa="Tem telefone de aluno"):
        assert ocorrencias.ocultar(self.ana, ocorrencia, justificativa) is None
        self.banco.session.commit()

    def todas(self):
        self.banco.session.expire_all()
        return self.banco.session.execute(
            self.banco.select(Ocorrencia).order_by(Ocorrencia.id)
            .execution_options(incluir_excluidos=True)).scalars().all()

    def logs(self):
        return self.banco.session.execute(self.banco.select(LogEvento).order_by(LogEvento.id)).scalars().all()

    def url(self, pc=None):
        return f"/equipamentos/{(pc or self.pc1).id}/ocorrencias/nova"

    def planta(self):
        return f"/salas/{self.sala.id}/planta?equipamento={self.pc1.id}"

    def historico(self):
        return f"/equipamentos/{self.pc1.id}/historico"


@pytest.fixture
def pasta(app, tmp_path):
    app.config["IMAGEM_DIR"] = str(tmp_path)
    return tmp_path


@pytest.fixture
def lab(banco, pasta):
    return Lab(banco)


@pytest.fixture
def estudante(app, banco, lab):
    return Tela(app, banco, Perfil.ESTUDANTE)


@pytest.fixture
def admin(app, banco, lab):
    return Tela(app, banco, Perfil.ADMINISTRADOR)


def _png():
    saida = io.BytesIO()
    Image.new("RGB", (30, 20), (10, 120, 40)).save(saida, format="PNG")
    return saida.getvalue()


def _texto(resposta):
    return resposta.get_data(as_text=True)


# --- Obrigatório 1: registrar não muda o status -----------------------------------------

@pytest.mark.parametrize("status", list(StatusEquipamento))
def test_registrar_nao_muda_status_nem_versao(lab, status):
    lab.pc1.status = status
    lab.banco.session.commit()
    lab.nova()
    lab.banco.session.expire_all()
    assert (lab.pc1.status, lab.pc1.versao) == (status, 1)


@pytest.mark.parametrize("perfil", list(Perfil))
def test_todos_os_perfis_registram_pela_tela(app, banco, lab, perfil):
    tela = Tela(app, banco, perfil)
    assert "Registrar ocorrência" in tela.html(lab.planta())
    resposta = tela.post(lab.url(), {"texto": "Mouse <b>falhando</b>", "periferico": str(lab.mouse.id)},
                         headers=HTMX)
    html = _texto(resposta)
    assert resposta.status_code == 200 and "<html" not in html
    assert "Ocorrência registrada." in html and "Periférico: Mouse USB" in html
    assert "Mouse &lt;b&gt;falhando&lt;/b&gt;" in html and "<b>falhando" not in html
    assert 'id="ocorrencias-recentes" hx-swap-oob' in html   # a lista da sala também se atualiza
    (o,) = lab.todas()
    assert (o.autor.perfil, o.periferico_id, o.foto) == (perfil, lab.mouse.id, None)


def test_log_nao_guarda_o_texto(lab):
    o = lab.nova("O telefone dele é 8399999", periferico_id=str(lab.mouse.id))
    lab.ocultar(o, "Tem o telefone 8399999")
    assert [(r.entidade, r.acao) for r in lab.logs()] == [("Ocorrencia", "CRIAR"), ("Ocorrencia", "OCULTAR")]
    for registro in lab.logs():
        assert registro.autor_id == lab.ana.id and registro.entidade_id == o.id
        assert "8399999" not in json.dumps([registro.valor_anterior, registro.valor_novo])


def test_sem_javascript_usa_a_pagina_da_planta(estudante, lab):
    html = estudante.html(lab.url())
    assert "<html" in html and "O que aconteceu?" in html and "Não fotografe pessoas" in html
    resposta = estudante.post(lab.url(), {"texto": "Cabo solto"})
    assert resposta.status_code == 302 and resposta.location.endswith(lab.planta())


# --- Campos recusados ---------------------------------------------------------------------

@pytest.mark.parametrize("texto, aceito", [
    ("", False), ("  \r\n ", False), ("x" * 2000, True), ("x" * 2001, False),
    ("a\r\n" * 999 + "ab", True),    # 2000: quebra de linha conta como um caractere
], ids=["vazio", "espacos", "2000", "2001", "quebras"])
def test_texto_obrigatorio_ate_2000(lab, texto, aceito):
    ocorrencia, erros = ocorrencias.registrar(lab.ana, lab.pc1, texto)
    assert (ocorrencia is not None) is aceito and ("texto" in erros) is not aceito


# --- Obrigatório 2: periférico do próprio equipamento ----------------------------------------

def test_periferico_de_outro_equipamento_e_recusado(estudante, lab):
    resposta = estudante.post(lab.url(), {"texto": "Meu texto", "periferico": str(lab.teclado.id)},
                              headers=HTMX)
    html = _texto(resposta)
    assert resposta.status_code == 422
    assert "Escolha um periférico ligado a este equipamento." in html and "Meu texto" in html
    assert lab.todas() == [] and lab.logs() == []


@pytest.mark.parametrize("valor", ["abc", "9999", "-1"])
def test_periferico_estranho_e_recusado(lab, valor):
    assert ocorrencias.registrar(lab.ana, lab.pc1, "ok", valor)[1] == {"periferico": ocorrencias.MSG_PERIFERICO}


def test_periferico_excluido_nao_serve_mas_o_nome_antigo_continua(admin, lab):
    lab.nova(periferico_id=lab.mouse.id)
    perifericos.excluir(lab.ana, lab.mouse)
    lab.banco.session.commit()
    assert "periferico" in ocorrencias.registrar(lab.ana, lab.pc1, "ok", lab.mouse.id)[1]
    lab.banco.session.rollback()
    for url in (lab.planta(), lab.historico()):
        assert "Periférico: Mouse USB" in admin.html(url)


# --- Foto ------------------------------------------------------------------------------------

def test_foto_e_gravada_e_mostrada(estudante, lab, pasta):
    resposta = estudante.post(lab.url(), {"texto": "Veja", "foto": (io.BytesIO(_png()), "a.png")}, headers=HTMX)
    (o,) = lab.todas()
    assert os.listdir(pasta) == [o.foto] and f"/imagens/{o.foto}" in _texto(resposta)
    foto = estudante.get(f"/imagens/{o.foto}")
    assert foto.status_code == 200 and foto.headers["Cache-Control"] == "private, no-cache"


@pytest.mark.parametrize("conteudo, status, mensagem", [
    (b"isto nao e imagem", 400, "Arquivo não aceito"),
    (b"x" * (5 * 1024 * 1024 + 1), 413, "Foto grande demais"),
])
def test_foto_recusada_mantem_o_texto(estudante, lab, pasta, conteudo, status, mensagem):
    resposta = estudante.post(lab.url(), {"texto": "Meu texto", "foto": (io.BytesIO(conteudo), "a.png")},
                              headers=HTMX)
    html = _texto(resposta)
    assert resposta.status_code == status and mensagem in html and "Meu texto" in html
    assert lab.todas() == [] and os.listdir(pasta) == []


def test_htmx_mostra_400_e_413(estudante, lab):
    assert '{"code": "4(00|13)", "swap": true' in estudante.html(lab.planta())


# --- Obrigatório 3: ocultar --------------------------------------------------------------------

def test_oculta_some_para_estudante_e_nao_e_a_ultima(app, banco, lab, estudante, admin):
    lab.nova("Recado antigo")
    o = lab.nova("Telefone 8399999")
    assert ocorrencias.ultima(lab.pc1).id == o.id
    resposta = admin.post(f"/ocorrencias/{o.id}/ocultar", {"justificativa": "Tem dado pessoal"})
    assert resposta.status_code == 302 and resposta.location.endswith(lab.historico())

    assert ocorrencias.ultima(lab.pc1).texto == "Recado antigo"
    servidor = Tela(app, banco, Perfil.SERVIDOR)
    for tela in (estudante, servidor):
        for url in (lab.planta(), lab.historico()):
            html = tela.html(url)
            assert "Recado antigo" in html
            assert "8399999" not in html and "Tem dado pessoal" not in html and "Oculta" not in html


def test_administrador_ve_a_oculta_so_no_historico(admin, lab):
    lab.ocultar(lab.nova("Telefone 8399999"))
    assert "8399999" not in admin.html(lab.planta())
    html = admin.html(lab.historico())
    assert "8399999" in html and "Oculta</span>" in html
    assert "Ocultada por Ana" in html and "Justificativa: Tem telefone de aluno" in html
    assert "Ocultar ocorrência" not in html   # já está


def test_foto_da_oculta_so_para_administrador(estudante, admin, lab):
    estudante.post(lab.url(), {"texto": "Veja", "foto": (io.BytesIO(_png()), "a.png")})
    (o,) = lab.todas()
    lab.ocultar(o)
    assert estudante.get(f"/imagens/{o.foto}").status_code == 404
    assert admin.get(f"/imagens/{o.foto}").status_code == 200


@pytest.mark.parametrize("perfil", [Perfil.ESTUDANTE, Perfil.SERVIDOR])
def test_so_administrador_oculta_e_ve_o_email(app, banco, lab, admin, perfil):
    o = lab.nova()
    tela = Tela(app, banco, perfil)
    for url in (lab.planta(), lab.historico()):
        assert "Ocultar ocorrência" not in tela.html(url) and "ana@ifpb.edu.br" not in tela.html(url)
        assert "Ocultar ocorrência" in admin.html(url) and "ana@ifpb.edu.br" in admin.html(url)
    assert tela.get(f"/ocorrencias/{o.id}/ocultar").status_code == 403
    assert tela.post(f"/ocorrencias/{o.id}/ocultar", {"justificativa": "x"}).status_code == 403
    assert not lab.todas()[0].excluido


@pytest.mark.parametrize("justificativa", ["", "   ", "x" * 501])
def test_ocultar_exige_justificativa(admin, lab, justificativa):
    o = lab.nova()
    assert admin.post(f"/ocorrencias/{o.id}/ocultar", {"justificativa": justificativa}).status_code == 422
    assert not lab.todas()[0].excluido and len(lab.logs()) == 1


def test_ocultar_duas_vezes_da_409_e_mantem_a_primeira(admin, lab):
    o = lab.nova()
    lab.ocultar(o, "Primeira")
    assert admin.post(f"/ocorrencias/{o.id}/ocultar", {"justificativa": "Segunda"}).status_code == 409
    with pytest.raises(ConflitoDeEstado):
        ocorrencias.ocultar(lab.ana, o, "Segunda")
    lab.banco.session.rollback()
    assert lab.todas()[0].justificativa_ocultacao == "Primeira"
    assert admin.get("/ocorrencias/9999/ocultar").status_code == 404


# --- Listas ---------------------------------------------------------------------------------------

def test_recentes_sao_as_5_mais_novas_da_sala(lab):
    for n in range(4):
        lab.nova(f"PC-01 n{n}")
    for n in range(3):
        lab.nova(f"PC-02 n{n}", pc=lab.pc2)
    assert [o.texto for o in ocorrencias.recentes_da_sala(lab.sala)] == [
        "PC-02 n2", "PC-02 n1", "PC-02 n0", "PC-01 n3", "PC-01 n2"]
    equipamentos.excluir(lab.ana, lab.pc2)
    lab.banco.session.commit()
    assert [o.texto for o in ocorrencias.recentes_da_sala(lab.sala)] == [
        "PC-01 n3", "PC-01 n2", "PC-01 n1", "PC-01 n0"]


def test_ocorrencia_acompanha_o_equipamento_para_outra_sala(lab):
    lab.nova("Cabo solto")
    pc = layout.travar(lab.pc1.id, lab.outra.id)
    assert layout.mudar_de_sala(lab.ana, pc, lab.outra.id, "", "") == (None, False)
    lab.banco.session.commit()
    assert ocorrencias.recentes_da_sala(lab.sala) == []
    assert [o.texto for o in ocorrencias.recentes_da_sala(lab.outra)] == ["Cabo solto"]


def test_historico_mostra_na_ordem_com_os_outros_eventos(lab):
    lab.nova("Cabo solto")
    equipamentos.editar(lab.ana, lab.pc1, "PC-99", lab.pc1.categoria_id)
    lab.banco.session.commit()
    lab.nova("Cabo trocado")
    assert [e.titulo for e in historico.do_equipamento(lab.pc1)] == [
        "registrou uma ocorrência", "editou o equipamento", "registrou uma ocorrência"]


# --- Equipamento excluído com a planta aberta ---------------------------------------------------------

def test_equipamento_excluido_recusa_ocorrencia(estudante, lab):
    equipamentos.excluir(lab.ana, lab.pc1)
    lab.banco.session.commit()
    assert estudante.post(lab.url(), {"texto": "Oi"}, headers=HTMX).status_code == 409
    assert estudante.get(lab.url()).status_code == 404
    with pytest.raises(ConflitoDeEstado):
        ocorrencias.registrar(lab.ana, lab.pc1, "Oi")
    lab.banco.session.rollback()
    assert lab.todas() == []


def test_sem_login_vai_para_o_entrar(app, lab):
    with app.app_context():
        assert "/entrar" in app.test_client().get(lab.url()).location
