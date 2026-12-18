"""Testes da Issue #16 (P-016), Etapa 2: regras de periférico (SPEC-03 RF-007, UC14 FA1)."""
from decimal import Decimal

import pytest

from app.models import (Categoria, Equipamento, LogEvento, Perfil, Periferico, Sala,
                        TipoCategoria, Usuario)
from app.services import perifericos as servico

D = Decimal


@pytest.fixture
def contexto(app, banco):
    adm = Usuario(nome="Adm", email="adm@ifpb.edu.br", perfil=Perfil.ADMINISTRADOR,
                  ativo=True, confirmado=True)
    adm.definir_senha("Segredo123")
    sala = Sala(nome="Lab 1", bloco="Bloco C", largura_m=D("12"), comprimento_m=D("8"))
    computador = Categoria(nome="Computador", tipo=TipoCategoria.EQUIPAMENTO, icone="pc-display")
    mouse = Categoria(nome="Mouse", tipo=TipoCategoria.PERIFERICO, icone="mouse")
    teclado = Categoria(nome="Teclado", tipo=TipoCategoria.PERIFERICO, icone="keyboard")
    banco.session.add_all([adm, sala, computador, mouse, teclado])
    banco.session.flush()
    pc = Equipamento(sala_id=sala.id, categoria_id=computador.id, nome="PC-01",
                     pos_x=D("0.25"), pos_y=D("0.25"))
    banco.session.add(pc)
    banco.session.commit()
    with app.test_request_context():
        yield {"adm": adm, "sala": sala, "pc": pc, "computador": computador,
               "mouse": mouse, "teclado": teclado}


def _criar(c, nome="Mouse USB", categoria=None):
    return servico.criar(c["adm"], c["pc"], nome, str((categoria or c["mouse"]).id))


def _perifericos(banco):
    return banco.session.execute(banco.select(Periferico)).scalars().all()


# --- Categoria: só do tipo periférico (SPEC-03 §7) ----------------------------------------

def test_periferico_com_categoria_de_equipamento_e_recusado(contexto, banco):
    periferico, erros = _criar(contexto, categoria=contexto["computador"])

    assert periferico is None
    assert erros == {"categoria": [servico.MSG_CATEGORIA]}
    assert _perifericos(banco) == []


@pytest.mark.parametrize("categoria_id", ["", "abc", "99999", None])
def test_categoria_vazia_estranha_ou_inexistente_e_recusada(contexto, categoria_id):
    _, erros = servico.criar(contexto["adm"], contexto["pc"], "Mouse", categoria_id)
    assert erros == {"categoria": [servico.MSG_CATEGORIA]}


def test_categoria_excluida_e_recusada_e_some_da_lista(contexto, banco):
    contexto["mouse"].excluir(contexto["adm"])
    banco.session.commit()

    _, erros = _criar(contexto)
    assert "categoria" in erros
    assert [c.nome for c in servico.categorias_de_periferico()] == ["Teclado"]


# --- Nome obrigatório e limite ------------------------------------------------------------

@pytest.mark.parametrize("nome, mensagem", [
    ("   ", "Informe o nome."),
    ("x" * 61, "O nome pode ter no máximo 60 caracteres."),
])
def test_nome_obrigatorio_e_limite(contexto, nome, mensagem):
    periferico, erros = _criar(contexto, nome=nome)
    assert periferico is None and erros == {"nome": [mensagem]}


# --- Criar: vinculado ao equipamento, com log ---------------------------------------------

def test_criar_vincula_ao_equipamento_e_gera_log(contexto, banco):
    periferico, erros = _criar(contexto, nome="  Mouse USB  ")
    banco.session.commit()

    assert erros == {}
    assert periferico.nome == "Mouse USB" and periferico.equipamento_id == contexto["pc"].id
    assert periferico.equipamento.sala_id == contexto["sala"].id   # mesma sala do equipamento
    log = banco.session.execute(banco.select(LogEvento).filter_by(
        entidade="Periferico", acao="CRIAR")).scalar_one()
    assert log.entidade_id == periferico.id
    assert log.valor_novo["equipamento_id"] == contexto["pc"].id


def test_por_equipamento_agrupa_e_esconde_excluidos(contexto, banco):
    _criar(contexto, nome="Teclado ABNT", categoria=contexto["teclado"])
    excluido, _ = _criar(contexto, nome="Mouse velho")
    _criar(contexto, nome="Mouse USB")
    excluido.excluir(contexto["adm"])
    banco.session.commit()

    grupos = servico.por_equipamento(contexto["sala"])
    assert list(grupos) == [contexto["pc"].id]
    assert [p.nome for p in grupos[contexto["pc"].id]] == ["Mouse USB", "Teclado ABNT"]


# --- Editar: nome e categoria -------------------------------------------------------------

def test_editar_troca_nome_e_categoria_e_gera_log(contexto, banco):
    periferico, _ = _criar(contexto)
    banco.session.commit()

    erros = servico.editar(contexto["adm"], periferico, "Teclado ABNT",
                           str(contexto["teclado"].id))
    banco.session.commit()

    assert erros == {}
    assert periferico.nome == "Teclado ABNT" and periferico.categoria_id == contexto["teclado"].id
    assert periferico.equipamento_id == contexto["pc"].id   # continua no mesmo equipamento
    log = banco.session.execute(banco.select(LogEvento).filter_by(
        entidade="Periferico", acao="EDITAR")).scalar_one()
    assert log.valor_anterior["nome"] == "Mouse USB" and log.valor_novo["nome"] == "Teclado ABNT"


def test_editar_sem_mudanca_nao_gera_log_e_categoria_de_equipamento_e_recusada(contexto, banco):
    periferico, _ = _criar(contexto)
    banco.session.commit()

    assert servico.editar(contexto["adm"], periferico, "Mouse USB", str(contexto["mouse"].id)) == {}
    erros = servico.editar(contexto["adm"], periferico, "Mouse USB",
                           str(contexto["computador"].id))
    banco.session.rollback()

    assert erros == {"categoria": [servico.MSG_CATEGORIA]}
    assert banco.session.execute(banco.select(LogEvento).filter_by(acao="EDITAR")).first() is None
    banco.session.refresh(periferico)
    assert periferico.categoria_id == contexto["mouse"].id
