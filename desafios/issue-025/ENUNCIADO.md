# Microdesafio — Issue #25: o mural de recados

**Tempo estimado:** ~5 minutos (tentativa inicial de até 10 minutos).
**Vamos fazer passo a passo no chat:** uma função de cada vez.

## Contexto
Um recado oculto continua guardado, mas só o Administrador o vê, e ele não conta como "última
ocorrência". Aqui você faz uma versão em miniatura das duas ideias, com Python comum,
**sem Flask, sem banco e sem importar nada de `app/`**.

Cada recado é um dicionário: `{"texto": "Mouse falhando", "oculto": False}`.

## O que fazer
Complete as duas funções em `mural.py`:

1. `ultimo_visivel(recados)` recebe a lista de recados, **do mais novo para o mais antigo**, e
   devolve o **texto** do primeiro que **não** está oculto. Se todos estiverem ocultos (ou a lista
   estiver vazia), devolve `None`. **Use um `for`.**
2. `pode_ver(perfil, recado)` devolve `True` ou `False`:
   - recado que não está oculto: todo mundo vê;
   - recado oculto: só o perfil `"administrador"` vê.

Os testes em `test_mural_mini.py` já estão prontos. **Não altere os testes.**
Em `mural.py`, troque somente a linha `raise NotImplementedError` de cada função.

## Como rodar os testes
```bash
docker compose exec -w /app/desafios/issue-025 app python -m pytest -v -p no:cacheprovider test_mural_mini.py
```

## Regras
- **Sem IA escrevendo por você** (nem o Codex).
- Escreva sua solução **exclusivamente** em `desafios/issue-025/`.
- Não importe nem altere nada da pasta `app/`.
- **Salve o arquivo** (Ctrl+S) antes de rodar os testes.
- Ao terminar, avise o agente para fazer o commit `learn(issue-025): concluir desafio prático`.
