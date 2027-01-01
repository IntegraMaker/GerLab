"""Detalhes de um equipamento na planta (SPEC-04 RF-023; Issue #18). Só leitura."""
from dataclasses import dataclass

from app.models import Equipamento, Ocorrencia, StatusEquipamento
from app.services import equipamentos, ocorrencias


@dataclass
class Detalhes:
    equipamento: Equipamento
    perifericos: list
    aguardando_triagem: bool   # mostra "Falha · aguardando triagem" (Decisão P10.4)
    ultima_ocorrencia: Ocorrencia | None   # a mais nova que não está oculta (Issue #25)


def detalhar(equipamento):
    """Dados do painel de detalhes; None se não há equipamento."""
    if equipamento is None:
        return None
    return Detalhes(equipamento=equipamento,
                    perifericos=equipamentos.perifericos_de(equipamento),
                    aguardando_triagem=(equipamento.status is StatusEquipamento.VERMELHO
                                        and tem_solicitacao_pendente(equipamento)),
                    ultima_ocorrencia=ocorrencias.ultima(equipamento))


def tem_solicitacao_pendente(equipamento):
    """Há solicitação de chamado PENDENTE para o equipamento?

    As solicitações só existem a partir da Issue #28, que troca esta resposta
    fixa pela consulta de verdade (decisão da Issue #18, SPEC-04 §8)."""
    return False
