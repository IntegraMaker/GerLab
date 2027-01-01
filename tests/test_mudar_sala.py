"""Testes da Issue #22 (P-022): mover entre salas e transferir periférico (SPEC-05 RF-010, UC10).

Obrigatórios: (1) equipamento leva periféricos e mantém o histórico; (2) posição livre proposta
não sobrepõe; (3) sala no limite ou excluída não é destino; (4) periférico transferido muda de sala;
(5) nome repetido na sala → recusado ao cadastrar, editar e mover (ALT-009).
"""
from decimal import Decimal as D

import pytest

from app.domain.erros import ConflitoDeEstado
from app.domain.layout import cabe_na_sala, cobre
from app.models import (Categoria, Equipamento, LogEvento, Perfil, Periferico, Sala, TamanhoIcone,
                        TipoCategoria, Usuario)
from app.services import equipamentos, historico, layout, perifericos, salas
from tests.test_layout import HTMX, Tela


class Lab:
    """Lab 1 com PC-01 (e um Mouse) e PC-02; Lab 2 com SRV-01 no primeiro lugar da grade."""

    def __init__(self, banco):
        self.banco = banco
        self.pc = Categoria(nome="Computador", tipo=TipoCategoria.EQUIPAMENTO, icone="pc-display")
        mouse = Categoria(nome="Mouse", tipo=TipoCategoria.PERIFERICO, icone="mouse")
        self.a, self.b = (Sala(nome=n, bloco="Bloco C", largura_m=D(12), comprimento_m=D(8))
                          for n in ("Lab 1", "Lab 2"))
        banco.session.add_all([self.pc, mouse, self.a, self.b])
        banco.session.flush()
        self.pc1 = self.novo(self.a, "PC-01", 2, 2)
        self.pc2 = self.novo(self.a, "PC-02", 6, 4)
        self.srv = self.novo(self.b, "SRV-01", "0.25", "0.25")
        self.mouse = Periferico(equipamento_id=self.pc1.id, categoria_id=mouse.id, nome="Mouse USB")
        banco.session.add(self.mouse)
        banco.session.commit()

    def novo(self, sala, nome, x, y, tamanho=TamanhoIcone.PEQUENO):
        e = Equipamento(sala_id=sala.id, categoria_id=self.pc.id, nome=nome, pos_x=D(x), pos_y=D(y),
                        tamanho=tamanho)
        self.banco.session.add(e)
        self.banco.session.flush()
        return e

    def logs(self):
        return self.banco.session.execute(
            self.banco.select(LogEvento).order_by(LogEvento.id)).scalars().all()


@pytest.fixture
def lab(banco):
    return Lab(banco)


@pytest.fixture
def servidor(app, banco, lab):
    return Tela(app, banco, Perfil.SERVIDOR)


def _mudar(tela, equipamento, sala, **dados):
    return tela.post(f"/equipamentos/{equipamento.id}/mudar-sala", {"sala": str(sala.id), **dados})


# --- Obrigatório 1: leva periféricos e histórico -----------------------------------------------

@pytest.mark.parametrize("perfil", [Perfil.SERVIDOR, Perfil.ADMINISTRADOR])
def test_leva_os_perifericos_e_mantem_o_historico(app, banco, lab, perfil):
    tela = Tela(app, banco, perfil)
    tela.post(f"/equipamentos/{lab.pc1.id}/posicao", {"x": "3", "y": "3"}, headers=HTMX)
    resposta = _mudar(tela, lab.pc1, lab.b)
    destino = f"/salas/{lab.b.id}/planta?equipamento={lab.pc1.id}"
    assert resposta.status_code == 302 and resposta.location == destino
    html = tela.html(destino)
    assert "PC-01" in html and "Mouse USB" in html and "agora está em Lab 2" in html

    banco.session.expire_all()
    assert lab.pc1.sala_id == lab.b.id
    assert perifericos.por_equipamento(lab.a) == {}
    assert perifericos.por_equipamento(lab.b) == {lab.pc1.id: [lab.mouse]}
    mudanca, antiga = historico.do_equipamento(lab.pc1)
    assert antiga.titulo == "moveu o equipamento na sala"   # o que aconteceu na outra sala continua
    assert mudanca.titulo == "moveu o equipamento para outra sala"
    assert [(m.campo, m.antes, m.depois) for m in mudanca.mudancas] == [
        ("Sala", "Lab 1 (Bloco C)", "Lab 2 (Bloco C)"),
        ("Posição", "3,00 m; 3,00 m", "0,75 m; 0,25 m")]


# --- Obrigatório 2: posição livre -----------------------------------------------------------------

@pytest.mark.parametrize("tamanho", list(TamanhoIcone))
def test_posicao_proposta_cabe_nao_sobrepoe_e_mantem_o_tamanho(banco, lab, servidor, tamanho):
    lab.pc1.tamanho = tamanho
    lab.novo(lab.b, "SRV-02", 2, 1, TamanhoIcone.GRANDE)
    banco.session.commit()
    assert _mudar(servidor, lab.pc1, lab.b).status_code == 302
    banco.session.expire_all()
    e = lab.pc1
    assert (e.sala_id, e.tamanho) == (lab.b.id, tamanho)
    assert cabe_na_sala(e.pos_x, e.pos_y, tamanho.metros, D(12), D(8))
    for outro in equipamentos.listar(lab.b):
        assert outro is e or not cobre(e.pos_x, e.pos_y, tamanho.metros,
                                       outro.pos_x, outro.pos_y, outro.tamanho.metros)


def test_sem_lugar_livre_pede_a_posicao(banco, lab, servidor):
    """Sala de 1,4 m: o Grande só cabe em (0,70; 0,70), que não é célula da grade."""
    mini = Sala(nome="Mini", bloco="Bloco C", largura_m=D("1.40"), comprimento_m=D("1.40"))
    banco.session.add(mini)
    lab.pc1.tamanho = TamanhoIcone.GRANDE
    banco.session.commit()
    resposta = _mudar(servidor, lab.pc1, mini)
    html = resposta.get_data(as_text=True)
    assert resposta.status_code == 409 and "Informe a posição" in html and 'name="x"' in html
    assert f'value="{mini.id}" selected' in html

    recusada = _mudar(servidor, lab.pc1, mini, x="0,2", y="0,7")
    html = recusada.get_data(as_text=True)
    assert recusada.status_code == 409 and "passaria da parede" in html and 'value="0,2"' in html
    assert "Informe X e Y" in _mudar(servidor, lab.pc1, mini, x="0,7").get_data(as_text=True)
    banco.session.expire_all()
    assert lab.pc1.sala_id == lab.a.id and lab.logs() == []

    assert _mudar(servidor, lab.pc1, mini, x="0,7", y="0,7").status_code == 302
    banco.session.expire_all()
    assert (lab.pc1.sala_id, lab.pc1.pos_x, lab.pc1.tamanho.name) == (mini.id, D("0.70"), "GRANDE")


# --- Obrigatório 3: destinos -----------------------------------------------------------------------

def test_sala_no_limite_excluida_ou_atual_nao_e_destino(app, banco, lab, servidor):
    app.config["SALA_MAX_EQUIPAMENTOS"] = 1   # Lab 2 já tem um equipamento
    vazia = Sala(nome="Lab 3", bloco="Bloco C", largura_m=D(5), comprimento_m=D(5))
    apagada = Sala(nome="Lab 4", bloco="Bloco C", largura_m=D(5), comprimento_m=D(5))
    banco.session.add_all([vazia, apagada])
    banco.session.flush()
    salas.excluir(banco.session.execute(banco.select(Usuario)).scalar_one(), apagada)
    banco.session.commit()
    antes = len(lab.logs())

    html = servidor.html(f"/equipamentos/{lab.pc1.id}/mudar-sala")
    assert "Lab 3 — Bloco C" in html
    for nome in ("Lab 1 — Bloco C (", "Lab 2 — Bloco C (", "Lab 4 — Bloco C ("):
        assert nome not in html
    for sala in (lab.b, apagada, lab.a):   # pedido direto
        resposta = _mudar(servidor, lab.pc1, sala)
        assert resposta.status_code == 409 and "não está mais disponível" in resposta.get_data(as_text=True)
    banco.session.expire_all()
    assert lab.pc1.sala_id == lab.a.id and len(lab.logs()) == antes


def test_excluidos_nao_contam_no_limite(app, banco, lab, servidor):
    app.config["SALA_MAX_EQUIPAMENTOS"] = 1
    equipamentos.excluir(_adm(banco), lab.srv)
    banco.session.commit()
    assert _mudar(servidor, lab.pc1, lab.b).status_code == 302


def test_sem_escolher_a_sala_avisa(lab, servidor):
    resposta = servidor.post(f"/equipamentos/{lab.pc1.id}/mudar-sala", {"sala": ""})
    assert resposta.status_code == 422 and "Escolha a sala" in resposta.get_data(as_text=True)


# --- Obrigatório 4: transferir periférico ---------------------------------------------------------------

def test_periferico_transferido_muda_de_sala(banco, lab, servidor):
    url = f"/perifericos/{lab.mouse.id}/transferir"
    html = servidor.html(url)
    assert "SRV-01</option>" in html and "PC-02</option>" in html and "PC-01</option>" not in html
    resposta = servidor.post(url, {"equipamento": str(lab.srv.id)})
    assert resposta.status_code == 302
    assert resposta.location == f"/salas/{lab.b.id}/planta?equipamento={lab.srv.id}"
    banco.session.expire_all()
    assert perifericos.por_equipamento(lab.a) == {}
    assert perifericos.por_equipamento(lab.b) == {lab.srv.id: [lab.mouse]}
    [log] = lab.logs()
    assert log.acao == "TRANSFERIR"
    for equipamento in (lab.pc1, lab.srv):   # aparece no histórico dos dois
        [evento] = historico.do_equipamento(equipamento)
        assert evento.titulo == "transferiu o periférico “Mouse USB”"
        assert [(m.campo, m.antes, m.depois) for m in evento.mudancas] == [
            ("Sala", "Lab 1 (Bloco C)", "Lab 2 (Bloco C)"), ("Equipamento", "PC-01", "SRV-01")]


def test_destino_invalido_do_periferico_e_recusado(banco, lab, servidor):
    equipamentos.excluir(_adm(banco), lab.srv)
    banco.session.commit()
    antes = len(lab.logs())
    url = f"/perifericos/{lab.mouse.id}/transferir"
    for destino, status in ((lab.srv.id, 409), (9999, 409), (lab.pc1.id, 409), ("", 422)):
        assert servidor.post(url, {"equipamento": str(destino)}).status_code == status
    banco.session.expire_all()
    assert lab.mouse.equipamento_id == lab.pc1.id and len(lab.logs()) == antes


# --- Obrigatório 5: nome único na sala (ALT-009) ------------------------------------------------------------

def _adm(banco):
    """Um Administrador: só ele exclui equipamentos (SPEC-06, T8)."""
    adm = Usuario(nome="Adm", email="adm@ifpb.edu.br", perfil=Perfil.ADMINISTRADOR,
                  ativo=True, confirmado=True)
    adm.definir_senha("Segredo123")
    banco.session.add(adm)
    banco.session.flush()
    return adm


def test_mover_para_sala_com_o_mesmo_nome_e_recusado(banco, lab, servidor):
    igual = lab.novo(lab.b, "pc-01", 5, 5)   # só as maiúsculas mudam
    banco.session.commit()
    resposta = _mudar(servidor, lab.pc1, lab.b)
    html = resposta.get_data(as_text=True)
    assert resposta.status_code == 409 and "Já existe um equipamento chamado “PC-01” em Lab 2" in html
    banco.session.expire_all()
    assert lab.pc1.sala_id == lab.a.id and lab.logs() == []

    equipamentos.excluir(_adm(banco), igual)   # excluído: o nome fica livre
    banco.session.commit()
    assert _mudar(servidor, lab.pc1, lab.b).status_code == 302


def test_cadastrar_nome_repetido_so_em_outra_sala(banco, lab, servidor):
    adm = _adm(banco)
    novo, erros = equipamentos.criar(adm, lab.a, "  pc-01 ", lab.pc.id)
    assert novo is None and erros == {"nome": [equipamentos.MSG_NOME_REPETIDO]}
    novo, erros = equipamentos.criar(adm, lab.b, "PC-01", lab.pc.id)
    assert novo is not None and erros == {}


def test_editar_para_nome_repetido_e_recusado(banco, lab, servidor):
    adm = _adm(banco)
    erros, _ = equipamentos.editar(adm, lab.pc2, "PC-01", lab.pc.id)
    assert erros == {"nome": [equipamentos.MSG_NOME_REPETIDO]} and lab.pc2.nome == "PC-02"
    assert equipamentos.editar(adm, lab.pc2, "pc-02", lab.pc.id)[0] == {}    # o próprio nome pode
    assert equipamentos.editar(adm, lab.pc2, "SRV-01", lab.pc.id)[0] == {}   # igual só em outra sala


def test_repetido_antigo_ainda_pode_ter_outros_dados_editados(banco, lab, servidor):
    lab.pc2.nome = "PC-01"   # de antes da regra
    banco.session.commit()
    assert equipamentos.editar(_adm(banco), lab.pc2, "PC-01", lab.pc.id, localizacao="Bancada 1")[0] == {}


# --- Permissão, tela e conflito ----------------------------------------------------------------------------

def test_estudante_nao_ve_e_recebe_403(app, banco, lab):
    tela = Tela(app, banco, Perfil.ESTUDANTE)
    painel = tela.html(f"/equipamentos/{lab.pc1.id}/detalhes")
    assert "Mouse USB" in painel and "Mover para outra sala" not in painel and "Transferir" not in painel
    for url, dados in ((f"/equipamentos/{lab.pc1.id}/mudar-sala", {"sala": str(lab.b.id)}),
                       (f"/perifericos/{lab.mouse.id}/transferir", {"equipamento": str(lab.srv.id)})):
        assert tela.get(url).status_code == 403
        assert tela.post(url, dados).status_code == 403
    banco.session.expire_all()
    assert lab.pc1.sala_id == lab.a.id and lab.mouse.equipamento_id == lab.pc1.id


def test_servidor_ve_os_botoes(lab, servidor):
    painel = servidor.html(f"/equipamentos/{lab.pc1.id}/detalhes")
    assert f'href="/equipamentos/{lab.pc1.id}/mudar-sala"' in painel
    assert f'href="/perifericos/{lab.mouse.id}/transferir"' in painel


def test_planta_antiga_aberta_nao_move_na_sala_nova(banco, lab, servidor):
    assert _mudar(servidor, lab.pc1, lab.b).status_code == 302
    resposta = servidor.post(f"/equipamentos/{lab.pc1.id}/posicao",
                             {"x": "5", "y": "5", "sala": str(lab.a.id)}, headers=HTMX)
    assert resposta.status_code == 409 and resposta.headers["HX-Retarget"] == "#avisos"
    banco.session.expire_all()
    assert lab.pc1.pos_x == D("0.75")


def test_periferico_excluido_por_outra_pessoa_e_conflito(banco, lab, servidor):
    usuario = banco.session.execute(banco.select(Usuario)).scalar_one()
    perifericos.excluir(usuario, lab.mouse)
    banco.session.flush()
    with pytest.raises(ConflitoDeEstado):
        layout.transferir_periferico(usuario, lab.mouse, lab.srv.id)
