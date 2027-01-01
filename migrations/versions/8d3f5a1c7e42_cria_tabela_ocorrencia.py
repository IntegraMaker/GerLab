"""cria tabela ocorrencia

Revision ID: 8d3f5a1c7e42
Revises: 4b7c2e9a6d10
Create Date: 2027-01-01 21:00:00

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '8d3f5a1c7e42'
down_revision = '4b7c2e9a6d10'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'ocorrencia',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('equipamento_id', sa.Integer(), nullable=False),
        sa.Column('periferico_id', sa.Integer(), nullable=True),
        sa.Column('autor_id', sa.Integer(), nullable=False),
        sa.Column('criada_em', sa.DateTime(timezone=True), nullable=False),
        sa.Column('texto', sa.Text(), nullable=False),
        sa.Column('foto', sa.String(length=40), nullable=True),
        sa.Column('justificativa_ocultacao', sa.Text(), nullable=True),
        sa.Column('deleted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('deleted_by', sa.Integer(), nullable=True),
        sa.Column('exclusao_id', sa.UUID(), nullable=True),
        sa.ForeignKeyConstraint(['autor_id'], ['usuario.id']),
        sa.ForeignKeyConstraint(['deleted_by'], ['usuario.id']),
        sa.ForeignKeyConstraint(['equipamento_id'], ['equipamento.id']),
        sa.ForeignKeyConstraint(['periferico_id'], ['periferico.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    for coluna in ('equipamento_id', 'exclusao_id', 'foto'):
        op.create_index(op.f(f'ix_ocorrencia_{coluna}'), 'ocorrencia', [coluna])


def downgrade():
    op.drop_table('ocorrencia')
