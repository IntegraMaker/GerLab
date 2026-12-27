"""Testes da Issue #21 (P-021): mover equipamento na sala e tamanho do ícone (SPEC-05 RF-009, ALT-006).

Obrigatórios: (1) posição válida gravada em metros com log; (2) fora da sala ou sobreposta →
recusada, posição mantida; (3) Estudante → 403; (4) formulário funciona sem JS; (5) tamanho com
espaço livre → gravado com log, cobrindo vizinho ou saindo da sala → recusado; (6) Estudante
muda o tamanho → 403.
"""
import re
from decimal import Decimal as D

import pytest

from app.domain.layout import cabe_na_sala, cobre
from app.models import (Categoria, Equipamento, LogEvento, Perfil, Sala, TamanhoIcone, TipoCategoria,
                        Usuario)
from app.services import equipamentos, historico

SENHA = "Segredo123"
P, M, G = (t.metros for t in TamanhoIcone)
HTMX = {"HX-Request": "true"}


class Tela:
    """Um navegador já logado, que manda o token CSRF em cada envio."""

    def __init__(self, app, banco, perfil):
        self.app, self.cliente = app, app.test_client()
        email = f"{perfil.name.lower()}@ifpb.edu.br"
        usuario = Usuario(nome="Pessoa", email=email, perfil=perfil, ativo=True, confirmado=True)
        usuario.definir_senha(SENHA)
        banco.session.add(usuario)
        banco.session.commit()
        assert self.post("/entrar", {"email": email, "senha": SENHA}, pagina="/entrar").status_code == 302

    def get(self, url):
        with self.app.app_context():
            return self.cliente.get(url)

    def html(self, url):
        resposta = self.get(url)
        assert resposta.status_code == 200
        return resposta.get_data(as_text=True)

    def post(self, url, dados, pagina="/minha-conta", **kwargs):
        csrf = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', self.html(pagina)).group(1)
        with self.app.app_context():
            return self.cliente.post(url, data={**dados, "csrf_token": csrf}, **kwargs)


@pytest.fixture
def lab(banco):
    """Sala 12 × 8: PC-01 em (2; 2) e PC-02 em (6; 4), os dois Pequenos."""
    pc = Categoria(nome="Computador", tipo=TipoCategoria.EQUIPAMENTO, icone="pc-display")
    sala = Sala(nome="Lab 1", bloco="Bloco C", largura_m=D("12"), comprimento_m=D("8"))
    banco.session.add_all([pc, sala])
    banco.session.flush()
    itens = [Equipamento(sala_id=sala.id, categoria_id=pc.id, nome=nome, pos_x=D(x), pos_y=D(y))
             for nome, x, y in [("PC-01", 2, 2), ("PC-02", 6, 4)]]
    banco.session.add_all(itens)
    banco.session.commit()
    return {"sala": sala.id, "pc1": itens[0].id, "pc2": itens[1].id}


def _gravado(banco, equipamento_id):
    banco.session.expire_all()
    e = banco.session.get(Equipamento, equipamento_id)
    return e.pos_x, e.pos_y, e.tamanho.name


def _logs(banco):
    return banco.session.execute(banco.select(LogEvento).order_by(LogEvento.id)).scalars().all()


def _url(lab, qual="pc1"):
    return f"/equipamentos/{lab[qual]}/posicao"


# --- As contas -----------------------------------------------------------------------------

@pytest.mark.parametrize("x, y, lado, esperado", [
    ("0.23", "0.23", P, True), ("0.22", "4", P, False),        # metade de 0,45 = 0,225
    ("11.77", "7.77", P, True), ("11.78", "4", P, False), ("6", "7.78", P, False),
    ("0.45", "0.45", M, True), ("0.25", "0.25", M, False),     # encostado na parede pode
    ("-1", "4", P, False), ("13", "4", P, False),
])
def test_icone_inteiro_dentro_da_sala(x, y, lado, esperado):
    assert cabe_na_sala(D(x), D(y), lado, D("12"), D("8")) is esperado


@pytest.mark.parametrize("dx, dy, lado, outro, esperado", [
    ("0.50", "0", P, P, False), ("0.49", "0", P, P, True),
    ("0", "0.50", P, P, False),
    ("0.36", "0.36", P, P, True),       # na diagonal: 0,51 m entre centros, mas as pontas se cobrem
    ("0.95", "0", G, P, False), ("0.94", "0", G, P, True), ("-0.94", "0", P, G, True),
    ("1.40", "0", G, G, False), ("1.39", "1.39", G, G, True),
])
def test_quadrados_com_folga_de_5_cm(dx, dy, lado, outro, esperado):
    assert cobre(D(5) + D(dx), D(3) + D(dy), lado, D(5), D(3), outro) is esperado


def test_equipamento_novo_desvia_de_icone_grande():
    grande = [(D("0.70"), D("0.70"), G)]   # ocupa de 0,025 a 1,375 nas duas direções
    assert equipamentos.primeira_celula_livre(D("3"), D("3"), grande) == (D("1.75"), D("0.25"))


# --- Obrigatório 1: gravar com log ------------------------------------------------------------

@pytest.mark.parametrize("perfil", [Perfil.SERVIDOR, Perfil.ADMINISTRADOR])
def test_mover_grava_em_metros_com_log(app, banco, lab, perfil):
    tela = Tela(app, banco, perfil)
    resposta = tela.post(_url(lab), {"x": "3.50", "y": "2.00"}, headers=HTMX)
    assert resposta.status_code == 200
    html = resposta.get_data(as_text=True)
    assert "<html" not in html and 'data-x="3.50"' in html and 'hx-swap-oob="innerHTML"' in html
    assert _gravado(banco, lab["pc1"]) == (D("3.50"), D("2.00"), "PEQUENO")
    [log] = _logs(banco)
    assert log.acao == "MOVER" and log.autor.perfil is perfil
    assert (log.valor_anterior["pos_x"], log.valor_anterior["pos_y"]) == ("2.00", "2.00")
    assert (log.valor_novo["pos_x"], log.valor_novo["pos_y"]) == ("3.50", "2.00")
    assert "translate(3.5 2.0)" in tela.html(f"/salas/{lab['sala']}/planta")   # mantida ao recarregar


def test_soltar_no_mesmo_lugar_nao_gera_log(app, banco, lab):
    tela = Tela(app, banco, Perfil.SERVIDOR)
    assert tela.post(_url(lab), {"x": "2.00", "y": "2.00"}, headers=HTMX).status_code == 200
    assert _logs(banco) == []


# --- Obrigatório 2: recusas ----------------------------------------------------------------------

@pytest.mark.parametrize("x, y, trecho", [
    ("0.10", "2", "passaria da parede"), ("12.50", "2", "passaria da parede"),
    ("-3", "2", "passaria da parede"), ("6.20", "4.20", "em cima de “PC-02”"),
])
def test_lugar_invalido_e_recusado(app, banco, lab, x, y, trecho):
    tela = Tela(app, banco, Perfil.SERVIDOR)
    resposta = tela.post(_url(lab), {"x": x, "y": y}, headers=HTMX)
    html = resposta.get_data(as_text=True)
    assert resposta.status_code == 409 and trecho in html
    assert 'data-x="2.00"' in html and 'value="2,00"' in html   # o painel mostra o que está gravado
    assert "HX-Retarget" not in resposta.headers
    assert _gravado(banco, lab["pc1"]) == (D("2.00"), D("2.00"), "PEQUENO") and _logs(banco) == []


@pytest.mark.parametrize("dados", [{"x": "abc", "y": "2"}, {"x": "", "y": "2"}, {"x": "NaN", "y": "2"},
                                   {"x": "1,234", "y": "2"}, {"tamanho": "ENORME"}])
def test_valor_que_nao_se_entende_e_recusado(app, banco, lab, dados):
    tela = Tela(app, banco, Perfil.SERVIDOR)
    assert tela.post(_url(lab), dados, headers=HTMX).status_code == 422
    assert _gravado(banco, lab["pc1"]) == (D("2.00"), D("2.00"), "PEQUENO") and _logs(banco) == []


def test_lugar_de_equipamento_excluido_fica_livre(app, banco, lab):
    tela = Tela(app, banco, Perfil.ADMINISTRADOR)
    admin = banco.session.execute(banco.select(Usuario)).scalar_one()
    equipamentos.excluir(admin, banco.session.get(Equipamento, lab["pc2"]))
    banco.session.commit()
    assert tela.post(_url(lab), {"x": "6", "y": "4"}, headers=HTMX).status_code == 200
    assert tela.post(_url(lab, "pc2"), {"x": "8", "y": "4"}).status_code == 404


# --- Obrigatórios 3 e 6: Estudante ----------------------------------------------------------------

@pytest.mark.parametrize("dados", [{"x": "3", "y": "3"}, {"tamanho": "GRANDE"}])
def test_estudante_recebe_403(app, banco, lab, dados):
    tela = Tela(app, banco, Perfil.ESTUDANTE)
    assert tela.post(_url(lab), dados).status_code == 403
    assert _gravado(banco, lab["pc1"]) == (D("2.00"), D("2.00"), "PEQUENO") and _logs(banco) == []


def test_so_quem_pode_mover_ve_a_edicao(app, banco, lab):
    pagina = f"/salas/{lab['sala']}/planta?equipamento={lab['pc1']}"
    for perfil, ve in ((Perfil.ESTUDANTE, False), (Perfil.SERVIDOR, True), (Perfil.ADMINISTRADOR, True)):
        html = Tela(app, banco, perfil).html(pagina)
        for marca in ("Editar layout", "Posição e tamanho na planta", 'id="layout-aviso"'):
            assert (marca in html) is ve
        if ve:   # o botão fica junto da planta, à vista também em salas compridas
            assert html.index('id="titulo-planta"') < html.index('id="editar-layout"') < html.index("<svg")


# --- Obrigatório 4: sem JavaScript ------------------------------------------------------------------

def test_formulario_funciona_sem_javascript(app, banco, lab):
    tela = Tela(app, banco, Perfil.SERVIDOR)
    pagina = f"/salas/{lab['sala']}/planta?equipamento={lab['pc1']}"
    html = tela.html(pagina)
    assert f'method="post" action="{_url(lab)}"' in html
    for campo in ('name="x"', 'name="y"', 'name="tamanho"'):
        assert campo in html
    resposta = tela.post(_url(lab), {"x": "3,5", "y": "2", "tamanho": "MEDIO", "formulario": "1"})
    assert resposta.status_code == 302 and resposta.location == pagina
    assert _gravado(banco, lab["pc1"]) == (D("3.50"), D("2.00"), "MEDIO")
    assert len(_logs(banco)) == 1
    assert "salvo na planta" in tela.html(pagina)


def test_formulario_recusado_volta_com_o_que_foi_digitado(app, banco, lab):
    tela = Tela(app, banco, Perfil.SERVIDOR)
    resposta = tela.post(_url(lab), {"x": "11,9", "y": "2", "tamanho": "PEQUENO", "formulario": "1"})
    html = resposta.get_data(as_text=True)
    assert resposta.status_code == 409 and "<html" in html
    assert "passaria da parede" in html and 'value="11,9"' in html
    assert _gravado(banco, lab["pc1"]) == (D("2.00"), D("2.00"), "PEQUENO")


# --- Obrigatório 5: tamanho ----------------------------------------------------------------------------

def test_mudar_tamanho_com_espaco_grava_com_log(app, banco, lab):
    tela = Tela(app, banco, Perfil.SERVIDOR)
    assert tela.post(_url(lab), {"tamanho": "GRANDE"}, headers=HTMX).status_code == 200
    assert _gravado(banco, lab["pc1"]) == (D("2.00"), D("2.00"), "GRANDE")
    [log] = _logs(banco)
    assert log.acao == "MUDAR_TAMANHO"
    assert (log.valor_anterior["tamanho"], log.valor_novo["tamanho"]) == ("PEQUENO", "GRANDE")
    assert "translate(2.0 2.0) scale(0.03)" in tela.html(f"/salas/{lab['sala']}/planta")


@pytest.mark.parametrize("x, y, trecho", [("6.50", "4", "em cima de “PC-02”"),
                                          ("0.25", "0.25", "passaria da parede")])
def test_tamanho_que_nao_cabe_e_recusado(app, banco, lab, x, y, trecho):
    pc = banco.session.get(Equipamento, lab["pc1"])
    pc.pos_x, pc.pos_y = D(x), D(y)
    banco.session.commit()
    tela = Tela(app, banco, Perfil.SERVIDOR)
    resposta = tela.post(_url(lab), {"tamanho": "GRANDE"}, headers=HTMX)
    assert resposta.status_code == 409 and trecho in resposta.get_data(as_text=True)
    assert _gravado(banco, lab["pc1"]) == (D(x), D(y), "PEQUENO") and _logs(banco) == []


def test_historico_conta_movimento_e_tamanho(app, banco, lab):
    tela = Tela(app, banco, Perfil.SERVIDOR)
    tela.post(_url(lab), {"x": "3.50", "y": "2"}, headers=HTMX)
    tela.post(_url(lab), {"tamanho": "MEDIO"}, headers=HTMX)
    tamanho, movimento = historico.do_equipamento(banco.session.get(Equipamento, lab["pc1"]))
    assert movimento.titulo == "moveu o equipamento na sala"
    assert [(m.campo, m.antes, m.depois) for m in movimento.mudancas] == [
        ("Posição", "2,00 m; 2,00 m", "3,50 m; 2,00 m")]
    assert tamanho.titulo == "mudou o tamanho do ícone do equipamento"
    assert [(m.campo, m.antes, m.depois) for m in tamanho.mudancas] == [
        ("Tamanho do ícone", "Pequeno", "Médio")]
