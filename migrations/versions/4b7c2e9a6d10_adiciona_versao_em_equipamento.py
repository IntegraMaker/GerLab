"""adiciona versao em equipamento

Revision ID: 4b7c2e9a6d10
Revises: 1e859dc55f88
Create Date: 2027-01-01 12:00:00

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '4b7c2e9a6d10'
down_revision = '1e859dc55f88'
branch_labels = None
depends_on = None


def upgrade():
    # Os equipamentos que já existem começam na versão 1; depois o padrão fica só no modelo.
    op.add_column('equipamento', sa.Column('versao', sa.Integer(), nullable=False,
                                           server_default='1'))
    op.alter_column('equipamento', 'versao', server_default=None)


def downgrade():
    op.drop_column('equipamento', 'versao')
