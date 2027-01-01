# GerLab
Projeto de pesquisa e inovação tecnológica do IFSertãoPB – Campus Sousa, voltado ao desenvolvimento de um sistema web para gestão e visualização espacial dos laboratórios de informática, facilitando o gerenciamento de ambientes, equipamentos, recursos e infraestrutura, além de apoiar a organização e o planejamento das atividades institucionais.

## GERLab — pacote de orientação

Inclui `AGENTS.md`, duas skills e `PROMPT_INICIAL.md`. Coloque os arquivos no repositório preservando os caminhos. A stack está fixada no AGENTS; não há `ARQUITETURA.md`. O estudante deve fornecer protótipo e telas ao iniciar a entrevista.

## Como executar (desenvolvimento)

Pré-requisitos: Docker Desktop (com WSL 2 no Windows) e Git.

1. Crie o arquivo de ambiente a partir do modelo e troque `SECRET_KEY` e `POSTGRES_PASSWORD`:
   ```bash
   cp .env.example .env
   ```
   O `.env` é ignorado pelo Git — nunca o versione.
2. Suba a aplicação e o banco:
   ```bash
   docker compose up -d --build
   ```
3. Acesse <http://localhost:5000>. A verificação de saúde fica em <http://localhost:5000/saude>
   (`{"status": "ok", "banco": "ok"}` quando o PostgreSQL está acessível; 503 caso contrário).
4. Para parar: `docker compose down` (os dados do banco ficam no volume `dados_db`).

### Testes

Os testes rodam **dentro do contêiner** `app`, contra o banco separado `gerlab_test`
(criado automaticamente por `docker/criar-banco-teste.sh` na primeira inicialização do volume):

```bash
docker compose exec app pytest
```

Se o volume do banco foi criado antes desse script existir, recrie-o (apaga os dados locais):
`docker compose down -v && docker compose up -d --build`.

### Migrações (Flask-Migrate/Alembic)

```bash
docker compose exec app flask --app wsgi db migrate -m "descrição"
docker compose exec app flask --app wsgi db upgrade
```

### Primeiro Administrador

Depois de aplicar as migrações (`flask --app wsgi db upgrade`), crie o primeiro Administrador.
O e-mail deve ser de Servidor (`@ifpb.edu.br`) e a senha segue a política (mínimo de 8 caracteres,
com letra e número, diferente da parte antes do @). A senha é pedida duas vezes, sem aparecer na tela:

```bash
docker compose exec app flask --app wsgi criar-admin
```

### Entrar e sair

Com a aplicação rodando, abra <http://localhost:5000/entrar> e entre com uma conta
confirmada e ativa (por exemplo, o Administrador criado acima). A página inicial `/`
exige login. A sessão expira após 2 horas sem atividade (`SESSAO_EXPIRA_HORAS`).
O botão **Sair** encerra a sessão em todos os aparelhos da pessoa.

Depois de 5 logins errados em 15 minutos, para o mesmo e-mail ou o mesmo IP, novas
tentativas ficam bloqueadas por 15 minutos, mesmo com a senha certa
(`LOGIN_MAX_FALHAS`, `LOGIN_JANELA_MINUTOS`, `LOGIN_BLOQUEIO_MINUTOS`). As tentativas ficam
anotadas na tabela `tentativa_login`.

> Depois de alterar templates, reinicie a aplicação: `docker compose restart app`.

### Criar conta

Em <http://localhost:5000/cadastro> a pessoa escolhe o domínio e digita só a parte do e-mail
antes do `@`. O domínio define o perfil: `@academico.ifpb.edu.br` → Estudante e
`@ifpb.edu.br` → Servidor. A conta nasce **não confirmada** e um e-mail com o link de confirmação entra na fila. A resposta é
a mesma para e-mail novo e já cadastrado. O Servidor pode pedir o perfil de Administrador:
o pedido fica em espera (`AGUARDANDO_CONFIRMACAO`) na tabela `solicitacao_admin`.

### Confirmar a conta

O e-mail traz um link `/confirmar/<código>`, que vale 24 horas (`TOKEN_CONFIRMACAO_HORAS`) e uma
única vez. A página pede a senha do cadastro; só abrir o link não confirma (ALT-002). Senha errada
conta no bloqueio do login. Link vencido oferece reenvio, e o login de conta não confirmada (com a
senha certa) também; no máximo um envio por minuto (`REENVIO_LINK_SEGUNDOS`). O banco guarda só o
hash do código. O endereço do link vem de `APP_URL`, que em produção deve ser o endereço real.
Em desenvolvimento, o link aparece em `docker compose logs mailer`.

Ao confirmar, o pedido de Administrador feito no cadastro vira `PENDENTE` e os Administradores
ativos são avisados.

### Recuperar a senha

Em "Esqueci minha senha" (no login, ou <http://localhost:5000/esqueci-senha>) a pessoa digita o
e-mail institucional. A resposta é sempre a mesma, exista ou não a conta. O e-mail traz um link
`/recuperar/<código>`, que vale 1 hora (`TOKEN_RECUPERACAO_HORAS`) e uma única vez; pedir de novo
em menos de 1 minuto não envia outro. A senha nova segue a política e é digitada duas vezes.
Ao salvar, **todas as sessões abertas caem** e a pessoa entra de novo pelo login. Link vencido
oferece o botão "Enviar outro". Conta desativada não recebe link. Conta ainda não confirmada
fica confirmada ao redefinir, e um pedido de Administrador feito no cadastro é apagado (ALT-003).
O aviso de "tentativa de cadastro com seu e-mail" também traz o link de recuperação.
Em desenvolvimento, o link aparece em `docker compose logs mailer`.

### Minha conta

Clique no seu nome, no cabeçalho, ou abra <http://localhost:5000/minha-conta>. A página mostra
nome, e-mail e perfil (só para leitura). **Alterar senha** pede a senha atual e a nova duas vezes
(mesma política do cadastro). Ao salvar, você continua logado neste aparelho e **sai nos outros**.
Só o **Servidor** vê "Solicitar perfil de Administrador": o pedido fica PENDENTE e os
Administradores ativos recebem um aviso. Com um pedido em aberto, outro pedido dá 409; depois de
uma recusa, dá para pedir de novo. Estudante ou Administrador que tentar pedir recebe 403.

### Categorias (Administrador)

O Administrador vê "Categorias" no cabeçalho (ou abre <http://localhost:5000/admin/categorias>).
A migração já cria as 8 iniciais: Computador, Notebook, Projetor, Impressora e Roteador
(equipamento); Monitor, Teclado e Mouse (periférico). Cada categoria tem nome, tipo e um ícone
escolhido numa lista de 20 Bootstrap Icons (`app/domain/icones.py`). O nome é único entre as
ativas, sem diferenciar maiúsculas. Na edição, só nome e ícone mudam (o tipo é fixo). Excluir pede
confirmação, é exclusão lógica (fica no histórico) e libera o nome. Criar, editar e excluir ficam
no log de auditoria. A checagem "categoria em uso não é excluída" chega com os equipamentos (#16).

### Salas (Administrador)

O Administrador vê "Salas" no cabeçalho (ou abre <http://localhost:5000/admin/salas>). Cada sala tem
nome, bloco (texto livre, até 30 caracteres), largura e comprimento em metros e observações
(opcional). As medidas aceitam vírgula ou ponto ("12,5" ou "12.5"): precisam ser maiores que 0,
no máximo 100 m e com até duas casas decimais. O nome é único dentro do bloco entre as salas ativas,
sem diferenciar maiúsculas; em outro bloco pode repetir. Excluir pede confirmação, é exclusão
lógica (fica no histórico) e libera o nome no bloco. Criar, editar e excluir ficam no log de
auditoria. Equipamentos dentro da sala (e a recusa de diminuir a sala deixando algum de fora)
chegam na #16.

### Ocorrências

Na planta, escolha um equipamento e use **Registrar ocorrência**: texto obrigatório (até 2.000
caracteres, `OCORRENCIA_MAX_CARACTERES`), periférico afetado e foto opcionais. Todos os perfis podem
registrar, e o status do equipamento não muda. O Administrador pode **ocultar** uma ocorrência, com
justificativa: ela some para os outros perfis e continua, para ele, no histórico do equipamento.

### Imagens enviadas (fotos)

O serviço `app/services/imagens.py` é usado por todas as telas com foto (a primeira chega na #16).
Ele aceita só **JPG ou PNG de verdade**: confere o conteúdo, não o nome do arquivo. Um texto
renomeado para `.png` recebe **400**, e um envio acima de **5 MB** recebe **413**. As duas páginas
de erro informam o limite e os formatos. A foto é regravada sem EXIF (GPS, modelo do celular...),
já girada conforme a orientação, e recebe um nome aleatório. Ela fica no volume Docker `imagens`
(`/srv/gerlab/imagens`, fora de `app/static`) e só aparece pela rota `/imagens/<nome>`, que exige
login. Para apagar todas as fotos de desenvolvimento: `docker compose down` e
`docker volume rm gerlab_imagens`.

### Notificações (avisos dentro do sistema)

Os avisos ficam na tabela `notificacao` e são criados por `notificar(...)`
(`app/services/notificacoes.py`), que nunca avisa o autor da ação. O sino no cabeçalho mostra
as não lidas e se atualiza sozinho a cada 60 segundos (HTMX). Em <http://localhost:5000/avisos>
cada pessoa vê só os próprios avisos, abre um (marca como lido e leva ao item; se o item foi
excluído, mostra "item excluído") ou marca todos como lidos.

### E-mails (fila e carteiro)

O sistema nunca espera um e-mail sair: ele grava a mensagem na tabela `email_pendente`
e o serviço `mailer` (`flask enviar-emails`) entrega a cada 10 segundos
(`EMAIL_INTERVALO_SEGUNDOS`), com até 3 tentativas (`EMAIL_MAX_TENTATIVAS`); depois disso
o e-mail fica como `FALHA`. Em desenvolvimento (`EMAIL_TRANSPORTE=log`) o e-mail só aparece no log:

```bash
docker compose logs -f mailer
```

Para uma única volta manual: `docker compose exec app flask --app wsgi enviar-emails --uma-vez`.
Em produção, use `EMAIL_TRANSPORTE=smtp` e preencha `SMTP_USUARIO`, `SMTP_SENHA` (senha de app
do Gmail) e `EMAIL_REMETENTE` apenas no `.env`.

### Permissões (403 e 409)

As permissões seguem a matriz da SPEC-01 §3, escrita em `app/domain/permissoes.py`.
Para proteger uma rota, use o decorador `@exige(Acao.X)` (`app/auth/decoradores.py`):
quem não entrou vai para o login; quem não tem permissão recebe **403** e nada é alterado.
Uma regra que descobre que o estado já mudou levanta `ConflitoDeEstado`
(`app/domain/erros.py`), que vira **409**. Em pedidos HTMX, os avisos de 403 e 409
aparecem na área `#avisos` do layout; o aviso de 409 tem o botão **Recarregar**.

### Estrutura

- `app/` — aplicação Flask (`create_app` em `app/__init__.py`), com blueprints por área
  (`main`, `auth`, `labs`, `tickets`, `admin`, `notifications`), `models/`, `services/`, `domain/`,
  `templates/` e `static/` (Bootstrap 5, Bootstrap Icons e HTMX servidos localmente em `static/vendor/`).
- `config.py` — configurações lidas de variáveis de ambiente (SPEC-01 §7).
- `migrations/` — migrações do banco.
- `tests/` — testes pytest.
- `docs/` — INTENT, SPECs, PLAN e registro de alterações.
- `desafios/` — microdesafios de aprendizagem, um diretório por Issue.
