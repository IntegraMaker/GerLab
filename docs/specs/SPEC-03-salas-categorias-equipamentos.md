# SPEC-03 — Salas, categorias e equipamentos

- **Status:** Aprovada pelo estudante em 2026-11-24
- **Issues:** [#13](https://github.com/IntegraMaker/GerLab/issues/13) P-013, [#14](https://github.com/IntegraMaker/GerLab/issues/14) P-014, [#15](https://github.com/IntegraMaker/GerLab/issues/15) P-015, [#16](https://github.com/IntegraMaker/GerLab/issues/16) P-016, [#37](https://github.com/IntegraMaker/GerLab/issues/37) P-037 — card no Project [GerLab](https://github.com/users/IntegraMaker/projects/9)
- **Fontes:** `spec.md` RF06, RF07, RF08, RF11, RF12, RF28, RN02, RN05, RNF07; `casos-de-uso.md` UC13, UC14, UC23; `plan.md` (categorias iniciais, ícones); protótipo telas "Dashboard" e "Planta"; entrevista P7, P8
- **Casos de uso:** UC13, UC14, UC23

## 1. Objetivo

Permitir ao Administrador manter o cadastro de categorias, salas, equipamentos e periféricos, com exclusão lógica confirmada e upload de imagem seguro.

## 2. Atores

Administrador.

## 3. Requisitos funcionais

- **RF-028 — Manter categorias:** nome, tipo (EQUIPAMENTO ou PERIFERICO) e ícone escolhido numa biblioteca do sistema (Bootstrap Icons). Nome único entre categorias ativas. Categoria em uso por item ativo não é excluída; o sistema lista os itens. Conjunto inicial carregado na implantação: Computador, Notebook, Projetor, Impressora, Roteador (equipamento); Monitor, Teclado, Mouse (periférico) [Fonte: plan.md].
- **RF-006 — Cadastro de salas:** nome, bloco, largura e comprimento em metros, observações.
  - Dimensões numéricas, > 0 e ≤ 100 m, até duas casas decimais.
  - Nome único dentro do bloco entre salas ativas.
  - Reduzir dimensões deixando equipamento fora → recusado, listando os itens a reposicionar.
  - Sala nova gera planta vazia na proporção informada.
  - [Decisão P7] **Não há campo "código da sala"**; o texto "Sala C-104" do protótipo foi apenas demonstração.
- **RF-007 — Equipamentos e periféricos:** equipamento tem nome, categoria (tipo equipamento), descrição, observações, **localização/bancada** (texto opcional, até 100 caracteres, apenas informativo — [Decisão P8]), foto opcional e posição na planta. Periférico tem nome e categoria (tipo periférico) e está vinculado a exatamente um equipamento, na mesma sala dele, sem status próprio. Equipamento nasce Verde. Nome e categoria obrigatórios.
- **RF-008 — Ícones:** cada item é exibido com o ícone da sua categoria, sempre com o indicador de status; trocar a categoria troca o ícone; trocar o ícone da categoria atualiza todos os itens.
- **RF-011 — Exclusão com confirmação:** nenhum item é excluído sem confirmação; a confirmação lista o que será afetado (equipamentos e periféricos da sala, periféricos do equipamento, solicitações a descartar, chamados a cancelar). Desistir não altera nada. Exclusão lógica (RN-002).
- **RF-012 — Upload de imagens (RN-005):** apenas JPG ou PNG verificados pelo conteúdo; até 5 MB; uma foto por equipamento, ocorrência e solicitação; EXIF removido. > 5 MB → 413; outro formato → 400; mensagem informa limite e formatos; texto já digitado é mantido; o formulário avisa para não fotografar pessoas.

## 4. Regras e RNF

- RN-002 (exclusão lógica em cascata) — SPEC-01.
- RNF-007 — sala com 200 equipamentos ativos não aceita novo cadastro.
- As imagens ficam fora da pasta pública e são servidas por rota que exige autenticação [Fonte: plan.md].

## 5. Campos confirmados

| Entidade | Campos |
| :--- | :--- |
| Categoria | nome, tipo, ícone |
| Sala | nome, bloco, largura_m, comprimento_m, observações |
| Equipamento | sala, categoria, nome, descrição, observações, localização (opcional), foto, pos_x, pos_y (metros), status, status antes da exclusão |
| Periférico | equipamento, categoria, nome |

Todas as entidades acima têm marcação de exclusão lógica (quem excluiu, quando e identificador da exclusão em cascata).

## 6. Fluxos

- UC23: nova categoria; FA1 editar (troca de ícone propaga); FA2 excluir; FE1 nome repetido; FE2 em uso.
- UC13: nova sala; FA1 editar (posições em metros preservadas); FA2 excluir com confirmação e cascata; FE1 dimensões inválidas; FE2 redução que deixa itens fora; FE3 nome repetido no bloco.
- UC14: novo equipamento (nasce Verde, posicionado na planta); FA1 cadastrar periférico; FA2 editar; FA3 excluir; FE1 campos obrigatórios; FE2 sala no limite.

## 7. Critérios de aceitação

- [ ] Sala com dimensão 0, negativa, texto ou > 100 m é recusada.
- [ ] Duas salas ativas com o mesmo nome no mesmo bloco não são aceitas; em blocos diferentes, são.
- [ ] Equipamento só aceita categoria do tipo equipamento; periférico só do tipo periférico.
- [ ] Excluir sala exclui logicamente seus equipamentos e periféricos, após tela de confirmação.
- [ ] Categoria em uso não é excluída e os itens que a usam são listados.
- [ ] Arquivo PNG renomeado para `.jpg` é aceito; arquivo de texto renomeado para `.png` é recusado com 400; imagem gravada não contém EXIF.

## 8. Cenários de teste

1. Criar sala 12 × 8 m → planta vazia; editar para 5 × 5 com equipamento em (10, 6) → recusado listando o equipamento.
2. Criar equipamento numa sala com 200 equipamentos ativos → recusado.
3. Excluir categoria usada por um equipamento ativo → recusado com a lista.
4. Upload de 6 MB → 413 e texto do formulário mantido.
5. Trocar o ícone de "Computador" → todos os computadores exibem o novo ícone.

## 9. Dependências, dúvidas e pendências

- Depende de: SPEC-01, SPEC-02 (login e perfil).
- O cancelamento de chamados e o descarte de solicitações na exclusão dependem da SPEC-07; até lá, a exclusão trata apenas sala, equipamentos e periféricos.
- [Decisão 2026-11-24] Campo "localização/bancada": no máximo 100 caracteres.
- [ALT-004] A checagem "categoria em uso não é excluída" (RF-028) é entregue na P-016 (#16), quando equipamentos e periféricos existirem; a #13 entrega a exclusão lógica com confirmação.
- [ALT-005] A checagem "reduzir dimensões deixando equipamento fora" (RF-006, UC13 FE2) é entregue na P-016 (#16); a #14 entrega criar, editar e excluir sala.
- *[ALT-009, 2026-12-27]* Nome de equipamento (RF-007) é único entre os ativos da mesma sala, sem diferenciar maiúsculas; repetido → recusado ao cadastrar, trocar o nome e mover de sala.
- *[ALT-008, 2026-12-27]* Na redução de sala (RF-006), "fora" passa a considerar o ícone inteiro, com o tamanho de cada um (SPEC-05 §7), e não só o centro. A conferência roda apenas quando a largura ou o comprimento diminui.
- [Decisão 2026-12-16, Issue #14] Bloco: texto livre, até 30 caracteres. Nome da sala único no bloco sem diferenciar maiúsculas e sem espaços nas pontas. Dimensões aceitam vírgula ou ponto decimal.
- [Decisão 2026-12-16, Issue #15] A P-015 entrega o serviço de imagens, a rota autenticada que as serve e as respostas 400/413 com limite e formatos (testadas por uma rota que só existe no pytest). Manter o texto já digitado quando o envio passa de 5 MB (RF-012; §8 cenário 4) fica com cada formulário com foto, a partir da P-016.
- [Decisão 2026-12-18, Issue #16] Equipamento novo é posicionado automaticamente na primeira célula livre da grade de 0,5 m (RF-010); não há campos de posição no cadastro (mover é a P-021). Até a planta (P-018), equipamentos e periféricos são listados na página da sala. A P-016 é entregue em três etapas.
- [Decisão 2026-12-18, Issue #16] Equipamento: nome obrigatório até 60 caracteres; descrição (até 500), observações (até 5000) e localização (até 100) opcionais. Na edição, a foto pode ser trocada ou removida. Só o formulário de equipamento aceita pedidos de até 20 MB, para que a foto acima de 5 MB volte com o texto mantido e erro 413 (§8 cenário 4); acima de 20 MB vale a página 413 geral.
- [Decisão 2026-12-18, Issue #16] Se a sala não tiver nenhuma célula de 0,5 m livre (todas a menos de 0,5 m de um equipamento, ou sala menor que uma célula), o cadastro é recusado com a mensagem "Não há espaço livre na planta desta sala para mais um equipamento." e nada é gravado.
- [Decisão 2026-12-18, Issue #16] Periférico: nome obrigatório até 60 caracteres e categoria do tipo periférico. Na edição mudam só nome e categoria; o periférico não é transferido para outro equipamento (para isso, exclui-se e cadastra-se de novo; *a partir da Issue #22, usa-se "Transferir", SPEC-05 RF-010*). Periféricos não contam no limite de 200 equipamentos da sala (RNF-007). A exclusão de periférico e de equipamento é entregue na Etapa 3 da P-016, junto com as cascatas.
- [Decisão 2026-12-18, Issue #16] Categoria em uso: a tela de exclusão lista os itens ativos que a usam e não oferece o botão Excluir; um envio direto do formulário é recusado com HTTP 409 (conflito, como em RN-003), sem alteração.
- [Decisão 2026-12-18, Issue #16] Redução de sala (RF-006, UC13 FE2): um equipamento fica "fora" quando sua posição passa da nova medida (x maior que a largura ou y maior que o comprimento); posição exatamente igual à medida ainda conta como dentro.
- [Decisão 2026-12-18, Issue #16] A foto de um equipamento excluído continua guardada na pasta de imagens, pois a exclusão é lógica (RN-002) e prepara a futura restauração.
- *[ALT-006, 2026-12-19]* A partir da P-021, equipamento novo nasce com ícone Pequeno, e a busca pela primeira célula livre considera o tamanho dos ícones já existentes (SPEC-05 RF-009).
