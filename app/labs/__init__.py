"""Blueprint labs: planta da sala (SPEC-04 RF-023; Issue #18)."""
from flask import Blueprint

bp = Blueprint("labs", __name__)

from app.labs import ocorrencias, routes  # noqa: E402,F401
