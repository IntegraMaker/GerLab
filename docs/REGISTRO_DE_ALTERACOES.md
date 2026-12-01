# Registro de alterações

## ALT-001 — Nome da instituição: IFSertãoPB
- Data: 2026-11-24
- Solicitante: estudante responsável pelo GERLab
- Aprovador: estudante responsável pelo GERLab
- Status: Implementada

### Solicitação original
"o nome em todo o projeto vai ser IFSertãoPB"

### Justificativa
Alinhar a documentação aprovada ao nome usado no `README.md` do repositório ("IFSertãoPB – Campus Sousa").

### Comportamento anterior
`docs/INTENT.md` (aprovado em 2026-11-24, resposta P1b) identificava a instituição como "IFPB – Campus Sousa".

### Decisão aprovada
Em todo o projeto, a instituição é chamada **IFSertãoPB – Campus Sousa**. Os domínios de e-mail (`@ifpb.edu.br` e `@academico.ifpb.edu.br`, decisão P1c) **não foram alterados** por esta solicitação.

### Impactos
- SPECs: SPEC-02 §1 (texto do objetivo passa a citar os domínios em vez de "do IFPB"); nenhuma regra, campo ou permissão alterados.
- INTENT: cabeçalho e §1.
- Decisões técnicas/stack: nenhum.
- Dados e permissões: nenhum.
- Issues e cards: ainda não criados; usarão o novo nome.
- Testes: nenhum.
- Não alterado: nomes de arquivos das fontes externas (ex.: `Protótipo de telas – LabSpace IFPB.html`), que são referências literais.

### Validação
Busca por "IFPB" nos documentos do projeto: restam apenas os domínios de e-mail e o nome do arquivo de origem do protótipo.

## Ajuste sem alteração de escopo — 2026-11-24
- Pendência da SPEC-03 resolvida pelo estudante: campo "localização/bancada" com no máximo 100 caracteres.

## ALT-002 — Confirmação de conta com botão e senha
- Data: 2026-12-01
- Solicitante: proposta do agente durante a Issue #10
- Aprovador: estudante responsável pelo GERLab
- Status: Implementada

### Solicitação original
Não houve pedido externo. O agente apontou o risco; o estudante escolheu a opção "Botão + senha" e aprovou o campo `criado_em` no Token.

### Justificativa
- Alguém pode cadastrar o e-mail de outra pessoa com uma senha que só o impostor conhece. Como o recadastro não troca a senha (decisão da Issue #9), se a dona do e-mail abrisse o link, a conta ficaria confirmada com a senha do impostor.
- Alguns serviços de e-mail abrem links sozinhos e confirmariam a conta sem a pessoa.
- A regra de 1 reenvio por minuto precisa da hora em que o último link foi criado.

### Comportamento anterior
UC02 (fonte): abrir o link confirmava a conta. SPEC-02 §5: Token sem `criado_em`.

### Decisão aprovada
- Abrir o link só mostra uma página; a conta é confirmada ao enviar a senha do cadastro com um botão.
- Senha errada não confirma nem gasta o link, e conta no bloqueio do login (5 erros em 15 minutos).
- Token ganha o campo `criado_em`.

### Impactos
- SPECs: SPEC-02 RF-004, §5, §6, §7 e §9. INTENT: nenhum.
- Decisões técnicas/stack: sem mudança de stack.
- Dados e permissões: tabela nova `token` com `criado_em`; permissões sem mudança.
- Issues e cards: #10 (P-010). A #11 (P-011) recebe a pendência abaixo.
- Testes: o teste 1 da #10 passa a incluir a senha; teste novo para senha errada.
- Pendência: se um impostor cadastrar primeiro, a dona do e-mail não sabe a senha e não consegue confirmar. Como a recuperação de senha trata conta não confirmada será decidido na #11.

### Validação
Testes automatizados da Issue #10 (suíte com 263 testes aprovados em 2026-12-01). Teste manual da confirmação no navegador: não realizado (opção do estudante).
