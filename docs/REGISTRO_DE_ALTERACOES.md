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

## ALT-003 — Recuperação de senha confirma conta ainda não confirmada
- Data: 2026-12-02
- Solicitante: proposta do agente durante a Issue #11 (pendência aberta pela ALT-002)
- Aprovador: estudante responsável pelo GERLab
- Status: Implementada

### Solicitação original
Não houve pedido externo. A ALT-002 deixou para a #11 decidir como a recuperação trata conta não confirmada. O estudante escolheu a opção "Troca e confirma".

### Justificativa
- Se um impostor cadastra o e-mail de outra pessoa com uma senha que só ele conhece, a dona do e-mail não consegue confirmar a conta (ALT-002) nem cadastrar de novo (o recadastro não troca a senha, decisão da Issue #9).
- O link de recuperação chega só na caixa de entrada da dona do e-mail. Quem consegue usá-lo prova que é a dona, como no link de confirmação.

### Comportamento anterior
SPEC-02 RF-004 não dizia o que acontece ao pedir recuperação de conta não confirmada (pendência na §9).

### Decisão aprovada
- Conta não confirmada também recebe o link de recuperação. Ao criar a senha nova, a conta fica confirmada.
- Nesse caso, um pedido de perfil Administrador feito no cadastro (ainda `AGUARDANDO_CONFIRMACAO`, talvez feito pelo impostor) é apagado e não entra na fila. A dona da conta pode pedir depois em "Minha conta" (P-012).
- Conta desativada não recebe o link.

### Impactos
- SPECs: SPEC-02 RF-004 e §9. INTENT: nenhum.
- Decisões técnicas/stack: sem mudança de stack.
- Dados e permissões: sem campo novo; permissões sem mudança.
- Issues e cards: #11 (P-011).
- Testes: teste novo na #11 (conta não confirmada: redefinir confirma e apaga o pedido de Administrador em espera).

### Validação
Testes automatizados da Issue #11 (suíte com 299 testes aprovados em 2026-12-02). Fluxo completo conferido pelo agente no servidor de desenvolvimento, simulando o navegador com `curl` e uma conta descartável (apagada depois). O estudante testou no navegador só o aviso de tentativa de cadastro.

## ALT-004 — Regra "categoria em uso não é excluída" passa da #13 para a #16
- Data: 2026-12-03
- Solicitante: proposta do agente ao iniciar a Issue #13 (dependência entre Issues)
- Aprovador: estudante responsável pelo GERLab
- Status: Implementada

### Solicitação original
Não houve pedido externo. Ao ler a #13, o agente notou que o teste 2 da P-013 ("categoria em uso não é excluída e lista os itens") precisa de equipamentos e periféricos, que só existem na P-016 (que depende das salas da P-014). O estudante escolheu a opção "Mover para a #16".

### Justificativa
- Na #13 não há nenhum item que possa usar uma categoria: o teste não teria o que verificar.
- Criar tabelas de sala, equipamento e periférico só para o teste puxaria trabalho da #14 e da #16 para a #13.

### Comportamento anterior
PLAN §5, P-013, teste 2: "categoria em uso não é excluída e lista os itens".

### Decisão aprovada
- A #13 entrega a exclusão lógica de categoria com tela de confirmação (RF-011), sem a checagem de uso (ainda não há itens).
- A checagem "categoria em uso por equipamento ou periférico ativo não é excluída; o sistema lista os itens" (RF-028) é implementada e testada na #16.
- Novo teste 2 da P-013: excluir categoria sem uso, após confirmação → some da lista (exclusão lógica) e o nome fica livre para uma nova categoria.
- A regra de RF-028 não muda; muda só em que Issue ela é entregue.

### Impactos
- SPECs: SPEC-03 §9 (nota). RF-028 sem mudança. INTENT: nenhum.
- Decisões técnicas/stack: sem mudança de stack.
- Dados e permissões: sem mudança.
- Issues e cards: #13 (P-013) teste 2 trocado; #16 (P-016) ganha o teste 4.
- Testes: P-013 teste 2 novo; P-016 teste 4 = "excluir categoria usada por equipamento ou periférico ativo → recusado com a lista".

### Validação
Teste 2 da #13: suíte com 348 testes aprovados (commit 4031da8). Teste 4 da #16: `tests/test_exclusoes_servico.py` e `tests/test_exclusoes_tela.py` (categoria de equipamento e de periférico em uso → recusada com a lista; envio direto → 409 sem alteração); suíte com 480 testes aprovados em 2026-12-18. Testado pelo estudante no navegador.

## ALT-005 — Regra "reduzir sala deixando equipamento fora" passa a ser entregue na #16
- Data: 2026-12-16
- Solicitante: proposta do agente ao iniciar a Issue #14 (dependência entre Issues)
- Aprovador: estudante responsável pelo GERLab
- Status: Implementada

### Solicitação original
Não houve pedido externo. Ao ler a #14, o agente notou que a regra de RF-006 "reduzir dimensões deixando equipamento fora → recusado, listando os itens a reposicionar" (UC13 FE2; cenário 1 da SPEC-03 §8) não estava em nenhum item do PLAN e precisa de equipamentos posicionados, que só existem na P-016. O estudante escolheu a opção "Passar para a #16".

### Justificativa
- Na #14 não há equipamentos: o teste não teria o que verificar.
- Criar um modelo mínimo de equipamento só para o teste puxaria trabalho da #16 para a #14.

### Comportamento anterior
A regra constava apenas na SPEC-03 (RF-006, UC13 FE2, §8 cenário 1), sem Issue responsável.

### Decisão aprovada
- A #14 entrega criar, editar e excluir sala (com confirmação e log), sem a checagem de redução (ainda não há itens a ficar fora).
- A checagem "reduzir dimensões deixando equipamento ativo fora da sala → recusado, listando os itens a reposicionar" é implementada e testada na #16.
- A regra de RF-006 não muda; muda só em que Issue ela é entregue.

### Impactos
- SPECs: SPEC-03 §9 (nota). RF-006 sem mudança. INTENT: nenhum.
- Decisões técnicas/stack: sem mudança de stack.
- Dados e permissões: sem mudança.
- Issues e cards: #16 (P-016) ganha o teste 5.
- Testes: P-016 teste 5 = "editar sala 12 × 8 para 5 × 5 com equipamento em (10, 6) → recusado listando o equipamento".

### Validação
Teste 5 da #16: `tests/test_exclusoes_servico.py` (sala 12 × 8 com equipamento em (10; 6) reduzida para 5 × 5 → recusada listando o equipamento; redução sem deixar ninguém fora → aceita) e `tests/test_exclusoes_tela.py`; suíte com 480 testes aprovados em 2026-12-18. Testado pelo estudante no navegador.

## ALT-006 — Tamanho do ícone do equipamento na planta
- Data: 2026-12-19
- Solicitante: estudante responsável pelo GERLab
- Aprovador: estudante responsável pelo GERLab
- Status: Aprovada

### Solicitação original
"mesmo assim o icone continua muito pequeno quando formos fazer a issue de clicar e arrastar tambem vou querer que deixe mudar o tamanho do icone"

### Justificativa
Na planta em escala da Issue #18, cada ícone representa 0,45 m e fica pequeno, principalmente em salas grandes e no celular. O zoom da P-019 amplia tudo por igual, mas não destaca um equipamento.

### Comportamento anterior
Todos os ícones têm o mesmo tamanho (0,45 m). A SPEC-05 não previa mudar o tamanho.

### Decisão aprovada
- Cada equipamento tem o seu tamanho na planta: Pequeno (0,45 m, padrão), Médio (0,90 m) ou Grande (1,35 m).
- Podem mudar: Servidor e Administrador, os mesmos que movem equipamentos. Estudante → 403.
- Se o ícone maior cobrir um vizinho ou sair da sala, a mudança é recusada com aviso e o tamanho anterior é mantido.
- Cada mudança gera log com os valores anterior e novo.
- Entregue na P-021 (Issue #21), junto com o arrastar. Alternativa não escolhida: um tamanho único por sala.

### Impactos
- SPECs: SPEC-05 RF-009, §5, §6 e §7; SPEC-03 §9 (nota: posição automática considera os tamanhos). INTENT: nenhum.
- Decisões técnicas/stack: sem mudança de stack.
- Dados e permissões: campo novo de tamanho em Equipamento, com migração (equipamentos existentes ficam Pequeno); usa a permissão de mover equipamentos, sem mudança na matriz.
- Issues e cards: #21 (P-021) ganha atividade e os testes 5 e 6. A #22 (P-022) considera o tamanho ao propor a posição na sala de destino.
- Testes: P-021 testes 5 e 6.
- Pendência: o cálculo exato de sobreposição e de borda com tamanhos diferentes é definido com o estudante no início da #21.

### Validação
Testes 5 e 6 da #21: `tests/test_layout.py` (Pequeno → Grande com espaço → gravado com log; cobrindo vizinho ou saindo da sala → recusado; Estudante → 403); suíte com 560 testes aprovados em 2026-12-27. Cálculo de borda e sobreposição definido com o estudante (SPEC-05 §7). Mudança de tamanho e arrastar testados pelo estudante no navegador.

## ALT-007 — Barra para escolher a quantidade de zoom da planta
- Data: 2026-12-19
- Solicitante: estudante responsável pelo GERLab
- Aprovador: estudante responsável pelo GERLab
- Status: Implementada

### Solicitação original
"testei tudo e deu ok, os botões podem ficar embaixo so que eu acho que nos deverimos poder escolher a quantidade de zoom"

### Justificativa
Os botões + e − mudam o zoom em passos fixos e não mostram em quanto ele está.

### Comportamento anterior
SPEC-04 RF-023: zoom por botões, roda, pinça e teclas, sem escolher um valor nem mostrá-lo.

### Decisão aprovada
- Barra deslizante de 1× (sala inteira) a 8×, em passos de 0,1, com o valor escrito ao lado. Ela acompanha o zoom feito pelos botões, pela roda, pelas teclas e pelos dedos.
- Os controles ficam logo abaixo da planta, e não sobre ela como no protótipo, para não cobrir equipamentos.
- Alternativa não escolhida: botões com valores prontos (1×, 2×, 4×, 8×).

### Impactos
- SPECs: SPEC-04 RF-023 e §8. INTENT: nenhum.
- Decisões técnicas/stack: sem mudança (controle nativo do HTML e JavaScript próprio).
- Dados e permissões: nenhum.
- Issues e cards: #19 (P-019).
- Testes: P-019 teste 1 inclui a barra.

### Validação
`tests/test_planta.py` e verificação automatizada no navegador Edge, em computador e em 360 px (Issue #19).

## ALT-008 — Reduzir a sala considera o ícone inteiro
- Data: 2026-12-27
- Solicitante: estudante responsável pelo GERLab (a partir de observação do agente na Issue #21)
- Aprovador: estudante responsável pelo GERLab
- Status: Implementada

### Solicitação original
"pode fechar a 21 e quero o ajuste da sala"

### Justificativa
Desde a Issue #21, mover ou aumentar um ícone exige que ele caiba inteiro na sala. Ao reduzir a sala, porém, só o centro era conferido, e um equipamento perto da parede podia ficar com metade para fora.

### Comportamento anterior
A redução era recusada apenas quando o centro ficava fora (x > largura ou y > comprimento). A conferência rodava em qualquer edição da sala.

### Decisão aprovada
- A redução é recusada se o ícone de algum equipamento ativo não couber inteiro nas novas medidas, considerando o tamanho dele (Pequeno, Médio ou Grande). Encostar na parede pode, como na SPEC-05 §7.
- A tela continua listando os equipamentos a reposicionar.
- A conferência roda só quando a largura ou o comprimento diminui; mudar nome, bloco ou observações, ou aumentar a sala, nunca é impedido por ela.

### Impactos
- SPECs: SPEC-03 §9 (nota sobre RF-006). INTENT: nenhum.
- Decisões técnicas/stack: sem mudança de stack; reaproveita a regra de `app/domain/layout.py`.
- Dados e permissões: sem mudança e sem migração.
- Issues e cards: ajuste ligado à #21 (já concluída), registrado nela por comentário; sem Issue nova.
- Testes: `tests/test_exclusoes_servico.py`.

### Validação
`tests/test_exclusoes_servico.py` (ícone cortado → recusado, com tamanhos Pequeno e Grande; encostado na parede → aceito; renomear ou aumentar a sala com ícone já cortado → aceito); suíte com 565 testes aprovados em 2026-12-27. Entrega autorizada pelo estudante; sem teste manual registrado.

## ALT-009 — Nome de equipamento único dentro da sala
- Data: 2026-12-27
- Solicitante: estudante responsável pelo GERLab
- Aprovador: estudante responsável pelo GERLab
- Status: Implementada

### Solicitação original
"tsmbem pode ocorrer um erro de ter duas maquinas com o mesmo nome caso eu mude de sala"; entre as opções apresentadas, escolheu "nome único dentro de cada sala".

### Justificativa
Dois equipamentos com o mesmo nome na mesma sala não se distinguem na planta, nas listas nem no histórico.

### Comportamento anterior
Nenhuma regra impedia nomes repetidos, nem no cadastro nem na mudança de sala.

### Decisão aprovada
- O nome é único entre os equipamentos ativos da mesma sala, sem diferenciar maiúsculas e sem espaços nas pontas (como o nome da sala no bloco). Em salas diferentes pode repetir. O nome de um equipamento excluído fica livre.
- Vale ao cadastrar, ao trocar o nome e ao mover para outra sala. Repetido → recusado com aviso, nada muda.
- Na mudança de sala, o aviso explica que um Administrador precisa trocar um dos nomes (só ele edita equipamentos).
- Alternativas não escolhidas: nome único no sistema todo; continuar permitindo repetição.

### Impactos
- SPECs: SPEC-03 RF-007 (nota no §9); SPEC-05 RF-010 (nota no §7). INTENT: nenhum.
- Decisões técnicas/stack: sem mudança. A conferência é feita com a sala travada, então dois pedidos ao mesmo tempo não passam juntos.
- Dados e permissões: sem migração e sem mudança na matriz. Repetidos que já existam continuam, e só o nome novo é conferido na edição.
- Issues e cards: #22 (P-022) ganha o teste 5.
- Testes: P-022 teste 5 = "nome repetido na sala → recusado ao cadastrar, editar e mover".
- Pendência: a futura restauração de excluídos precisa considerar esta regra.

### Validação
Teste 5 da #22: `tests/test_mudar_sala.py` (repetido → recusado ao cadastrar, editar e mover; em outra sala ou com o outro excluído → aceito); suíte com 585 testes aprovados em 2026-12-27. O estudante testou no navegador a recusa ao mover para sala com o mesmo nome.
