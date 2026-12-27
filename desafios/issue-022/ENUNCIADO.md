# Microdesafio — Issue #22: mudança de sala em miniatura

**Tempo estimado:** ~5 minutos (tentativa inicial de até 10 minutos).
**Vamos fazer passo a passo no chat:** uma função de cada vez.

## Contexto
Ao mudar de sala, o equipamento vai para o primeiro lugar livre, e o nome dele não
pode repetir na sala nova. Aqui você faz uma versão em miniatura das duas ideias, com
Python comum, **sem Flask, sem banco e sem importar nada de `app/`**.

## O que fazer
Complete as duas funções em `mudanca.py`:

1. `primeiro_livre(lugares, ocupados)` devolve o primeiro lugar da lista `lugares`
   que não está na lista `ocupados`. Se todos estiverem ocupados, devolve `None`.
   Exemplo: `primeiro_livre([1, 2, 3], [1])` → `2`.
2. `pode_mover(nome, nomes_na_sala)` devolve `False` se o nome já existe na sala e
   `True` se não existe. Maiúsculas não fazem diferença. Os nomes em `nomes_na_sala`
   já estão em minúsculas.
   Exemplos: `pode_mover("PC01", ["pc01"])` → `False`; `pode_mover("PC02", ["pc01"])` → `True`.

Os testes em `test_mudanca_mini.py` já estão prontos. **Não altere os testes.**
Em `mudanca.py`, troque somente a linha `raise NotImplementedError` de cada função.

## Como rodar os testes
```bash
docker compose exec -w /app/desafios/issue-022 app python -m pytest -v -p no:cacheprovider test_mudanca_mini.py
```

## Regras
- **Sem IA escrevendo por você** (nem o Codex).
- Escreva sua solução **exclusivamente** em `desafios/issue-022/`.
- Não importe nem altere nada da pasta `app/`.
- **Salve o arquivo** (Ctrl+S) antes de rodar os testes.
- Ao terminar, avise o agente para fazer o commit `learn(issue-022): concluir desafio prático`.
