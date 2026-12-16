"""Testes da Issue #14 (P-014), Etapa 1: regras de sala no serviço."""
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from app.domain.exclusao import INCLUIR_EXCLUIDOS
from app.extensions import db
from app.models import LogEvento, Perfil, Sala, Usuario
from app.services.salas import (MSG_DIMENSAO, MSG_NOME_REPETIDO, criar, editar, excluir,
                                ler_dimensao, listar)


@pytest.fixture
def adm(banco):
    usuario = Usuario(nome="Adm", email="adm@ifpb.edu.br", perfil=Perfil.ADMINISTRADOR,
                      ativo=True, confirmado=True)
    usuario.definir_senha("Segredo123")
    banco.session.add(usuario)
    banco.session.commit()
    return usuario


def _criar(adm, nome="Lab 1", bloco="Bloco C", largura="12", comprimento="8", observacoes=""):
    sala, erros = criar(adm, nome, bloco, largura, comprimento, observacoes)
    db.session.commit()
    return sala, erros


def _logs(acao):
    return db.session.execute(
        db.select(LogEvento).filter_by(entidade="Sala", acao=acao)).scalars().all()


# --- Teste obrigatório 1: dimensões 0, −1, "abc" e 100,01 recusadas -------------------

@pytest.mark.parametrize("invalida", ["0", "-1", "abc", "100,01", "", "0,00", "12,345", "1e2", "١٢"])
def test_dimensao_invalida_e_recusada(banco, adm, invalida):
    sala, erros = _criar(adm, largura=invalida, comprimento=invalida)

    assert sala is None
    assert erros == {"largura": [MSG_DIMENSAO], "comprimento": [MSG_DIMENSAO]}
    assert listar() == [] and _logs("CRIAR") == []


@pytest.mark.parametrize("texto, esperado", [
    ("12", Decimal("12")), ("12,5", Decimal("12.5")), ("7.25", Decimal("7.25")),
    (" 100 ", Decimal("100")), ("0,01", Decimal("0.01")),
])
def test_dimensao_valida_aceita_virgula_ou_ponto(texto, esperado):
    assert ler_dimensao(texto) == esperado


def test_banco_tambem_recusa_dimensao_fora_do_limite(banco):
    """Segunda barreira: mesmo se alguém pular o serviço, o banco não aceita 0 m."""
    db.session.add(Sala(nome="X", bloco="Y", largura_m=Decimal("0"), comprimento_m=Decimal("5")))
    with pytest.raises(IntegrityError):
        db.session.flush()
    db.session.rollback()


# --- Teste obrigatório 2: nome repetido no mesmo bloco recusado, em outro bloco aceito ---

@pytest.mark.parametrize("nome, bloco", [
    ("Lab 1", "Bloco C"), ("lab 1", "bloco c"), ("  LAB 1 ", " BLOCO C "),
])
def test_nome_repetido_no_mesmo_bloco_e_recusado(banco, adm, nome, bloco):
    _criar(adm)
    sala, erros = _criar(adm, nome=nome, bloco=bloco)

    assert sala is None and erros == {"nome": [MSG_NOME_REPETIDO]}
    assert len(listar()) == 1


def test_mesmo_nome_em_outro_bloco_e_aceito(banco, adm):
    _criar(adm)
    sala, erros = _criar(adm, bloco="Bloco D")

    assert erros == {} and sala.bloco == "Bloco D"
    assert [(s.bloco, s.nome) for s in listar()] == [("Bloco C", "Lab 1"), ("Bloco D", "Lab 1")]


def test_editar_para_nome_de_outra_sala_do_bloco_e_recusado(banco, adm):
    _criar(adm)
    lab2, _ = _criar(adm, nome="Lab 2")

    assert editar(adm, lab2, "LAB 1", "Bloco C", "12", "8") == {"nome": [MSG_NOME_REPETIDO]}
    db.session.commit()
    assert lab2.nome == "Lab 2"


# --- Teste obrigatório 3 (parte do serviço): exclusão lógica grava log e libera o nome ---
# (a tela de confirmação e o "desistir" são testados na Etapa 2, pelas rotas)

def test_excluir_e_logico_grava_log_e_libera_o_nome(banco, adm):
    antiga, _ = _criar(adm)

    excluir(adm, antiga)
    db.session.commit()

    assert listar() == []
    guardada = db.session.execute(
        db.select(Sala).execution_options(**{INCLUIR_EXCLUIDOS: True})).scalar_one()
    assert guardada.excluido and guardada.deleted_by == adm.id
    (log,) = _logs("EXCLUIR")
    assert log.autor_id == adm.id and log.valor_anterior["nome"] == "Lab 1"

    nova, erros = _criar(adm)                       # nome livre de novo no bloco
    assert erros == {} and nova.id != antiga.id


# --- Outros cenários ---------------------------------------------------------------

def test_criar_limpa_espacos_e_registra_na_auditoria(banco, adm):
    sala, erros = _criar(adm, nome=" Lab 1 ", bloco=" Bloco C ", largura="12,5",
                         comprimento="8", observacoes=" Ar-condicionado ")

    assert erros == {}
    assert (sala.nome, sala.bloco, sala.largura_m, sala.observacoes) == (
        "Lab 1", "Bloco C", Decimal("12.5"), "Ar-condicionado")
    (log,) = _logs("CRIAR")
    assert log.valor_novo["nome"] == "Lab 1" and log.valor_novo["largura_m"] == "12.50"


@pytest.mark.parametrize("nome, bloco, observacoes, campo", [
    ("", "Bloco C", "", "nome"),
    ("x" * 61, "Bloco C", "", "nome"),
    ("Lab 1", "  ", "", "bloco"),
    ("Lab 1", "x" * 31, "", "bloco"),
    ("Lab 1", "Bloco C", "x" * 501, "observacoes"),
])
def test_campos_de_texto_invalidos_nao_criam_nada(banco, adm, nome, bloco, observacoes, campo):
    sala, erros = _criar(adm, nome=nome, bloco=bloco, observacoes=observacoes)
    assert sala is None and list(erros) == [campo]
    assert listar() == []


def test_editar_altera_e_registra_antes_e_depois(banco, adm):
    sala, _ = _criar(adm)

    assert editar(adm, sala, "Lab 1", "Bloco C", "15", "8,5", "Novo projetor") == {}
    db.session.commit()

    assert (sala.largura_m, sala.comprimento_m) == (Decimal("15"), Decimal("8.5"))
    (log,) = _logs("EDITAR")
    assert log.valor_anterior["largura_m"] == "12.00" and log.valor_novo["largura_m"] == "15.00"


def test_editar_sem_mudar_nada_nao_registra_log(banco, adm):
    sala, _ = _criar(adm)
    db.session.refresh(sala)                         # valores como o banco devolve (12.00)
    assert editar(adm, sala, "Lab 1", "Bloco C", "12", "8,0") == {}
    assert _logs("EDITAR") == []


def test_editar_com_dimensao_invalida_nao_muda_nada(banco, adm):
    sala, _ = _criar(adm)
    assert "largura" in editar(adm, sala, "Lab 1", "Bloco C", "101", "8")
    db.session.commit()
    assert sala.largura_m == Decimal("12")
