"""Salas (SPEC-03 RF-006, RF-011, UC13; Issue #14).

Nenhuma função faz commit: quem chama (a rota) confirma tudo de uma vez,
junto com o registro de auditoria (SPEC-01 RN-001/RF-016).
Quem pode usar (só Administrador) é conferido na rota, pelo @exige.

Issue #16, Etapa 3: reduzir a sala deixando equipamento fora é recusado, com a
lista dos itens (RF-006, ALT-005); excluir a sala leva junto seus equipamentos e
periféricos, com o mesmo exclusao_id (RN-002).
"""
import re
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from app.domain.auditoria import registrar_evento
from app.extensions import db
from app.models import Sala
from app.models.sala import BLOCO_MAX, NOME_MAX, OBSERVACOES_MAX
from app.services import equipamentos as servico_equipamentos

MSG_NOME_REPETIDO = "Já existe uma sala com este nome neste bloco."
MSG_DIMENSAO = "Informe um número maior que 0 e até 100, com no máximo duas casas decimais (ex.: 12,5)."
MSG_FORA = ("Com essas medidas, os equipamentos abaixo ficariam fora da sala, inteiros ou em parte. "
            "Reposicione-os antes de reduzir a sala.")
LIMITE_M = Decimal("100")

# Até 3 dígitos inteiros e, se houver, vírgula ou ponto com 1 ou 2 casas: "12", "12,5", "7.25".
_FORMATO_DIMENSAO = re.compile(r"[0-9]{1,3}([.,][0-9]{1,2})?")


def listar():
    """Salas ativas, por bloco e depois por nome."""
    return db.session.execute(
        db.select(Sala).order_by(func.lower(Sala.bloco), func.lower(Sala.nome))
    ).scalars().all()


def ler_dimensao(texto):
    """Converte o texto digitado em Decimal (metros). Devolve None se for inválido.

    Aceita vírgula ou ponto (decisão da Issue #14). Recusa 0, negativos, texto,
    mais de duas casas decimais e valores acima de 100 m (SPEC-03 RF-006).
    """
    texto = (texto or "").strip()
    if not _FORMATO_DIMENSAO.fullmatch(texto):
        return None          # "abc", "-1", "12,345", "" ...
    valor = Decimal(texto.replace(",", "."))
    if valor <= 0 or valor > LIMITE_M:
        return None          # 0 ou 100,01
    return valor


def criar(autor, nome, bloco, largura, comprimento, observacoes=""):
    """Cria a sala. Devolve (sala, {}) ou (None, {campo: [mensagens]})."""
    dados, erros = _validar(nome, bloco, largura, comprimento, observacoes)
    if erros:
        return None, erros

    sala = Sala(**dados)
    if not _gravar(lambda: db.session.add(sala)):
        return None, {"nome": [MSG_NOME_REPETIDO]}
    registrar_evento(autor, "Sala", sala.id, "CRIAR", novo=_foto(sala))
    return sala, {}


def editar(autor, sala, nome, bloco, largura, comprimento, observacoes=""):
    """Altera os dados da sala. Devolve {} ou os erros.

    Se a redução deixar equipamentos fora, devolve {"geral": [MSG_FORA], "fora": [equipamentos]}.
    """
    dados, erros = _validar(nome, bloco, largura, comprimento, observacoes, ignorar_id=sala.id)
    if erros:
        return erros

    # Trava a sala: ninguém cadastra equipamento nela enquanto conferimos as medidas.
    _travar(sala)
    # Só ao diminuir: trocar o nome ou aumentar a sala não deixa ninguém fora (ALT-008).
    diminuiu = (dados["largura_m"] < sala.largura_m
                or dados["comprimento_m"] < sala.comprimento_m)
    fora = diminuiu and servico_equipamentos.fora_da_sala(
        sala, dados["largura_m"], dados["comprimento_m"])
    if fora:
        return {"geral": [MSG_FORA], "fora": fora}

    antes = _foto(sala)
    if all(getattr(sala, campo) == valor for campo, valor in dados.items()):
        return {}   # nada mudou: nada a registrar

    def mudar():
        for campo, valor in dados.items():
            setattr(sala, campo, valor)

    if not _gravar(mudar):
        return {"nome": [MSG_NOME_REPETIDO]}
    registrar_evento(autor, "Sala", sala.id, "EDITAR", anterior=antes, novo=_foto(sala))
    return {}


def afetados(sala):
    """[(equipamento, [periféricos])] que sairão junto com a sala (tela de confirmação, RF-011)."""
    return [(e, servico_equipamentos.perifericos_de(e)) for e in servico_equipamentos.listar(sala)]


def excluir(autor, sala):
    """Exclusão lógica (RN-002), depois da tela de confirmação. O nome fica livre no bloco.

    Equipamentos e periféricos da sala saem junto, com o mesmo exclusao_id.
    """
    _travar(sala)   # nenhum equipamento novo entra enquanto excluímos
    exclusao_id = sala.excluir(autor)
    registrar_evento(autor, "Sala", sala.id, "EXCLUIR", anterior=_foto(sala),
                     novo={"exclusao_id": str(exclusao_id)})
    for equipamento in servico_equipamentos.listar(sala):
        servico_equipamentos.excluir(autor, equipamento, exclusao_id)
    return exclusao_id


# --- Ajudantes ---------------------------------------------------------------------

def _validar(nome, bloco, largura, comprimento, observacoes, ignorar_id=None):
    """Confere tudo e devolve (dados limpos, erros)."""
    nome = (nome or "").strip()
    bloco = (bloco or "").strip()
    observacoes = (observacoes or "").strip()
    largura_ok = ler_dimensao(largura)
    comprimento_ok = ler_dimensao(comprimento)

    erros = {}
    _texto_obrigatorio(erros, "nome", nome, NOME_MAX)
    _texto_obrigatorio(erros, "bloco", bloco, BLOCO_MAX)
    if "nome" not in erros and "bloco" not in erros and _nome_em_uso(nome, bloco, ignorar_id):
        erros["nome"] = [MSG_NOME_REPETIDO]
    if largura_ok is None:
        erros["largura"] = [MSG_DIMENSAO]
    if comprimento_ok is None:
        erros["comprimento"] = [MSG_DIMENSAO]
    if len(observacoes) > OBSERVACOES_MAX:
        erros["observacoes"] = [f"As observações podem ter no máximo {OBSERVACOES_MAX} caracteres."]

    dados = {"nome": nome, "bloco": bloco, "largura_m": largura_ok,
             "comprimento_m": comprimento_ok, "observacoes": observacoes}
    return dados, erros


def _texto_obrigatorio(erros, campo, valor, maximo):
    if not valor:
        erros[campo] = [f"Informe o {campo}."]
    elif len(valor) > maximo:
        erros[campo] = [f"O {campo} pode ter no máximo {maximo} caracteres."]


def _nome_em_uso(nome, bloco, ignorar_id):
    """Mesmo nome no mesmo bloco entre as ATIVAS, sem diferenciar maiúsculas."""
    consulta = db.select(Sala.id).where(
        func.lower(Sala.nome) == nome.lower(),
        func.lower(Sala.bloco) == bloco.lower(),
    )
    if ignorar_id is not None:
        consulta = consulta.where(Sala.id != ignorar_id)
    return db.session.execute(consulta).first() is not None


def _travar(sala):
    db.session.execute(db.select(Sala.id).where(Sala.id == sala.id).with_for_update())


def _gravar(mudanca):
    """Aplica a mudança num savepoint. False se o índice único barrou (mesmo nome
    gravado por outra pessoa no mesmo instante)."""
    try:
        with db.session.begin_nested():
            mudanca()
    except IntegrityError:
        return False
    return True


def _foto(sala):
    return {"nome": sala.nome, "bloco": sala.bloco, "largura_m": f"{sala.largura_m:.2f}",
            "comprimento_m": f"{sala.comprimento_m:.2f}", "observacoes": sala.observacoes}
