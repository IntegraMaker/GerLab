"""Testes da Issue #16 (P-016), Etapa 3: exclusões em cascata (RN-002, RF-011),
categoria em uso (RF-028, ALT-004) e redução de sala (RF-006, ALT-005, ALT-008)."""
from decimal import Decimal

import pytest

from app.models import (Categoria, Equipamento, LogEvento, Perfil, Periferico, Sala,
                        StatusEquipamento, TamanhoIcone, TipoCategoria, Usuario)
from app.services import categorias as servico_categorias
from app.services import equipamentos as servico_equipamentos
from app.services import perifericos as servico_perifericos
from app.services import salas as servico_salas

D = Decimal


@pytest.fixture
def c(app, banco):
    """Lab 1 (12 × 8 m) com PC-01 em (10; 6) + Mouse USB, e PC-02 em (0,25; 0,25)."""
    adm = Usuario(nome="Adm", email="adm@ifpb.edu.br", perfil=Perfil.ADMINISTRADOR,
                  ativo=True, confirmado=True)
    adm.definir_senha("Segredo123")
    sala = Sala(nome="Lab 1", bloco="Bloco C", largura_m=D("12"), comprimento_m=D("8"))
    outra = Sala(nome="Lab 2", bloco="Bloco C", largura_m=D("6"), comprimento_m=D("6"))
    computador = Categoria(nome="Computador", tipo=TipoCategoria.EQUIPAMENTO, icone="pc-display")
    projetor = Categoria(nome="Projetor", tipo=TipoCategoria.EQUIPAMENTO, icone="projector")
    mouse = Categoria(nome="Mouse", tipo=TipoCategoria.PERIFERICO, icone="mouse")
    banco.session.add_all([adm, sala, outra, computador, projetor, mouse])
    banco.session.flush()
    pc1 = Equipamento(sala_id=sala.id, categoria_id=computador.id, nome="PC-01",
                      pos_x=D("10"), pos_y=D("6"), status=StatusEquipamento.AMARELO)
    pc2 = Equipamento(sala_id=sala.id, categoria_id=computador.id, nome="PC-02",
                      pos_x=D("0.25"), pos_y=D("0.25"))
    pc3 = Equipamento(sala_id=outra.id, categoria_id=computador.id, nome="PC-03",
                      pos_x=D("0.25"), pos_y=D("0.25"))
    banco.session.add_all([pc1, pc2, pc3])
    banco.session.flush()
    mouse_usb = Periferico(equipamento_id=pc1.id, categoria_id=mouse.id, nome="Mouse USB")
    banco.session.add(mouse_usb)
    banco.session.commit()
    with app.test_request_context():
        yield {"adm": adm, "sala": sala, "outra": outra, "computador": computador,
               "projetor": projetor, "mouse": mouse, "pc1": pc1, "pc2": pc2, "pc3": pc3,
               "mouse_usb": mouse_usb}


def _todos(banco, modelo):
    """Linhas do modelo, inclusive as excluídas (para conferir a marcação)."""
    banco.session.expire_all()
    return banco.session.execute(
        banco.select(modelo).order_by(modelo.id).execution_options(incluir_excluidos=True)
    ).scalars().all()


def _logs(banco, entidade, acao):
    return banco.session.execute(
        banco.select(LogEvento).filter_by(entidade=entidade, acao=acao)).scalars().all()


# --- Excluir sala: cascata com o mesmo exclusao_id (RN-002; SPEC-03 §7) -----------------------

def test_excluir_sala_leva_equipamentos_e_perifericos_com_o_mesmo_id(c, banco):
    exclusao_id = servico_salas.excluir(c["adm"], c["sala"])
    banco.session.commit()

    sala, outra = _todos(banco, Sala)
    pc1, pc2, pc3 = _todos(banco, Equipamento)
    (mouse,) = _todos(banco, Periferico)
    assert sala.exclusao_id == pc1.exclusao_id == pc2.exclusao_id == mouse.exclusao_id == exclusao_id
    assert pc1.status_antes_exclusao == StatusEquipamento.AMARELO   # para a futura restauração
    assert not outra.excluido and not pc3.excluido                   # outra sala não muda
    assert len(_logs(banco, "Equipamento", "EXCLUIR")) == 2
    assert len(_logs(banco, "Periferico", "EXCLUIR")) == 1


def test_afetados_lista_equipamentos_e_seus_perifericos(c):
    afetados = servico_salas.afetados(c["sala"])
    assert [(e.nome, [p.nome for p in ps]) for e, ps in afetados] == [
        ("PC-01", ["Mouse USB"]), ("PC-02", [])]


# --- Excluir equipamento: leva os periféricos (RN-002) ---------------------------------------

def test_excluir_equipamento_leva_seus_perifericos_e_libera_a_posicao(c, banco):
    servico_equipamentos.excluir(c["adm"], c["pc1"])
    banco.session.commit()

    pc1, pc2, _ = _todos(banco, Equipamento)
    (mouse,) = _todos(banco, Periferico)
    assert pc1.excluido and mouse.excluido and mouse.exclusao_id == pc1.exclusao_id
    assert not pc2.excluido and not c["sala"].excluido
    assert [e.nome for e in servico_equipamentos.listar(c["sala"])] == ["PC-02"]


def test_excluir_periferico_nao_mexe_no_equipamento(c, banco):
    servico_perifericos.excluir(c["adm"], c["mouse_usb"])
    banco.session.commit()

    (mouse,) = _todos(banco, Periferico)
    assert mouse.excluido and not _todos(banco, Equipamento)[0].excluido
    assert servico_perifericos.por_equipamento(c["sala"]) == {}


def test_periferico_em_equipamento_ja_excluido_e_recusado(c, banco):
    servico_equipamentos.excluir(c["adm"], c["pc2"])
    banco.session.commit()

    periferico, erros = servico_perifericos.criar(c["adm"], c["pc2"], "Teclado", str(c["mouse"].id))
    assert periferico is None and erros == {"geral": [servico_perifericos.MSG_EQUIPAMENTO_EXCLUIDO]}


# --- Categoria em uso não é excluída (ALT-004, teste obrigatório da P-013) ---------------------

def test_categoria_de_equipamento_em_uso_nao_e_excluida_e_lista_os_itens(c, banco):
    itens = servico_categorias.excluir(c["adm"], c["computador"])
    banco.session.rollback()

    assert itens == ["PC-01 — Lab 1 (Bloco C)", "PC-02 — Lab 1 (Bloco C)",
                     "PC-03 — Lab 2 (Bloco C)"]
    assert not _todos(banco, Categoria)[0].excluido
    assert _logs(banco, "Categoria", "EXCLUIR") == []


def test_categoria_de_periferico_em_uso_lista_onde_esta(c):
    assert servico_categorias.em_uso(c["mouse"]) == ["Mouse USB — em PC-01, Lab 1 (Bloco C)"]


def test_categoria_sem_uso_ou_so_com_itens_excluidos_e_excluida(c, banco):
    assert servico_categorias.excluir(c["adm"], c["projetor"]) == []   # nunca usada
    servico_perifericos.excluir(c["adm"], c["mouse_usb"])               # único uso excluído
    assert servico_categorias.excluir(c["adm"], c["mouse"]) == []
    banco.session.commit()

    assert [cat.nome for cat in servico_categorias.listar()] == ["Computador"]


def test_categoria_excluida_nao_serve_para_item_novo(c, banco):
    servico_categorias.excluir(c["adm"], c["projetor"])
    banco.session.commit()

    _, erros = servico_equipamentos.criar(c["adm"], c["outra"], "Proj-01", str(c["projetor"].id))
    assert erros == {"categoria": [servico_equipamentos.MSG_CATEGORIA]}


# --- Reduzir sala deixando equipamento fora (ALT-005; SPEC-03 §8 cenário 1) --------------------

def test_reduzir_para_5x5_com_equipamento_em_10x6_e_recusado_listando(c, banco):
    erros = servico_salas.editar(c["adm"], c["sala"], "Lab 1", "Bloco C", "5", "5")
    banco.session.rollback()

    assert erros["geral"] == [servico_salas.MSG_FORA]
    assert [e.nome for e in erros["fora"]] == ["PC-01"]
    banco.session.refresh(c["sala"])
    assert (c["sala"].largura_m, c["sala"].comprimento_m) == (D("12"), D("8"))
    assert _logs(banco, "Sala", "EDITAR") == []


def test_reduzir_sem_deixar_ninguem_fora_e_aceito(c, banco):
    # PC-01 é Pequeno (0,45 m) e está em (10; 6): a borda dele fica em 10,225 × 6,225.
    assert servico_salas.editar(c["adm"], c["sala"], "Lab 1", "Bloco C", "10,23", "6,23") == {}
    banco.session.commit()
    assert (c["sala"].largura_m, c["sala"].comprimento_m) == (D("10.23"), D("6.23"))


@pytest.mark.parametrize("tamanho, largura, comprimento", [
    ("PEQUENO", "10,22", "8"), ("PEQUENO", "12", "6,22"),   # o centro cabe, mas a borda não
    ("GRANDE", "10,67", "8"),                               # borda em 10,675
])
def test_reduzir_cortando_o_icone_e_recusado(c, banco, tamanho, largura, comprimento):
    """ALT-008: conta o ícone inteiro, com o tamanho dele."""
    c["pc1"].tamanho = TamanhoIcone[tamanho]
    banco.session.commit()
    erros = servico_salas.editar(c["adm"], c["sala"], "Lab 1", "Bloco C", largura, comprimento)
    assert [e.nome for e in erros["fora"]] == ["PC-01"]


def test_grande_encostado_na_parede_nao_impede_reduzir(c, banco):
    c["pc1"].tamanho = TamanhoIcone.GRANDE
    banco.session.commit()
    assert servico_salas.editar(c["adm"], c["sala"], "Lab 1", "Bloco C", "10,68", "8") == {}


def test_icone_ja_cortado_nao_impede_renomear_nem_aumentar(c, banco):
    """ALT-008: a conferência só vale quando a sala diminui."""
    c["pc1"].pos_x = D("11.90")   # sala reduzida antes da ALT-008
    banco.session.commit()
    assert servico_salas.editar(c["adm"], c["sala"], "Lab 9", "Bloco C", "12", "8") == {}
    assert servico_salas.editar(c["adm"], c["sala"], "Lab 9", "Bloco C", "12,05", "8") == {}


def test_equipamento_excluido_nao_impede_reduzir(c, banco):
    servico_equipamentos.excluir(c["adm"], c["pc1"])
    banco.session.commit()

    assert servico_salas.editar(c["adm"], c["sala"], "Lab 1", "Bloco C", "5", "5") == {}
