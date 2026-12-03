"""Blueprint admin: cadastros do Administrador (começa com as categorias, Issue #13)."""
from flask import Blueprint

bp = Blueprint("admin", __name__, url_prefix="/admin")

from app.admin import routes  # noqa: E402,F401
