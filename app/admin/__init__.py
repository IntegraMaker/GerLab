"""Blueprint admin: cadastros do Administrador (categorias, Issue #13; salas, Issue #14)."""
from flask import Blueprint

bp = Blueprint("admin", __name__, url_prefix="/admin")

from app.admin import routes  # noqa: E402,F401
