"""Testes da Issue #13 (P-013), Etapa 1: categorias e carga inicial."""
import logging

import pytest
from flask_migrate import downgrade, upgrade

from app.extensions import db
from app.models import Categoria, LogEvento, Perfil, TipoCategoria, Usuario
from app.domain.exclusao import INCLUIR_EXCLUIDOS
from app.services.categorias import MSG_NOME_REPETIDO, criar, editar, excluir, listar

EQ, PER = TipoCategoria.EQUIPAMENTO, TipoCategoria.PERIFERICO


@pytest.fixture
def adm(banco):
    usuario = Usuario(nome="Adm", email="adm@ifpb.edu.br", perfil=Perfil.ADMINISTRADOR,
                      ativo=True, confirmado=True)
    usuario.definir_senha("Segredo123")
    banco.session.add(usuario)
    banco.session.commit()
    return usuario


def _criar(adm, nome="Computador", tipo="EQUIPAMENTO", icone="pc-display"):
    categoria, erros = criar(adm, nome, tipo, icone)
    db.session.commit()
    return categoria, erros


def _logs(acao):
    return db.session.execute(
        db.select(LogEvento).filter_by(entidade="Categoria", acao=acao)).scalars().all()


# --- Teste obrigatório 1: nome duplicado entre ativas → recusado ----------------------

@pytest.mark.parametrize("repetido", ["Computador", "computador", "  COMPUTADOR  "])
def test_nome_repetido_entre_ativas_e_recusado(banco, adm, repetido):
    _criar(adm)
    categoria, erros = _criar(adm, nome=repetido, tipo="PERIFERICO", icone="mouse")

    assert categoria is None and erros == {"nome": [MSG_NOME_REPETIDO]}
    assert [c.nome for c in listar()] == ["Computador"]


def test_editar_para_nome_de_outra_e_recusado(banco, adm):
    _criar(adm)
    mouse, _ = _criar(adm, nome="Mouse", tipo="PERIFERICO", icone="mouse")

    assert editar(adm, mouse, "computador", "mouse") == {"nome": [MSG_NOME_REPETIDO]}
    db.session.commit()
    assert mouse.nome == "Mouse"


# --- Teste obrigatório 2 (ALT-004): excluir sem uso → some e o nome fica livre ---------

def test_excluir_some_da_lista_e_libera_o_nome(banco, adm):
    antiga, _ = _criar(adm)

    excluir(adm, antiga)
    db.session.commit()

    assert listar() == []
    guardada = db.session.execute(
        db.select(Categoria).execution_options(**{INCLUIR_EXCLUIDOS: True})).scalar_one()
    assert guardada.excluido and guardada.deleted_by == adm.id   # exclusão lógica
    (log,) = _logs("EXCLUIR")
    assert log.valor_anterior["nome"] == "Computador"

    nova, erros = _criar(adm)                                     # nome livre de novo
    assert erros == {} and nova.id != antiga.id


# --- Teste obrigatório 3: migração cria as 8 categorias iniciais --------------------

@pytest.fixture
def log_preservado():
    """O Alembic reconfigura o logging (fileConfig) e desliga os loggers que já
    existiam. Guardamos o estado e devolvemos depois, para não afetar outros testes."""
    loggers = [logging.getLogger()] + [
        lg for lg in logging.root.manager.loggerDict.values() if isinstance(lg, logging.Logger)]
    estado = [(lg, lg.disabled, lg.level, list(lg.handlers), lg.propagate) for lg in loggers]
    yield
    for lg, desligado, nivel, handlers, propaga in estado:
        lg.disabled, lg.propagate = desligado, propaga
        lg.setLevel(nivel)
        lg.handlers[:] = handlers


@pytest.fixture
def banco_migrado(app, log_preservado):
    """Banco de teste montado pelas MIGRAÇÕES (não pelo create_all) e desmontado depois."""
    with app.app_context():
        db.drop_all()
        db.session.execute(db.text("DROP TABLE IF EXISTS alembic_version"))
        db.session.commit()
        upgrade()
        yield db
        db.session.remove()
        downgrade(revision="base")


def test_migracao_cria_as_8_categorias_iniciais(banco_migrado):
    categorias = {c.nome: (c.tipo, c.icone) for c in listar()}
    assert categorias == {
        "Computador": (EQ, "pc-display"), "Notebook": (EQ, "laptop"),
        "Projetor": (EQ, "projector"), "Impressora": (EQ, "printer"),
        "Roteador": (EQ, "router"),
        "Monitor": (PER, "display"), "Teclado": (PER, "keyboard"), "Mouse": (PER, "mouse"),
    }


# --- Outros cenários ---------------------------------------------------------------

def test_criar_grava_e_registra_na_auditoria(banco, adm):
    categoria, erros = _criar(adm, nome="  Webcam ", tipo="PERIFERICO", icone="webcam")

    assert erros == {}
    assert (categoria.nome, categoria.tipo, categoria.icone) == ("Webcam", PER, "webcam")
    (log,) = _logs("CRIAR")
    assert log.autor_id == adm.id and log.valor_novo == {
        "nome": "Webcam", "tipo": "PERIFERICO", "icone": "webcam"}


@pytest.mark.parametrize("nome, tipo, icone, campo", [
    ("", "EQUIPAMENTO", "pc-display", "nome"),
    ("x" * 61, "EQUIPAMENTO", "pc-display", "nome"),
    ("Lousa", "OUTRO", "pc-display", "tipo"),
    ("Lousa", "EQUIPAMENTO", "bi-pc-display", "icone"),
    ("Lousa", "EQUIPAMENTO", "alarm", "icone"),          # existe no Bootstrap, mas não na lista
])
def test_dados_invalidos_nao_criam_nada(banco, adm, nome, tipo, icone, campo):
    categoria, erros = _criar(adm, nome=nome, tipo=tipo, icone=icone)
    assert categoria is None and campo in erros
    assert listar() == [] and _logs("CRIAR") == []


def test_editar_troca_nome_e_icone_mas_nunca_o_tipo(banco, adm):
    categoria, _ = _criar(adm)

    assert editar(adm, categoria, "Desktop", "pc") == {}
    db.session.commit()

    assert (categoria.nome, categoria.icone, categoria.tipo) == ("Desktop", "pc", EQ)
    (log,) = _logs("EDITAR")
    assert log.valor_anterior["nome"] == "Computador" and log.valor_novo["icone"] == "pc"


def test_editar_sem_mudar_nada_nao_registra_log(banco, adm):
    categoria, _ = _criar(adm)
    assert editar(adm, categoria, "Computador", "pc-display") == {}
    assert _logs("EDITAR") == []


def test_lista_vem_equipamentos_primeiro_e_por_nome(banco, adm):
    _criar(adm, "Mouse", "PERIFERICO", "mouse")
    _criar(adm, "projetor", "EQUIPAMENTO", "projector")
    _criar(adm, "Computador", "EQUIPAMENTO", "pc-display")
    assert [c.nome for c in listar()] == ["Computador", "projetor", "Mouse"]
