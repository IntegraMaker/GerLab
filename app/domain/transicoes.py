"""Motor de transições de status do equipamento (SPEC-06 §3, RF-014; Issue #24).

É o único lugar que muda o status. Cada linha da tabela da SPEC vira uma linha de `REGRAS`.
Para cada pedido, confere nesta ordem:
1. a pessoa pode fazer isso?                     não → PermissaoNegada (403)
2. o equipamento mudou desde que ela o viu?      sim → ConflitoDeEstado (409)
3. a mudança vale para o status atual?           não → ConflitoDeEstado (409)

Não faz commit: quem chama confirma a mudança e o log juntos (SPEC-01 RF-016).
Ocorrências, chamados e avisos ficam com quem chama (Issues #25 em diante).

Decisões da Issue #24:
- `versao` só aumenta quando o status muda ou o equipamento é excluído. Mover ou editar
  o equipamento não atrapalha quem está reportando uma falha.
- A descrição da falha (T1) não entra no log, que não pode ser alterado: fica só na
  ocorrência, que o Administrador pode ocultar.
"""
import enum
from dataclasses import dataclass

from app.domain.auditoria import registrar_evento
from app.domain.erros import ConflitoDeEstado, PermissaoNegada
from app.domain.exclusao import INCLUIR_EXCLUIDOS
from app.domain.permissoes import Acao, pode
from app.extensions import db
from app.models import Equipamento, StatusEquipamento

VERDE, AMARELO, VERMELHO = (StatusEquipamento.VERDE, StatusEquipamento.AMARELO,
                            StatusEquipamento.VERMELHO)


class Transicao(enum.Enum):
    REPORTAR_FALHA = "T1"
    FALSO_ALARME = "T2"
    ABRIR_CHAMADO = "T3"
    ABRIR_CHAMADO_PREVENTIVO = "T4"
    FECHAR_CONSERTADO = "T5"
    FECHAR_SEM_CONSERTO = "T6"
    CANCELAR_CHAMADO = "T7"
    EXCLUIR = "T8"


@dataclass(frozen=True)
class Regra:
    de: frozenset                     # status de onde pode sair
    para: StatusEquipamento | None    # None: depende do caso (T7) ou não muda (T8)
    acao: Acao                        # quem pode: a linha da matriz de permissões


REGRAS = {
    Transicao.REPORTAR_FALHA: Regra(frozenset({VERDE}), VERMELHO, Acao.REPORTAR_FALHA),
    Transicao.FALSO_ALARME: Regra(frozenset({VERMELHO}), VERDE, Acao.MODERAR),
    Transicao.ABRIR_CHAMADO: Regra(frozenset({VERMELHO}), AMARELO, Acao.GERENCIAR_CHAMADOS),
    Transicao.ABRIR_CHAMADO_PREVENTIVO: Regra(frozenset({VERDE}), AMARELO,
                                              Acao.GERENCIAR_CHAMADOS),
    Transicao.FECHAR_CONSERTADO: Regra(frozenset({AMARELO}), VERDE, Acao.GERENCIAR_CHAMADOS),
    Transicao.FECHAR_SEM_CONSERTO: Regra(frozenset({AMARELO}), VERMELHO, Acao.GERENCIAR_CHAMADOS),
    Transicao.CANCELAR_CHAMADO: Regra(frozenset({AMARELO}), None, Acao.GERENCIAR_CHAMADOS),
    Transicao.EXCLUIR: Regra(frozenset(StatusEquipamento), None, Acao.GERENCIAR_CADASTROS),
}


def mudar_status(autor, equipamento, transicao, versao, *, justificativa=None,
                 status_anterior=None):
    """Aplica T1 a T7 e registra no log.

    `versao`: a que a pessoa estava vendo na tela (número inteiro).
    `justificativa`: obrigatória no falso alarme (RF-031); vai para o log.
    `status_anterior`: só no cancelamento (T7), o status de antes de abrir o chamado.
    """
    if transicao is Transicao.EXCLUIR:
        raise ValueError("Para excluir, use app.services.equipamentos.excluir.")
    _conferir(autor, equipamento, transicao, versao)

    # Falhas de quem programou a tela, não de quem a usa: a tela confere antes.
    justificativa = (justificativa or "").strip()
    if transicao is Transicao.FALSO_ALARME and not justificativa:
        raise ValueError("O falso alarme exige justificativa.")
    novo = REGRAS[transicao].para
    if transicao is Transicao.CANCELAR_CHAMADO:
        if status_anterior not in (VERDE, VERMELHO):
            raise ValueError("Cancelar exige o status anterior ao chamado: VERDE ou VERMELHO.")
        novo = status_anterior

    antigo = equipamento.status
    equipamento.status = novo
    equipamento.versao += 1
    detalhes = {"status": novo.name, "transicao": transicao.value}
    if justificativa:
        detalhes["justificativa"] = justificativa
    registrar_evento(autor, "Equipamento", equipamento.id, "MUDAR_STATUS",
                     anterior={"status": antigo.name}, novo=detalhes)


def preparar_exclusao(autor, equipamento):
    """T8: confere, guarda o status e aumenta a versão. Quem marca como excluído e registra
    no log é app/services/equipamentos.excluir. Cancelar o chamado antes: Issue #33."""
    _conferir(autor, equipamento, Transicao.EXCLUIR)
    equipamento.status_antes_exclusao = equipamento.status
    equipamento.versao += 1


def _conferir(autor, equipamento, transicao, versao=None):
    regra = REGRAS[transicao]
    if not pode(autor, regra.acao):
        raise PermissaoNegada
    # Trava a linha até o commit e relê os dados: de dois pedidos ao mesmo tempo, o
    # segundo espera o primeiro e então enxerga a versão nova.
    db.session.execute(
        db.select(Equipamento).where(Equipamento.id == equipamento.id).with_for_update()
        .execution_options(populate_existing=True, **{INCLUIR_EXCLUIDOS: True})
    ).scalar_one()
    if equipamento.excluido:
        raise ConflitoDeEstado("O equipamento foi excluído.")
    if transicao is not Transicao.EXCLUIR and versao != equipamento.versao:
        raise ConflitoDeEstado("O equipamento mudou depois que a pessoa o viu.")
    if equipamento.status not in regra.de:
        raise ConflitoDeEstado("A mudança não vale para o status atual.")
