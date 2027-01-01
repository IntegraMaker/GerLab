"""Entidades SQLAlchemy do GERLab.

Importar os modelos aqui garante que o Flask-Migrate os enxergue.
"""
from app.domain.exclusao import ExclusaoLogicaMixin  # noqa: F401  (ativa o filtro padrão)
from app.models.usuario import Perfil, Usuario  # noqa: F401
from app.models.log_evento import LogEvento, RegistroImutavelError  # noqa: F401
from app.models.tentativa_login import TentativaLogin  # noqa: F401
from app.models.email_pendente import EmailPendente, EstadoEmail  # noqa: F401
from app.models.notificacao import Notificacao  # noqa: F401
from app.models.solicitacao_admin import EstadoSolicitacaoAdmin, SolicitacaoAdmin  # noqa: F401
from app.models.token import TipoToken, Token  # noqa: F401
from app.models.categoria import Categoria, TipoCategoria  # noqa: F401
from app.models.sala import Sala  # noqa: F401
from app.models.equipamento import Equipamento, StatusEquipamento, TamanhoIcone  # noqa: F401
from app.models.periferico import Periferico  # noqa: F401
from app.models.ocorrencia import Ocorrencia  # noqa: F401
