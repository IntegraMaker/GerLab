# Microdesafio — Issue #10: a portaria do evento

**Tempo estimado:** ~5 minutos (tentativa inicial de até 10 minutos).

## Contexto
Na Issue #10, o link de confirmação vale uma vez, tem prazo de 24 horas e só
pode ser pedido de novo depois de 1 minuto. Aqui você faz isso em miniatura,
**sem Flask, sem banco e sem importar nada de `app/`**.

## O que fazer
Complete as duas funções em `pulseira.py`:

1. `pode_pedir_outra(segundos)` devolve:
   - `True` se `segundos` é `None` (a pessoa nunca pediu);
   - `True` se já passaram **60 segundos ou mais**;
   - `False` nos outros casos.
2. `situacao(usada, horas)` devolve:
   - `"INVALIDA"` se já foi usada (mesmo que também esteja vencida);
   - `"VENCIDA"` se tem **24 horas ou mais**;
   - `"VALIDA"` nos outros casos.

Os testes em `test_pulseira.py` já estão prontos. **Não altere os testes.**
Em `pulseira.py`, **não apague as linhas prontas** (os `def` e os textos entre
aspas triplas). Troque somente a linha `raise NotImplementedError` de cada função.

## Como rodar os testes
```bash
docker compose exec app pytest desafios/issue-010 -v
```
Antes da sua solução, os testes falham (é esperado). Depois, todos devem passar.

## Dicas (use só se travar)
1. Para perguntar se algo é `None`, use `is None`.
2. "Maior ou igual" se escreve `>=`.
3. A ordem das perguntas importa: o primeiro `return` encerra a função.

## Regras
- **Sem IA escrevendo por você** (nem o Codex). Dúvidas: mostre a tentativa ao tutor.
- Escreva sua solução **exclusivamente** em `desafios/issue-010/`.
- Não importe nem altere nada da pasta `app/`.
- **Salve o arquivo** (Ctrl+S) antes de rodar os testes.
- Ao terminar, avise o agente para fazer o commit `learn(issue-010): concluir desafio prático`.
