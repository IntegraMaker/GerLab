# Microdesafio — Issue #20: histórico em miniatura

**Tempo estimado:** ~5 minutos (tentativa inicial de até 10 minutos).
**Vamos fazer passo a passo no chat:** uma função de cada vez.

## Contexto
O histórico mostra o mais recente em cima e, quando o equipamento foi excluído,
só o Administrador vê. Aqui você faz uma versão em miniatura das duas ideias, com
Python comum, **sem Flask, sem banco e sem importar nada de `app/`**.

## O que fazer
Complete as duas funções em `historico.py`:

1. `mais_recente_primeiro(datas)` devolve a lista de datas da mais recente para a
   mais antiga. As datas são textos no formato ano-mês-dia.
   Exemplo: `["2026-12-10", "2026-12-20"]` → `["2026-12-20", "2026-12-10"]`.
2. `pode_ver(excluido, perfil)` devolve `True` se a pessoa pode ver o histórico e
   `False` se não pode. Equipamento ativo: todos veem. Excluído: só `"ADMINISTRADOR"`.
   Exemplos: `(False, "ESTUDANTE")` → `True`; `(True, "ESTUDANTE")` → `False`.

Os testes em `test_historico_mini.py` já estão prontos. **Não altere os testes.**
Em `historico.py`, troque somente a linha `raise NotImplementedError` de cada função.

## Como rodar os testes
```bash
docker compose exec -w /app/desafios/issue-020 app python -m pytest -v -p no:cacheprovider test_historico_mini.py
```

## Regras
- **Sem IA escrevendo por você** (nem o Codex).
- Escreva sua solução **exclusivamente** em `desafios/issue-020/`.
- Não importe nem altere nada da pasta `app/`.
- **Salve o arquivo** (Ctrl+S) antes de rodar os testes.
- Ao terminar, avise o agente para fazer o commit `learn(issue-020): concluir desafio prático`.
