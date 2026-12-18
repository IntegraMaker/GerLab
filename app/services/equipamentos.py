"""Equipamentos (SPEC-03 RF-007, RF-012, RNF-007, UC14; Issue #16).

Nenhuma função faz commit: quem chama (a rota) confirma tudo de uma vez,
junto com o registro de auditoria (SPEC-01 RN-001/RF-016).
Quem pode usar (só Administrador) é conferido na rota, pelo @exige.

Regras desta etapa:
- Categoria obrigatória e do tipo EQUIPAMENTO (periférico é outra coisa).
- Nasce VERDE e vai sozinho para a primeira célula livre de uma grade de 0,5 m
  (RF-010; decisão da Issue #16). Mover fica para a Issue #21.
- Uma sala aceita no máximo SALA_MAX_EQUIPAMENTOS (200) equipamentos ativos (RNF-007).
- Foto opcional, conferida por app/services/imagens.py. Se a foto for recusada,
  o erro sobe (ImagemInvalida / ImagemGrandeDemais) e nada é gravado no banco.
- Excluir (Etapa 3) é lógico (RN-002): guarda o status e leva junto os periféricos.
  A foto continua na pasta, para a futura restauração.
"""
from decimal import Decimal

from flask import current_app
from sqlalchemy import func

from app.domain.auditoria import registrar_evento
from app.extensions import db
from app.models import Categoria, Equipamento, Periferico, Sala, StatusEquipamento, TipoCategoria
from app.models.equipamento import DESCRICAO_MAX, LOCALIZACAO_MAX, NOME_MAX
from app.services import imagens

CELULA_M = Decimal("0.5")          # tamanho da célula da grade (PLAN §2, RF-010)
DISTANCIA_MINIMA_M = Decimal("0.5")  # mais perto que isso = sobreposto (RF-009)

MSG_CATEGORIA = "Escolha uma categoria de equipamento."
MSG_SEM_ESPACO = "Não há espaço livre na planta desta sala para mais um equipamento."


def msg_limite():
    return (f"Esta sala já tem {limite_por_sala()} equipamentos ativos, o máximo permitido. "
            "Exclua ou mova algum antes de cadastrar outro.")


def limite_por_sala():
    return current_app.config["SALA_MAX_EQUIPAMENTOS"]


def listar(sala):
    """Equipamentos ativos da sala, por nome."""
    return db.session.execute(
        db.select(Equipamento).where(Equipamento.sala_id == sala.id)
        .order_by(func.lower(Equipamento.nome), Equipamento.id)
    ).scalars().all()


def categorias_de_equipamento():
    """Categorias ativas que um equipamento pode usar (as do tipo EQUIPAMENTO)."""
    return db.session.execute(
        db.select(Categoria).where(Categoria.tipo == TipoCategoria.EQUIPAMENTO)
        .order_by(func.lower(Categoria.nome))
    ).scalars().all()


def criar(autor, sala, nome, categoria_id, descricao="", observacoes="", localizacao="",
          foto=None):
    """Cria o equipamento. Devolve (equipamento, {}) ou (None, {campo: [mensagens]}).

    `foto` é o arquivo enviado (ou None). Pode levantar ImagemInvalida/ImagemGrandeDemais.
    """
    dados, erros = _validar(nome, categoria_id, descricao, observacoes, localizacao)
    if erros:
        return None, erros

    # Trava a linha da sala até o commit: dois cadastros ao mesmo tempo não
    # passam juntos do limite nem caem na mesma célula.
    db.session.execute(db.select(Sala.id).where(Sala.id == sala.id).with_for_update())
    ocupadas = _posicoes_ocupadas(sala)
    if len(ocupadas) >= limite_por_sala():
        return None, {"geral": [msg_limite()]}
    posicao = primeira_celula_livre(sala.largura_m, sala.comprimento_m, ocupadas)
    if posicao is None:
        return None, {"geral": [MSG_SEM_ESPACO]}

    # Só agora a foto: se algo acima recusar, nenhum arquivo fica perdido na pasta.
    nome_foto = imagens.salvar(foto) if _tem_arquivo(foto) else None

    equipamento = Equipamento(sala_id=sala.id, foto=nome_foto, status=StatusEquipamento.VERDE,
                              pos_x=posicao[0], pos_y=posicao[1], **dados)
    db.session.add(equipamento)
    db.session.flush()   # gera o id para o log
    registrar_evento(autor, "Equipamento", equipamento.id, "CRIAR", novo=_foto(equipamento))
    return equipamento, {}


def editar(autor, equipamento, nome, categoria_id, descricao="", observacoes="",
           localizacao="", foto=None, remover_foto=False):
    """Altera os dados (a posição não muda aqui). Devolve (erros, foto_antiga).

    `foto_antiga` é o nome do arquivo que deixou de ser usado (trocado ou removido),
    para a rota apagá-lo DEPOIS do commit; ou None.
    """
    dados, erros = _validar(nome, categoria_id, descricao, observacoes, localizacao)
    if erros:
        return erros, None

    if _tem_arquivo(foto):
        dados["foto"] = imagens.salvar(foto)       # foto nova substitui a antiga
    elif remover_foto:
        dados["foto"] = None

    if all(getattr(equipamento, campo) == valor for campo, valor in dados.items()):
        return {}, None   # nada mudou: nada a registrar

    antes = _foto(equipamento)
    foto_antiga = equipamento.foto if "foto" in dados and dados["foto"] != equipamento.foto else None
    for campo, valor in dados.items():
        setattr(equipamento, campo, valor)
    registrar_evento(autor, "Equipamento", equipamento.id, "EDITAR",
                     anterior=antes, novo=_foto(equipamento))
    return {}, foto_antiga


def excluir(autor, equipamento, exclusao_id=None):
    """Exclusão lógica do equipamento e dos seus periféricos, com o mesmo exclusao_id.

    `exclusao_id` vem da sala quando é ela que está sendo excluída (cascata).
    Devolve o exclusao_id usado.
    """
    # Trava a linha: um periférico cadastrado ao mesmo tempo espera e depois é recusado.
    db.session.execute(db.select(Equipamento.id).where(Equipamento.id == equipamento.id)
                       .with_for_update())
    perifericos = perifericos_de(equipamento)
    equipamento.status_antes_exclusao = equipamento.status
    exclusao_id = equipamento.excluir(autor, exclusao_id)
    registrar_evento(autor, "Equipamento", equipamento.id, "EXCLUIR", anterior=_foto(equipamento),
                     novo={"exclusao_id": str(exclusao_id)})
    for periferico in perifericos:
        periferico.excluir(autor, exclusao_id)
        registrar_evento(autor, "Periferico", periferico.id, "EXCLUIR",
                         anterior={"nome": periferico.nome, "categoria_id": periferico.categoria_id,
                                   "equipamento_id": periferico.equipamento_id},
                         novo={"exclusao_id": str(exclusao_id)})
    return exclusao_id


def perifericos_de(equipamento):
    """Periféricos ativos do equipamento, por nome (para a tela de confirmação)."""
    return db.session.execute(
        db.select(Periferico).where(Periferico.equipamento_id == equipamento.id)
        .order_by(func.lower(Periferico.nome), Periferico.id)
    ).scalars().all()


def fora_da_sala(sala, largura, comprimento):
    """Equipamentos ativos da sala cuja posição passaria das novas medidas (RF-006, ALT-005).

    Fica fora quem tem x maior que a largura ou y maior que o comprimento.
    """
    return db.session.execute(
        db.select(Equipamento).where(Equipamento.sala_id == sala.id)
        .where((Equipamento.pos_x > largura) | (Equipamento.pos_y > comprimento))
        .order_by(func.lower(Equipamento.nome), Equipamento.id)
    ).scalars().all()


def primeira_celula_livre(largura, comprimento, ocupadas):
    """Centro da primeira célula de 0,5 m sem equipamento a menos de 0,5 m.

    Percorre linha por linha (y), da esquerda para a direita (x), a partir do canto.
    Devolve (x, y) em metros ou None se a sala estiver cheia (ou for menor que uma célula).
    """
    meia = CELULA_M / 2
    colunas = int(Decimal(largura) // CELULA_M)
    linhas = int(Decimal(comprimento) // CELULA_M)
    for j in range(linhas):
        y = meia + CELULA_M * j
        for i in range(colunas):
            x = meia + CELULA_M * i
            if all(_longe(x, y, ox, oy) for ox, oy in ocupadas):
                return x, y
    return None


# --- Ajudantes ---------------------------------------------------------------------

def _longe(x, y, ox, oy):
    """Distância entre centros >= 0,5 m (comparando os quadrados, sem raiz)."""
    return (x - ox) ** 2 + (y - oy) ** 2 >= DISTANCIA_MINIMA_M ** 2


def _posicoes_ocupadas(sala):
    return db.session.execute(
        db.select(Equipamento.pos_x, Equipamento.pos_y).where(Equipamento.sala_id == sala.id)
    ).all()


def _tem_arquivo(foto):
    """O navegador manda um campo vazio quando ninguém escolheu arquivo."""
    return foto is not None and bool(getattr(foto, "filename", "x"))


def _validar(nome, categoria_id, descricao, observacoes, localizacao):
    """Confere tudo e devolve (dados limpos, erros)."""
    nome = (nome or "").strip()
    descricao = (descricao or "").strip()
    observacoes = (observacoes or "").strip()
    localizacao = (localizacao or "").strip()
    categoria = _categoria(categoria_id)
    obs_max = current_app.config["OBSERVACAO_MAX_CARACTERES"]

    erros = {}
    if not nome:
        erros["nome"] = ["Informe o nome."]
    elif len(nome) > NOME_MAX:
        erros["nome"] = [f"O nome pode ter no máximo {NOME_MAX} caracteres."]
    if categoria is None:
        erros["categoria"] = [MSG_CATEGORIA]
    _maximo(erros, "descricao", "A descrição", descricao, DESCRICAO_MAX)
    _maximo(erros, "observacoes", "As observações", observacoes, obs_max)
    _maximo(erros, "localizacao", "A localização", localizacao, LOCALIZACAO_MAX)

    dados = {"nome": nome, "categoria_id": categoria.id if categoria else None,
             "descricao": descricao, "observacoes": observacoes, "localizacao": localizacao}
    return dados, erros


def _maximo(erros, campo, rotulo, valor, maximo):
    if len(valor) > maximo:
        erros[campo] = [f"{rotulo} pode ter no máximo {maximo} caracteres."]


def _categoria(categoria_id):
    """Categoria ativa do tipo EQUIPAMENTO, ou None (inexistente, excluída ou de periférico)."""
    categoria = categoria_travada(categoria_id)
    if categoria is None or categoria.tipo != TipoCategoria.EQUIPAMENTO:
        return None
    return categoria


def categoria_travada(categoria_id):
    """Categoria ativa, lida com FOR KEY SHARE (ou None).

    Se alguém estiver excluindo a categoria neste instante (FOR UPDATE em
    services/categorias.excluir), espera o fim; depois ela já vem excluída e é
    recusada. Assim nenhum item nasce com uma categoria que acabou de ser excluída.
    """
    try:
        categoria_id = int(categoria_id)
    except (TypeError, ValueError):
        return None
    return db.session.execute(
        db.select(Categoria).where(Categoria.id == categoria_id)
        .with_for_update(key_share=True).execution_options(populate_existing=True)
    ).scalar_one_or_none()


def _foto(equipamento):
    return {"nome": equipamento.nome, "categoria_id": equipamento.categoria_id,
            "descricao": equipamento.descricao, "observacoes": equipamento.observacoes,
            "localizacao": equipamento.localizacao, "foto": equipamento.foto,
            "sala_id": equipamento.sala_id, "pos_x": f"{equipamento.pos_x:.2f}",
            "pos_y": f"{equipamento.pos_y:.2f}", "status": equipamento.status.name}
