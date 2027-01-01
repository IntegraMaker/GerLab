"""Testes da Issue #24 (P-024): motor de transições de status (SPEC-06 §3, RF-014).

Obrigatórios: (1) cada transição válida aceita pelo perfil correto; (2) transição inexistente
→ 409; (3) versão desatualizada → 409; (4) Estudante tentando T2 → 403.
"""
import threading
from decimal import Decimal as D

import pytest

from app.domain.erros import ConflitoDeEstado, PermissaoNegada
from app.domain.transicoes import REGRAS, Transicao as T, mudar_status
from app.extensions import db
from app.models import (Categoria, Equipamento, LogEvento, Perfil, Sala, StatusEquipamento as S,
                        TipoCategoria, Usuario)
from app.services import equipamentos, historico

# A tabela T1–T7 da SPEC-06, escrita de novo aqui para conferir a do código.
TABELA = [
    (T.REPORTAR_FALHA, S.VERDE, S.VERMELHO),
    (T.FALSO_ALARME, S.VERMELHO, S.VERDE),
    (T.ABRIR_CHAMADO, S.VERMELHO, S.AMARELO),
    (T.ABRIR_CHAMADO_PREVENTIVO, S.VERDE, S.AMARELO),
    (T.FECHAR_CONSERTADO, S.AMARELO, S.VERDE),
    (T.FECHAR_SEM_CONSERTO, S.AMARELO, S.VERMELHO),
    (T.CANCELAR_CHAMADO, S.AMARELO, S.VERDE),
    (T.CANCELAR_CHAMADO, S.AMARELO, S.VERMELHO),
]
VALIDAS = {(t, de) for t, de, _ in TABELA}
INVALIDAS = [(t, s) for t in T if t is not T.EXCLUIR for s in S if (t, s) not in VALIDAS]


class Cena:
    def __init__(self, banco):
        self.banco = banco
        self.pessoas = {}
        for perfil in Perfil:
            p = Usuario(nome=perfil.name, email=f"{perfil.name.lower()}@ifpb.edu.br",
                        perfil=perfil, ativo=True, confirmado=True)
            p.definir_senha("Segredo123")
            self.pessoas[perfil] = p
        sala = Sala(nome="Lab 1", bloco="Bloco C", largura_m=D(12), comprimento_m=D(8))
        pc = Categoria(nome="Computador", tipo=TipoCategoria.EQUIPAMENTO, icone="pc-display")
        banco.session.add_all([*self.pessoas.values(), sala, pc])
        banco.session.flush()
        self.pc = Equipamento(sala_id=sala.id, categoria_id=pc.id, nome="PC-01",
                              pos_x=D(2), pos_y=D(2))
        banco.session.add(self.pc)
        banco.session.commit()
        self.adm = self.pessoas[Perfil.ADMINISTRADOR]
        self.estudante = self.pessoas[Perfil.ESTUDANTE]

    def em(self, status):
        """Prepara o equipamento já neste status."""
        self.pc.status = status
        self.banco.session.commit()
        return self.pc

    def mudar(self, transicao, autor=None, versao=None, para=S.VERDE):
        extras = {}
        if transicao is T.FALSO_ALARME:
            extras["justificativa"] = "Era só o cabo solto"
        if transicao is T.CANCELAR_CHAMADO:
            extras["status_anterior"] = para
        mudar_status(autor or self.adm, self.pc, transicao,
                     self.pc.versao if versao is None else versao, **extras)
        self.banco.session.commit()

    def logs(self):
        return self.banco.session.execute(
            self.banco.select(LogEvento).order_by(LogEvento.id)).scalars().all()

    def nada_mudou(self, status, versao=1):
        self.banco.session.rollback()
        self.banco.session.expire_all()
        return (self.pc.status, self.pc.versao, self.logs()) == (status, versao, [])


@pytest.fixture
def cena(app, banco):
    with app.test_request_context():
        yield Cena(banco)


# --- 1. Transições válidas ---------------------------------------------------------

@pytest.mark.parametrize("transicao, de, para", TABELA)
def test_transicao_valida_muda_status_versao_e_log(cena, transicao, de, para):
    cena.em(de)
    cena.mudar(transicao, para=para)
    cena.banco.session.expire_all()
    assert (cena.pc.status, cena.pc.versao) == (para, 2)
    (log,) = cena.logs()
    assert (log.acao, log.autor_id) == ("MUDAR_STATUS", cena.adm.id)
    assert log.valor_anterior == {"status": de.name}
    assert (log.valor_novo["status"], log.valor_novo["transicao"]) == (para.name, transicao.value)


@pytest.mark.parametrize("perfil", list(Perfil))
def test_qualquer_perfil_reporta_falha(cena, perfil):
    cena.mudar(T.REPORTAR_FALHA, autor=cena.pessoas[perfil])
    assert cena.pc.status == S.VERMELHO


def test_toda_transicao_tem_regra():
    assert set(REGRAS) == set(T)


# --- 2. Transições inexistentes → 409 ----------------------------------------------

@pytest.mark.parametrize("transicao, status", INVALIDAS)
def test_transicao_fora_da_tabela_e_recusada(cena, transicao, status):
    cena.em(status)
    with pytest.raises(ConflitoDeEstado):
        cena.mudar(transicao)
    assert cena.nada_mudou(status)


# --- 3. Concorrência → 409 ---------------------------------------------------------

def test_versao_desatualizada_e_recusada_mesmo_com_o_status_igual(cena):
    vista = cena.pc.versao
    cena.mudar(T.REPORTAR_FALHA)
    cena.mudar(T.FALSO_ALARME)          # Verde de novo, mas não é mais o mesmo momento
    with pytest.raises(ConflitoDeEstado):
        cena.mudar(T.REPORTAR_FALHA, versao=vista)
    cena.banco.session.rollback()
    assert (cena.pc.status, cena.pc.versao, len(cena.logs())) == (S.VERDE, 3, 2)


def test_dois_falsos_alarmes_ao_mesmo_tempo(cena, app):
    """O segundo pedido espera o primeiro terminar e então é recusado (SPEC-06 §7, cenário 4)."""
    cena.em(S.VERMELHO)
    pc_id, adm_id, resultado = cena.pc.id, cena.adm.id, []
    leu = threading.Event()

    def segundo():
        with app.app_context():
            pc, adm = db.session.get(Equipamento, pc_id), db.session.get(Usuario, adm_id)
            versao = pc.versao
            leu.set()
            try:
                mudar_status(adm, pc, T.FALSO_ALARME, versao, justificativa="Também vi")
                db.session.commit()
                resultado.append("aceito")
            except ConflitoDeEstado:
                resultado.append("409")
            finally:
                db.session.remove()

    mudar_status(cena.adm, cena.pc, T.FALSO_ALARME, 1, justificativa="Cabo solto")
    cena.banco.session.flush()          # mudou, mas ainda sem commit: a linha está travada
    outro = threading.Thread(target=segundo, daemon=True)
    outro.start()
    assert leu.wait(10)
    outro.join(0.5)
    assert outro.is_alive() and resultado == []   # está esperando
    cena.banco.session.commit()
    outro.join(10)
    assert resultado == ["409"]
    assert (cena.pc.status, cena.pc.versao, len(cena.logs())) == (S.VERDE, 2, 1)


def test_editar_o_equipamento_nao_muda_a_versao(cena):
    vista = cena.pc.versao
    erros, _ = equipamentos.editar(cena.adm, cena.pc, "PC-99", cena.pc.categoria_id)
    cena.banco.session.commit()
    assert erros == {} and cena.pc.versao == vista
    cena.mudar(T.REPORTAR_FALHA, autor=cena.estudante, versao=vista)
    assert cena.pc.status == S.VERMELHO


# --- 4. Perfil sem permissão → 403 --------------------------------------------------

@pytest.mark.parametrize("perfil", [Perfil.ESTUDANTE, Perfil.SERVIDOR])
@pytest.mark.parametrize("transicao, de, para", TABELA[1:])
def test_so_administrador_faz_t2_a_t7(cena, perfil, transicao, de, para):
    cena.em(de)
    with pytest.raises(PermissaoNegada):
        cena.mudar(transicao, autor=cena.pessoas[perfil], para=para)
    assert cena.nada_mudou(de)


@pytest.mark.parametrize("htmx", [False, True])
def test_permissao_negada_vira_403(app, client, htmx):
    @app.get("/teste/negada")
    def negada():
        raise PermissaoNegada

    resposta = client.get("/teste/negada", headers={"HX-Request": "true"} if htmx else {})
    assert resposta.status_code == 403
    assert ("<html" in resposta.get_data(as_text=True)) is not htmx


# --- Justificativa, cancelamento e log ------------------------------------------------

def test_falso_alarme_exige_justificativa_e_guarda_no_log(cena):
    cena.em(S.VERMELHO)
    with pytest.raises(ValueError):
        mudar_status(cena.adm, cena.pc, T.FALSO_ALARME, 1, justificativa="  ")
    assert cena.nada_mudou(S.VERMELHO)
    cena.mudar(T.FALSO_ALARME)
    assert cena.logs()[0].valor_novo["justificativa"] == "Era só o cabo solto"


@pytest.mark.parametrize("anterior", [None, S.AMARELO])
def test_cancelar_exige_status_anterior_valido(cena, anterior):
    cena.em(S.AMARELO)
    with pytest.raises(ValueError):
        mudar_status(cena.adm, cena.pc, T.CANCELAR_CHAMADO, 1, status_anterior=anterior)
    assert cena.nada_mudou(S.AMARELO)


def test_mudanca_e_log_sao_desfeitos_juntos(cena):
    mudar_status(cena.adm, cena.pc, T.REPORTAR_FALHA, 1)
    cena.banco.session.flush()
    assert cena.nada_mudou(S.VERDE)


def test_mudanca_aparece_no_historico(cena):
    cena.mudar(T.REPORTAR_FALHA, autor=cena.estudante)
    (evento,) = historico.do_equipamento(cena.pc)
    assert evento.titulo == "mudou o status do equipamento"
    assert [(m.antes, m.depois) for m in evento.mudancas] == [("Operacional", "Falha")]


# --- T8: exclusão ---------------------------------------------------------------------

@pytest.mark.parametrize("status", list(S))
def test_excluir_vale_em_qualquer_status(cena, status):
    cena.em(status)
    equipamentos.excluir(cena.adm, cena.pc)
    cena.banco.session.commit()
    assert cena.pc.excluido
    assert (cena.pc.status_antes_exclusao, cena.pc.versao) == (status, 2)


def test_excluir_so_administrador(cena):
    with pytest.raises(PermissaoNegada):
        equipamentos.excluir(cena.estudante, cena.pc)
    assert cena.nada_mudou(S.VERDE) and not cena.pc.excluido


def test_equipamento_excluido_nao_muda_de_status_nem_e_excluido_de_novo(cena):
    equipamentos.excluir(cena.adm, cena.pc)
    cena.banco.session.commit()
    with pytest.raises(ConflitoDeEstado):
        cena.mudar(T.REPORTAR_FALHA)
    with pytest.raises(ConflitoDeEstado):
        equipamentos.excluir(cena.adm, cena.pc)
