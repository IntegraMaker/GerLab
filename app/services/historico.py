"""Histórico do equipamento (SPEC-04 RF-017, UC06 FA1; Issue #20). Só leitura.

Nada novo é gravado: o histórico é montado a partir do log de auditoria
(LogEvento), onde cada mudança já foi anotada com autor, data, antes e depois.

Decisões da Issue #20: o mais recente vem primeiro, e os periféricos do
equipamento também aparecem. As ocorrências vêm da própria tabela, porque o log não
guarda o texto delas (Issue #25); as ocultas, só para o Administrador. Solicitações e
chamados entram quando existirem.
"""
from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy import and_, or_
from sqlalchemy.orm import joinedload

from app.domain import texto_rico
from app.domain.exclusao import INCLUIR_EXCLUIDOS
from app.extensions import db
from app.models import Categoria, Equipamento, LogEvento, Ocorrencia, Sala, StatusEquipamento, TamanhoIcone
from app.models.equipamento import ROTULOS_STATUS
from app.services import ocorrencias

TEXTO_LONGO = 120   # acima disso, a página mostra o texto recolhido

CAMPOS = {   # campo no log → como aparece na página, nesta ordem
    "nome": "Nome", "categoria_id": "Categoria", "sala_id": "Sala",
    "equipamento_id": "Equipamento", "status": "Status", "tamanho": "Tamanho do ícone", "localizacao": "Localização",
    "descricao": "Descrição", "observacoes": "Observações",
}


@dataclass
class Mudanca:
    campo: str
    antes: str
    depois: str

    @property
    def longa(self):
        return max(len(self.antes), len(self.depois)) > TEXTO_LONGO


@dataclass
class Evento:
    data_hora: datetime
    autor: str      # só o nome; o e-mail não aparece (SPEC-01 RNF-006)
    titulo: str
    icone: str
    mudancas: list = field(default_factory=list)
    ocorrencia: Ocorrencia | None = None


def do_equipamento(equipamento, com_ocultas=False):
    """Eventos do equipamento, dos seus periféricos e ocorrências, do mais recente ao mais antigo.
    `com_ocultas`: inclui as ocorrências ocultas (só para o Administrador)."""
    # O periférico é achado pelo que o log guardou (e não pelo vínculo atual): se um
    # dia ele for para outro equipamento, o que aconteceu aqui continua aqui.
    deste = {"equipamento_id": equipamento.id}
    registros = db.session.execute(
        db.select(LogEvento).options(joinedload(LogEvento.autor))
        .where(or_(
            and_(LogEvento.entidade == "Equipamento", LogEvento.entidade_id == equipamento.id),
            and_(LogEvento.entidade == "Periferico",
                 or_(LogEvento.valor_anterior.contains(deste),
                     LogEvento.valor_novo.contains(deste)))))
        .order_by(LogEvento.data_hora.desc(), LogEvento.id.desc())
    ).scalars().all()
    nomes = _nomes(registros)
    eventos = [_evento(registro, nomes) for registro in registros]
    eventos += [Evento(o.criada_em, o.autor.nome, "registrou uma ocorrência", "chat-left-text",
                       ocorrencia=o)
                for o in ocorrencias.do_equipamento(equipamento, com_ocultas)]
    return sorted(eventos, key=lambda evento: evento.data_hora, reverse=True)


# --- Ajudantes ---------------------------------------------------------------------

def _evento(registro, nomes):
    titulo, icone = _titulo(registro)
    return Evento(registro.data_hora, registro.autor.nome, titulo, icone,
                  _mudancas(registro, nomes))


def _titulo(registro):
    antes, depois = registro.valor_anterior or {}, registro.valor_novo or {}
    if registro.entidade == "Periferico":
        nome = antes.get("nome") or depois.get("nome") or ""
        alvo = f"o periférico “{nome}”"
    else:
        alvo = "o equipamento"
    if registro.acao == "CRIAR":
        return f"cadastrou {alvo}", "plus-circle"
    if registro.acao == "EDITAR_OBSERVACOES":
        return f"editou as observações d{alvo}", "card-text"
    if registro.acao == "EXCLUIR":
        return f"excluiu {alvo}", "trash"
    if _mudou("equipamento_id", antes, depois):   # só periférico; pode mudar de sala junto
        return f"transferiu {alvo}", "arrow-left-right"
    if _mudou("sala_id", antes, depois):
        return f"moveu {alvo} para outra sala", "arrow-left-right"
    if _mudou("status", antes, depois):
        return f"mudou o status d{alvo}", "activity"
    if _mudou_de_lugar(antes, depois):
        return f"moveu {alvo} na sala", "arrows-move"
    if _mudou("tamanho", antes, depois):
        return f"mudou o tamanho do ícone d{alvo}", "arrows-angle-expand"
    return f"editou {alvo}", "pencil"


def _mudou(campo, antes, depois):
    return campo in antes and campo in depois and antes[campo] != depois[campo]


def _mudou_de_lugar(antes, depois):
    return any(_mudou(eixo, antes, depois) for eixo in ("pos_x", "pos_y"))


def _mudancas(registro, nomes):
    """O que mudou, campo por campo. Cadastro e exclusão não têm "antes e depois"."""
    antes, depois = registro.valor_anterior or {}, registro.valor_novo or {}
    mudancas = [Mudanca(rotulo, _texto(campo, antes[campo], nomes),
                        _texto(campo, depois[campo], nomes))
                for campo, rotulo in CAMPOS.items() if _mudou(campo, antes, depois)]
    for mudanca in mudancas:   # o histórico mostra só as palavras das observações
        if mudanca.campo == CAMPOS["observacoes"] and mudanca.antes == mudanca.depois:
            mudanca.antes, mudanca.depois = "mesmo texto", "outra formatação"
    if _mudou_de_lugar(antes, depois):
        mudancas.append(Mudanca("Posição", _posicao(antes), _posicao(depois)))
    if _mudou("foto", antes, depois):   # o nome do arquivo é aleatório: não diz nada a ninguém
        mudancas.append(Mudanca("Foto", "com foto" if antes["foto"] else "sem foto",
                                "foto nova" if depois["foto"] else "sem foto"))
    return mudancas


def _texto(campo, valor, nomes):
    if campo in nomes:
        return nomes[campo].get(valor, "(não encontrado)")
    if campo == "status":
        return ROTULOS_STATUS[StatusEquipamento[valor]][0]
    if campo == "observacoes":
        return texto_rico.sem_formatacao(valor) or "(vazio)"
    if campo == "tamanho":
        return TamanhoIcone[valor].rotulo
    return valor or "(vazio)"


def _posicao(valores):
    x, y = (str(valores.get(eixo, "?")).replace(".", ",") for eixo in ("pos_x", "pos_y"))
    return f"{x} m; {y} m"


def _nomes(registros):
    """{campo: {id: nome}}: o log guarda só o id de salas, categorias e equipamentos."""
    def buscar(campo, modelo, nome):
        ids = {valores[campo] for r in registros for valores in (r.valor_anterior, r.valor_novo)
               if valores and campo in valores}
        # Inclui os excluídos: o item pode ter sido apagado depois, mas o passado não muda.
        itens = db.session.execute(db.select(modelo).where(modelo.id.in_(ids)),
                                   execution_options={INCLUIR_EXCLUIDOS: True}).scalars()
        return {item.id: nome(item) for item in itens}

    return {"categoria_id": buscar("categoria_id", Categoria, lambda c: c.nome),
            "sala_id": buscar("sala_id", Sala, lambda s: f"{s.nome} ({s.bloco})"),
            "equipamento_id": buscar("equipamento_id", Equipamento, lambda e: e.nome)}
