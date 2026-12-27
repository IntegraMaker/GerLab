# Microdesafio — Issue #21: o ícone cabe na sala?

**Tempo estimado:** ~5 minutos (tentativa inicial de até 10 minutos).
**Vamos fazer passo a passo no chat:** uma função de cada vez.

## Contexto
A posição guardada é a do **centro** do ícone, mas o ícone **inteiro** precisa caber
na sala. Aqui você faz uma versão em miniatura dessa conta, só na largura, com Python
comum, **sem Flask, sem banco e sem importar nada de `app/`**.

Todas as medidas estão em **centímetros**: sala de 12 m = `1200`, ícone Médio = `90`.

## O que fazer
Complete as duas funções em `layout.py`:

1. `metade(lado)` devolve a distância do centro até a borda do ícone.
   Exemplo: `metade(90)` → `45`.
2. `cabe(x, lado, largura)` devolve `True` se o ícone inteiro cabe na sala e `False`
   se passa da parede da esquerda ou da direita. Encostar na parede **pode**.
   Exemplos: `cabe(600, 90, 1200)` → `True`; `cabe(1180, 90, 1200)` → `False`.

Os testes em `test_layout_mini.py` já estão prontos. **Não altere os testes.**
Em `layout.py`, troque somente a linha `raise NotImplementedError` de cada função.

## Como rodar os testes
```bash
docker compose exec -w /app/desafios/issue-021 app python -m pytest -v -p no:cacheprovider test_layout_mini.py
```

## Regras
- **Sem IA escrevendo por você** (nem o Codex).
- Escreva sua solução **exclusivamente** em `desafios/issue-021/`.
- Não importe nem altere nada da pasta `app/`.
- **Salve o arquivo** (Ctrl+S) antes de rodar os testes.
- Ao terminar, avise o agente para fazer o commit `learn(issue-021): concluir desafio prático`.
