# Microdesafio — Issue #16: a etiqueta da caixa de mudança

**Tempo estimado:** ~5 minutos (tentativa inicial de até 10 minutos).

## Contexto
Na Issue #16, quando a sala é excluída, a sala, os equipamentos e os periféricos
recebem **o mesmo `exclusao_id`**, como uma etiqueta colada em tudo que saiu na
mesma caixa de mudança. Para restaurar, basta procurar quem tem aquela etiqueta.

E ao reduzir uma sala, um equipamento fica **fora** quando a posição passa da
medida: `x` maior que a largura **ou** `y` maior que o comprimento (na medida
exata ainda está dentro).

Aqui você faz uma versão em miniatura, com listas e dicionários comuns do Python,
**sem Flask, sem banco e sem importar nada de `app/`**.

Cada item é um dicionário assim:

```python
{"nome": "PC-01", "exclusao_id": "tarde"}     # excluído junto com a sala
{"nome": "PC-03", "exclusao_id": None}         # ativo (nunca foi excluído)
```

## O que fazer
Complete as duas funções em `caixa.py`:

1. `para_restaurar(itens, exclusao_id)` devolve a **lista de nomes** dos itens cujo
   `exclusao_id` é **igual** ao que foi pedido, na mesma ordem em que aparecem.
   Se ninguém tiver aquela etiqueta, devolve uma lista vazia `[]`.
2. `fica_fora(x, y, largura, comprimento)` devolve `True` se o equipamento
   ficaria fora da sala (`x > largura` **ou** `y > comprimento`); senão `False`.

Os testes em `test_caixa.py` já estão prontos. **Não altere os testes.**
Em `caixa.py`, **não apague as linhas prontas** (os `def` e os textos entre
aspas triplas). Troque somente a linha `raise NotImplementedError` de cada função.

## Como rodar os testes
```bash
docker compose exec -w /app/desafios/issue-016 app python -m pytest -v -p no:cacheprovider test_caixa.py
```
Antes da sua solução, os testes falham (é esperado). Depois, todos devem passar.

## Dicas (use só se travar)
1. Comece com uma lista vazia: `nomes = []`. Percorra com `for item in itens:`.
2. Dentro do `for`, use `if item["exclusao_id"] == exclusao_id:` e então
   `nomes.append(item["nome"])`. No fim (fora do `for`), `return nomes`.
3. Para `fica_fora`, uma linha basta: `return x > largura or y > comprimento`.

## Regras
- **Sem IA escrevendo por você** (nem o Codex). Dúvidas: mostre a tentativa ao tutor.
- Escreva sua solução **exclusivamente** em `desafios/issue-016/`.
- Não importe nem altere nada da pasta `app/`.
- **Salve o arquivo** (Ctrl+S) antes de rodar os testes.
- Ao terminar, avise o agente para fazer o commit `learn(issue-016): concluir desafio prático`.
