"""adiciona tamanho em equipamento

Revision ID: 1e859dc55f88
Revises: 93926fd6eb18
Create Date: 2026-12-27 20:06:20.321437

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '1e859dc55f88'
down_revision = '93926fd6eb18'
branch_labels = None
depends_on = None


TAMANHO = sa.Enum('PEQUENO', 'MEDIO', 'GRANDE', name='tamanho_icone')


def upgrade():
    # Numa coluna nova o PostgreSQL não cria o tipo enum sozinho.
    TAMANHO.create(op.get_bind(), checkfirst=True)
    # Os equipamentos que já existem ficam Pequeno (ALT-006); depois o padrão fica só no modelo.
    op.add_column('equipamento', sa.Column('tamanho', TAMANHO, nullable=False,
                                           server_default='PEQUENO'))
    op.alter_column('equipamento', 'tamanho', server_default=None)


def downgrade():
    op.drop_column('equipamento', 'tamanho')
    TAMANHO.drop(op.get_bind(), checkfirst=True)
