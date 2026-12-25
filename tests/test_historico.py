"""Testes da Issue #20 (P-020): histórico do equipamento (SPEC-04 RF-017).

Obrigatórios: (1) eventos em ordem cronológica (o mais recente em cima);
(2) inclui movimentação entre salas; (3) excluído → 404 para não Administrador.
"""
import re
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from app.domain.auditoria import registrar_evento
from app.models import (Categoria, Equipamento, LogEvento, Perfil, Periferico, Sala, TipoCategoria,
                        Usuario)
from app.services import equipamentos, historico, perifericos, salas

SENHA = "Segredo123"


def _html(cliente, url, status=200):
    with cliente.application.app_context():
        resposta = cliente.get(url)
    assert resposta.status_code == status
    return resposta.get_data(as_text=True)


def _entrar(app, banco, perfil):
    email = f"{perfil.name.lower()}@ifpb.edu.br"
    usuario = Usuario(nome="Pessoa", email=email, perfil=perfil, ativo=True, confirmado=True)
    usuario.definir_senha(SENHA)
    banco.session.add(usuario)
    banco.session.commit()
    cliente = app.test_client()
    csrf = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', _html(cliente, "/entrar")).group(1)
    with app.app_context():
        resposta = cliente.post("/entrar", data={"email": email, "senha": SENHA,
                                                 "csrf_token": csrf})
    assert resposta.status_code == 302
    return cliente


class Lab:
    """Duas salas e o PC-01, cadastrado pela Ana usando os serviços de verdade."""

    def __init__(self, banco):
        self.ana = Usuario(nome="Ana Souza", email="ana.souza@ifpb.edu.br",
                           perfil=Perfil.ADMINISTRADOR, ativo=True, confirmado=True)
        self.ana.definir_senha(SENHA)
        self.cat = Categoria(nome="Computador", tipo=TipoCategoria.EQUIPAMENTO, icone="pc-display")
        self.cat_mouse = Categoria(nome="Mouse", tipo=TipoCategoria.PERIFERICO, icone="mouse")
        self.sala, self.outra = (Sala(nome=nome, bloco="Bloco C", largura_m=Decimal("12"),
                                      comprimento_m=Decimal("8")) for nome in ("Lab 1", "Lab 2"))
        banco.session.add_all([self.ana, self.cat, self.cat_mouse, self.sala, self.outra])
        banco.session.flush()
        self.pc = self.novo("PC-01")
        banco.session.commit()

    def novo(self, nome):
        equipamento, erros = equipamentos.criar(self.ana, self.sala, nome, self.cat.id)
        assert not erros
        return equipamento

    def titulos(self):
        return [e.titulo for e in historico.do_equipamento(self.pc)]


@pytest.fixture
def lab(banco):
    return Lab(banco)


# --- Obrigatório 1: ordem ------------------------------------------------------------

def test_mais_recente_em_cima_pela_data_e_nao_pela_ordem_de_gravacao(banco, lab):
    agora = datetime.now(timezone.utc)
    for nome, dias in (("amanha", 1), ("semana", 7), ("depois", 2)):
        banco.session.add(LogEvento(autor=lab.ana, entidade="Equipamento", entidade_id=lab.pc.id,
                                    acao="EDITAR", data_hora=agora + timedelta(days=dias),
                                    valor_anterior={"nome": "x"}, valor_novo={"nome": nome}))
    banco.session.commit()
    eventos = historico.do_equipamento(lab.pc)
    assert [e.mudancas[0].depois for e in eventos[:3]] == ["semana", "depois", "amanha"]
    assert eventos[3].titulo == "cadastrou o equipamento"


# --- Obrigatório 2: movimentação entre salas -------------------------------------------

def test_movimentacao_mostra_as_duas_salas_mesmo_com_a_antiga_excluida(app, banco, lab):
    # Mover só existe a partir da Issue #22: aqui o registro é simulado.
    lab.pc.sala_id = lab.outra.id
    registrar_evento(lab.ana, "Equipamento", lab.pc.id, "MOVER",
                     anterior={"sala_id": lab.sala.id, "pos_x": "0.25", "pos_y": "0.25"},
                     novo={"sala_id": lab.outra.id, "pos_x": "3.50", "pos_y": "1.00"})
    banco.session.flush()
    salas.excluir(lab.ana, lab.sala)
    banco.session.commit()
    evento = historico.do_equipamento(lab.pc)[0]
    assert evento.titulo == "moveu o equipamento para outra sala"
    assert [(m.campo, m.antes, m.depois) for m in evento.mudancas] == [
        ("Sala", "Lab 1 (Bloco C)", "Lab 2 (Bloco C)"),
        ("Posição", "0,25 m; 0,25 m", "3,50 m; 1,00 m")]
    html = _html(_entrar(app, banco, Perfil.ESTUDANTE), f"/equipamentos/{lab.pc.id}/historico")
    assert "Lab 1 (Bloco C)" in html and "Lab 2 (Bloco C)" in html


# --- Obrigatório 3: equipamento excluído -------------------------------------------------

@pytest.mark.parametrize("perfil, status", [(Perfil.ESTUDANTE, 404), (Perfil.SERVIDOR, 404),
                                            (Perfil.ADMINISTRADOR, 200)])
def test_excluido_so_o_administrador_ve(app, banco, lab, perfil, status):
    url = f"/equipamentos/{lab.pc.id}/historico"
    cliente = _entrar(app, banco, perfil)
    assert "Este equipamento foi" not in _html(cliente, url)   # ativo: todos veem
    equipamentos.excluir(lab.ana, lab.pc)
    banco.session.commit()
    html = _html(cliente, url, status)
    if status == 200:
        assert "Este equipamento foi <strong>excluído</strong>" in html
        assert "excluiu o equipamento" in html


# --- O que aparece --------------------------------------------------------------------------

def test_edicao_mostra_antes_e_depois_com_nomes_em_vez_de_ids(banco, lab):
    nova = Categoria(nome="Servidor de rede", tipo=TipoCategoria.EQUIPAMENTO, icone="hdd-rack")
    banco.session.add(nova)
    banco.session.flush()
    erros, _ = equipamentos.editar(lab.ana, lab.pc, "PC-02", nova.id, localizacao="Bancada 1")
    assert not erros
    banco.session.commit()
    evento = historico.do_equipamento(lab.pc)[0]
    assert (evento.autor, evento.titulo) == ("Ana Souza", "editou o equipamento")
    assert [(m.campo, m.antes, m.depois) for m in evento.mudancas] == [
        ("Nome", "PC-01", "PC-02"), ("Categoria", "Computador", "Servidor de rede"),
        ("Localização", "(vazio)", "Bancada 1")]


def test_mudanca_de_status_usa_o_texto_da_tela(banco, lab):
    registrar_evento(lab.ana, "Equipamento", lab.pc.id, "MUDAR_STATUS",
                     anterior={"status": "VERDE"}, novo={"status": "VERMELHO"})
    banco.session.commit()
    evento = historico.do_equipamento(lab.pc)[0]
    assert evento.titulo == "mudou o status do equipamento"
    assert (evento.mudancas[0].antes, evento.mudancas[0].depois) == ("Operacional", "Falha")


def test_perifericos_do_equipamento_entram_e_os_de_outro_nao(banco, lab):
    outro_pc = lab.novo("PC-09")
    perifericos.criar(lab.ana, outro_pc, "Mouse do vizinho", lab.cat_mouse.id)
    mouse, _ = perifericos.criar(lab.ana, lab.pc, "M-01", lab.cat_mouse.id)
    perifericos.editar(lab.ana, mouse, "M-02", lab.cat_mouse.id)
    perifericos.excluir(lab.ana, mouse)
    banco.session.commit()
    assert lab.titulos() == ["excluiu o periférico “M-02”", "editou o periférico “M-01”",
                             "cadastrou o periférico “M-01”", "cadastrou o equipamento"]


def test_periferico_transferido_aparece_nos_dois_equipamentos(banco, lab):
    destino = lab.novo("PC-09")   # transferir chega na Issue #22: registro simulado
    mouse = Periferico(nome="M-01", equipamento_id=destino.id, categoria_id=lab.cat_mouse.id)
    banco.session.add(mouse)
    banco.session.flush()
    registrar_evento(lab.ana, "Periferico", mouse.id, "TRANSFERIR",
                     anterior={"nome": "M-01", "equipamento_id": lab.pc.id},
                     novo={"nome": "M-01", "equipamento_id": destino.id})
    banco.session.commit()
    for equipamento in (lab.pc, destino):
        evento = historico.do_equipamento(equipamento)[0]
        assert evento.titulo == "transferiu o periférico “M-01”"
        assert (evento.mudancas[0].antes, evento.mudancas[0].depois) == ("PC-01", "PC-09")


# --- A página ---------------------------------------------------------------------------------

def test_pagina_sem_email_com_hora_local_e_texto_escapado(app, banco, lab):
    longo = "<script>alert(1)</script>" + "a" * 200
    equipamentos.editar(lab.ana, lab.pc, "PC-01", lab.cat.id, observacoes=longo)
    banco.session.add(LogEvento(autor=lab.ana, entidade="Equipamento", entidade_id=lab.pc.id,
                                acao="EDITAR", valor_anterior={"nome": "a"}, valor_novo={"nome": "b"},
                                data_hora=datetime(2026, 1, 2, 1, 30, tzinfo=timezone.utc)))
    banco.session.commit()
    html = _html(_entrar(app, banco, Perfil.ESTUDANTE), f"/equipamentos/{lab.pc.id}/historico")
    assert "Ana Souza" in html and "ana.souza@ifpb.edu.br" not in html
    assert "01/01/2026, 22:30" in html   # 01:30 em UTC = 22:30 do dia anterior na Paraíba
    assert "<script>alert(1)" not in html and "&lt;script&gt;alert(1)" in html
    assert "Observações: ver o texto antes e depois" in html


def test_painel_da_planta_tem_o_link_para_todos_os_perfis(app, banco, lab):
    for perfil in Perfil:
        html = _html(_entrar(app, banco, perfil), f"/equipamentos/{lab.pc.id}/detalhes")
        assert f'href="/equipamentos/{lab.pc.id}/historico"' in html


def test_inexistente_da_404_e_sem_login_vai_para_entrar(app, banco, lab):
    _html(app.test_client(), f"/equipamentos/{lab.pc.id}/historico", 302)
    _html(_entrar(app, banco, Perfil.ADMINISTRADOR), "/equipamentos/999999/historico", 404)
