# Microdesafio — Issue #23: limpar e trocar

**Tempo estimado:** ~5 minutos (tentativa inicial de até 10 minutos).
**Vamos fazer passo a passo no chat:** uma função de cada vez.

## Contexto
As observações só aceitam as marcas de uma lista de permitidas, e cada troca guarda o
texto anterior. Aqui você faz uma versão em miniatura das duas ideias, com Python comum,
**sem Flask, sem banco e sem importar nada de `app/`**.

## O que fazer
Complete as duas funções em `observacao.py`:

1. `so_permitidas(marcas)` recebe uma lista de marcas e devolve uma **nova lista** só com
   as que estão em `PERMITIDAS`, na mesma ordem.
   Exemplo: `so_permitidas(["b", "script", "i"])` → `["b", "i"]`.
2. `trocar(item, novo)` troca o texto de `item["observacoes"]` pelo novo e **devolve o
   texto anterior**.
   Exemplo: se `item` é `{"observacoes": "antigo"}`, `trocar(item, "novo")` → `"antigo"`,
   e depois `item["observacoes"]` vale `"novo"`.

Os testes em `test_observacao_mini.py` já estão prontos. **Não altere os testes.**
Em `observacao.py`, troque somente a linha `raise NotImplementedError` de cada função.

## Como rodar os testes
```bash
docker compose exec -w /app/desafios/issue-023 app python -m pytest -v -p no:cacheprovider test_observacao_mini.py
```

## Regras
- **Sem IA escrevendo por você** (nem o Codex).
- Escreva sua solução **exclusivamente** em `desafios/issue-023/`.
- Não importe nem altere nada da pasta `app/`.
- **Salve o arquivo** (Ctrl+S) antes de rodar os testes.
- Ao terminar, avise o agente para fazer o commit `learn(issue-023): concluir desafio prático`.
