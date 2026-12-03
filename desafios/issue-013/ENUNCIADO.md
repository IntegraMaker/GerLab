# Microdesafio — Issue #13: a recepcionista das categorias

**Tempo estimado:** ~5 minutos (tentativa inicial de até 10 minutos).

## Contexto
Na Issue #13, o nome da categoria é único **entre as ativas**, sem diferenciar
maiúsculas e sem os espaços das pontas ("Monitor" = " monitor "). Categoria
excluída (riscada) não conta: o nome dela fica livre.

Aqui você faz a "recepcionista" em miniatura, **sem Flask, sem banco e sem
importar nada de `app/`**. Cada categoria é um dicionário assim:

```python
{"nome": "Computador", "excluida": False}
```

## O que fazer
Complete as duas funções em `recepcao.py`:

1. `mesmo_nome(a, b)` devolve `True` se os dois nomes são iguais **depois de**
   tirar os espaços das pontas e passar tudo para minúsculas; senão `False`.
2. `nome_livre(nome, categorias)` devolve:
   - `False` se existe na lista alguma categoria **não excluída** com o mesmo nome;
   - `True` nos outros casos (lista vazia, só nomes diferentes, ou o igual está excluído).
   Use a sua `mesmo_nome` aqui dentro.

Os testes em `test_recepcao.py` já estão prontos. **Não altere os testes.**
Em `recepcao.py`, **não apague as linhas prontas** (os `def` e os textos entre
aspas triplas). Troque somente a linha `raise NotImplementedError` de cada função.

## Como rodar os testes
```bash
docker compose exec app pytest desafios/issue-013 -v
```
Antes da sua solução, os testes falham (é esperado). Depois, todos devem passar.

## Dicas (use só se travar)
1. Para um texto `t`: `t.strip()` tira os espaços das pontas e `t.lower()` deixa
   tudo minúsculo. Dá para juntar: `t.strip().lower()`.
2. Para olhar cada categoria da lista: `for categoria in categorias:` e, dentro,
   `categoria["nome"]` e `categoria["excluida"]`.
3. Achou uma ativa com o mesmo nome? `return False` na hora. Só depois do `for`
   (olhou todas e não achou) é que você devolve `True`.

## Regras
- **Sem IA escrevendo por você** (nem o Codex). Dúvidas: mostre a tentativa ao tutor.
- Escreva sua solução **exclusivamente** em `desafios/issue-013/`.
- Não importe nem altere nada da pasta `app/`.
- **Salve o arquivo** (Ctrl+S) antes de rodar os testes.
- Ao terminar, avise o agente para fazer o commit `learn(issue-013): concluir desafio prático`.
