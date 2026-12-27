# SPEC-05 — Layout da sala e observações

- **Status:** Aprovada pelo estudante em 2026-11-24
- **Issues:** [#21](https://github.com/IntegraMaker/GerLab/issues/21) P-021, [#22](https://github.com/IntegraMaker/GerLab/issues/22) P-022, [#23](https://github.com/IntegraMaker/GerLab/issues/23) P-023, [#37](https://github.com/IntegraMaker/GerLab/issues/37) P-037 — card no Project [GerLab](https://github.com/users/IntegraMaker/projects/9)
- **Fontes:** `spec.md` RF09, RF10, RF13; `casos-de-uso.md` UC10, UC11; `plan.md` (posição livre em grade de 0,5 m); protótipo tela "Planta" (botões "Editar layout", "Mover", "Editar observação")
- **Casos de uso:** UC10, UC11

## 1. Objetivo

Permitir que Servidores e Administradores reposicionem equipamentos (na sala ou entre salas), transfiram periféricos e editem observações formatadas.

## 2. Atores

Servidor, Administrador.

## 3. Requisitos funcionais

- **RF-009 — Posicionamento:** no modo "Editar layout", arrastar o ícone para a nova posição (mouse e toque). Posição gravada em metros e mantida ao recarregar e em qualquer tela. Soltar fora da sala ou sobre outro ícone → volta à posição anterior com aviso. Alternativa sem arrastar: setas do teclado ou formulário de coordenadas. Modo de edição não aparece para Estudante; requisição direta → 403.
  - *[ALT-006]* **Tamanho do ícone:** cada equipamento é Pequeno (0,45 m, padrão), Médio (0,90 m) ou Grande (1,35 m) na planta. Servidor e Administrador podem mudar. Se o novo tamanho cobrir outro ícone ou sair da sala → recusado com aviso, tamanho anterior mantido. Gera log com valores anterior e novo.
- **RF-010 — Modificação de layout:** mover equipamento para qualquer sala ativa; leva periféricos, histórico, ocorrências e chamado não fechado. Na sala de destino o sistema propõe posição livre (primeira célula livre numa grade de 0,5 m [Fonte: plan.md]); sem espaço livre, o usuário escolhe. Salas excluídas ou no limite de 200 equipamentos não aparecem como destino. Transferir periférico entre equipamentos; o periférico passa à sala do novo equipamento. Log com sala e posição anteriores e novas.
- **RF-013 — Observações formatadas:** observações da sala e do equipamento aceitam negrito, itálico, listas e links (apenas `http`/`https`); qualquer outra marcação é removida antes de gravar (biblioteca nh3); até 5.000 caracteres; cada edição gera log com a versão anterior.

## 4. Fluxos

- UC10: ativar edição → arrastar → validar limites → gravar em metros + log → confirmar sem recarregar. FA1 mover para outra sala; FA2 transferir periférico; FA3 teclado/formulário; FE1 fora da sala/sobreposto; FE2 Estudante → 403; FE3 sala de destino no limite.
- UC11: "Editar observações" → editor → salvar → sanitizar + log. FA1 observação do equipamento; FE1 script removido; FE2 > 5.000 caracteres.

## 5. Critérios de aceitação

- [ ] Posição (x, y) fora de [0, largura] × [0, comprimento] é recusada pelo servidor.
- [ ] Posição sobre outro ícone é recusada pelo servidor.
- [ ] Mover equipamento para outra sala leva os periféricos e mantém o histórico e o chamado.
- [ ] `<script>` e links `javascript:` nas observações são removidos; negrito, itálico, listas e links `https` permanecem.
- [ ] Movimentação e edição de observação geram log com valores anterior e novo.
- [ ] O movimento pode ser feito apenas com o teclado.
- [ ] *[ALT-006]* Tamanho que cobre outro ícone ou sai da sala é recusado pelo servidor; mudança aceita gera log.

## 6. Cenários de teste

1. Servidor move PC-01 para (3,5; 2,0) numa sala 12 × 8 → gravado e log criado.
2. Estudante envia POST de movimentação → 403, posição inalterada.
3. Mover para sala com 200 equipamentos → sala não aparece como destino e POST direto é recusado.
4. Observação com `<b>ok</b><script>x</script>` → grava `<b>ok</b>`.
5. *[ALT-006]* Servidor muda o PC-01 de Pequeno para Grande com espaço em volta → gravado e log criado; com vizinho a 0,5 m → recusado, continua Pequeno.
6. *[ALT-006]* Estudante envia POST de mudança de tamanho → 403, tamanho inalterado.

## 7. Dependências, dúvidas e pendências

- Depende de: SPEC-03, SPEC-04.
- [Decisão, substituída em 2026-12-27 pela regra dos quadrados, abaixo] Sobreposição = distância < 0,5 m entre os centros dos ícones (coerente com a grade de 0,5 m).
- [Decisão] Editor de observações sem biblioteca externa: botões que inserem a marcação básica num `<textarea>` e prévia sanitizada no servidor via HTMX.
- *[ALT-006, 2026-12-19]* A distância mínima de 0,5 m vale entre ícones Pequenos. Com ícones maiores, a regra passa a considerar o tamanho de cada um. Pendência: definir o cálculo exato de sobreposição e de borda no início da P-021. *(Resolvida em 2026-12-27, abaixo.)*
- [Decisão 2026-12-27, Issue #21] **Borda:** o ícone inteiro precisa caber na sala, ou seja, o centro fica a pelo menos meio ícone de cada parede (encostar pode).
- [Decisão 2026-12-27, Issue #21] **Sobreposição:** os ícones são quadrados e precisa sobrar uma folga de 5 cm entre eles. São recusados quando, na largura e no comprimento ao mesmo tempo, a distância entre os centros é menor que a soma das metades dos lados + 0,05 m. Entre dois Pequenos lado a lado continua 0,5 m; na diagonal a regra ficou mais exigente, para as pontas não se cobrirem. Vale também para a posição automática de equipamento novo.
- [Decisão 2026-12-27, Issue #21] **Posição livre:** o ícone fica onde foi solto (em centímetros), sem grudar numa grade.
- [Decisão 2026-12-27, Issue #21] Soltar grava na hora. Teclado: setas movem 10 cm, Enter grava, Esc (ou sair do ícone) cancela. O formulário de X, Y e tamanho fica no painel de detalhes e funciona sem JavaScript.
- [Decisão 2026-12-27, Issue #22] **Outra sala:** o equipamento vai direto para a primeira célula livre da sala de destino (sem tela de confirmação de X e Y) e a planta de lá é aberta, com ele selecionado, para ajustar arrastando.
- [Decisão 2026-12-27, Issue #22] O tamanho do ícone é mantido na mudança. Sem célula livre para esse tamanho, nada muda e a tela pede X e Y.
- [Decisão 2026-12-27, Issue #23] As observações são editadas numa página própria, aberta por "Editar observações" na planta (sala) e no painel (equipamento), com botões de formatação e prévia automática. O campo sai dos formulários de sala e de equipamento do Administrador: há um caminho só.
- [Issue #23] O limite de 5.000 caracteres (RF-013) conta as marcas de formatação e vale também para a sala, que aceitava 500. Links precisam começar com `http://` ou `https://`; os outros perdem o endereço e fica só o texto. A observação do equipamento aparece no painel dele. Textos anteriores continuam valendo.
- *[ALT-009, 2026-12-27]* Mover para uma sala que já tem equipamento ativo com o mesmo nome é recusado com aviso (SPEC-03 §9).
- [Issue #22] Periférico pode ser transferido para equipamento ativo de qualquer sala ativa. "Chamado e ocorrências acompanham o equipamento" (RF-010) é conferido quando eles existirem (#25 em diante).
