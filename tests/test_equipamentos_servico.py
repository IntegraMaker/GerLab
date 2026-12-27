"""Testes da Issue #16 (P-016), Etapa 1: regras de equipamento (SPEC-03 RF-007, RNF-007)."""
from decimal import Decimal

import pytest

from app.models import (Categoria, Equipamento, LogEvento, Perfil, Sala, StatusEquipamento,
                        TipoCategoria, Usuario)
from app.services import equipamentos as servico

D = Decimal


@pytest.fixture
def contexto(app, banco):
    adm = Usuario(nome="Adm", email="adm@ifpb.edu.br", perfil=Perfil.ADMINISTRADOR,
                  ativo=True, confirmado=True)
    adm.definir_senha("Segredo123")
    sala = Sala(nome="Lab 1", bloco="Bloco C", largura_m=D("12"), comprimento_m=D("8"))
    computador = Categoria(nome="Computador", tipo=TipoCategoria.EQUIPAMENTO, icone="pc-display")
    mouse = Categoria(nome="Mouse", tipo=TipoCategoria.PERIFERICO, icone="mouse")
    banco.session.add_all([adm, sala, computador, mouse])
    banco.session.commit()
    with app.test_request_context():
        yield {"adm": adm, "sala": sala, "computador": computador, "mouse": mouse}


def _criar(c, nome="PC-01", categoria=None, sala=None, **extra):
    categoria = categoria or c["computador"]
    return servico.criar(c["adm"], sala or c["sala"], nome, str(categoria.id), **extra)


def _encher(banco, sala, categoria, quantidade):
    """Põe `quantidade` equipamentos direto no banco, um em cada célula."""
    for n in range(quantidade):
        banco.session.add(Equipamento(
            sala_id=sala.id, categoria_id=categoria.id, nome=f"PC-{n:03}",
            pos_x=D("0.25") + D("0.5") * (n % 24), pos_y=D("0.25") + D("0.5") * (n // 24)))
    banco.session.commit()


# --- Teste obrigatório 1: categoria do tipo periférico → recusado ------------------------

def test_equipamento_com_categoria_de_periferico_e_recusado(contexto, banco):
    equipamento, erros = _criar(contexto, categoria=contexto["mouse"])

    assert equipamento is None
    assert erros == {"categoria": [servico.MSG_CATEGORIA]}
    assert banco.session.execute(banco.select(Equipamento)).first() is None


@pytest.mark.parametrize("categoria_id", ["", "abc", "999"])
def test_categoria_vazia_estranha_ou_inexistente_e_recusada(contexto, categoria_id):
    _, erros = servico.criar(contexto["adm"], contexto["sala"], "PC-01", categoria_id)
    assert "categoria" in erros


def test_categoria_excluida_e_recusada(contexto, banco):
    contexto["computador"].excluir(contexto["adm"])
    banco.session.commit()
    _, erros = _criar(contexto)
    assert "categoria" in erros


# --- Teste obrigatório 2: 201º equipamento na sala → recusado ---------------------------

def test_201o_equipamento_na_sala_e_recusado(contexto, banco):
    _encher(banco, contexto["sala"], contexto["computador"], 200)

    equipamento, erros = _criar(contexto, nome="PC-201")

    assert equipamento is None
    assert erros == {"geral": [servico.msg_limite()]}
    assert "200" in servico.msg_limite()
    assert len(servico.listar(contexto["sala"])) == 200


def test_o_200o_ainda_entra_e_excluido_nao_conta(contexto, banco):
    _encher(banco, contexto["sala"], contexto["computador"], 199)
    assert _criar(contexto, nome="PC-200")[1] == {}          # 200º: aceito
    banco.session.commit()

    um = servico.listar(contexto["sala"])[0]
    um.excluir(contexto["adm"])                              # sobra 199 ativos
    banco.session.commit()
    assert _criar(contexto, nome="PC-novo")[1] == {}


# --- Nasce Verde, na primeira célula livre ----------------------------------------------

def test_nasce_verde_na_primeira_celula_e_gera_log(contexto, banco):
    equipamento, erros = _criar(contexto, descricao=" i5, 16 GB ", localizacao="Bancada 3")
    banco.session.commit()

    assert erros == {}
    assert equipamento.status == StatusEquipamento.VERDE
    assert (equipamento.pos_x, equipamento.pos_y) == (D("0.25"), D("0.25"))
    assert equipamento.descricao == "i5, 16 GB" and equipamento.localizacao == "Bancada 3"
    log = banco.session.execute(banco.select(LogEvento).filter_by(
        entidade="Equipamento", acao="CRIAR")).scalar_one()
    assert log.entidade_id == equipamento.id and log.valor_novo["status"] == "VERDE"


def test_segundo_vai_para_a_celula_ao_lado(contexto, banco):
    _criar(contexto, nome="PC-01")
    banco.session.commit()
    segundo, _ = _criar(contexto, nome="PC-02")
    assert (segundo.pos_x, segundo.pos_y) == (D("0.75"), D("0.25"))


def test_celula_perto_de_equipamento_movido_e_pulada():
    # Alguém (Issue #21) pôs um equipamento em (0,5; 0,3): as duas primeiras células
    # ficam em cima dele e são puladas.
    assert servico.primeira_celula_livre(D("3"), D("3"), [(D("0.5"), D("0.3"), D("0.45"))]) == (D("1.25"), D("0.25"))


def test_sala_cheia_ou_menor_que_uma_celula_nao_tem_vaga():
    assert servico.primeira_celula_livre(D("0.4"), D("5"), []) is None
    cheia = [(D("0.25"), D("0.25"), D("0.45")), (D("0.75"), D("0.25"), D("0.45"))]
    assert servico.primeira_celula_livre(D("1"), D("0.5"), cheia) is None


def test_sala_sem_espaco_recusa_com_mensagem(contexto, banco):
    pequena = Sala(nome="Depósito", bloco="Bloco C", largura_m=D("0.4"), comprimento_m=D("0.4"))
    banco.session.add(pequena)
    banco.session.commit()
    _, erros = _criar(contexto, sala=pequena)
    assert erros == {"geral": [servico.MSG_SEM_ESPACO]}


# --- Campos obrigatórios e limites (FE1) -------------------------------------------------

@pytest.mark.parametrize("campo, valor, mensagem", [
    ("nome", "   ", "Informe o nome."),
    ("nome", "x" * 61, "no máximo 60"),
    ("descricao", "x" * 501, "no máximo 500"),
    ("localizacao", "x" * 101, "no máximo 100"),
    ("observacoes", "x" * 5001, "no máximo 5000"),
])
def test_campos_obrigatorios_e_limites(contexto, campo, valor, mensagem):
    dados = {"nome": "PC-01", "descricao": "", "observacoes": "", "localizacao": ""}
    dados[campo] = valor
    _, erros = servico.criar(contexto["adm"], contexto["sala"], dados.pop("nome"),
                             str(contexto["computador"].id), **dados)
    assert mensagem in erros[campo][0]


# --- Editar ------------------------------------------------------------------------------

def test_editar_troca_categoria_e_mantem_posicao(contexto, banco):
    notebook = Categoria(nome="Notebook", tipo=TipoCategoria.EQUIPAMENTO, icone="laptop")
    banco.session.add(notebook)
    equipamento, _ = _criar(contexto)
    banco.session.commit()

    erros, foto_antiga = servico.editar(contexto["adm"], equipamento, "NB-01", str(notebook.id))
    banco.session.commit()

    assert erros == {} and foto_antiga is None
    assert equipamento.categoria.nome == "Notebook" and equipamento.nome == "NB-01"
    assert (equipamento.pos_x, equipamento.pos_y) == (D("0.25"), D("0.25"))
    log = banco.session.execute(banco.select(LogEvento).filter_by(acao="EDITAR")).scalar_one()
    assert log.valor_anterior["nome"] == "PC-01" and log.valor_novo["nome"] == "NB-01"


def test_editar_sem_mudanca_nao_gera_log_e_periferico_e_recusado(contexto, banco):
    equipamento, _ = _criar(contexto)
    banco.session.commit()

    assert servico.editar(contexto["adm"], equipamento, "PC-01", str(contexto["computador"].id)) == ({}, None)
    erros, _ = servico.editar(contexto["adm"], equipamento, "PC-01", str(contexto["mouse"].id))
    assert erros == {"categoria": [servico.MSG_CATEGORIA]}
    assert banco.session.execute(banco.select(LogEvento).filter_by(acao="EDITAR")).first() is None
