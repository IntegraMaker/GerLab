# Microdesafio — Issue #17: o placar dos laboratórios

**Tempo estimado:** ~5 minutos (tentativa inicial de até 10 minutos).
**Desta vez vamos fazer passo a passo no chat**: o tutor pergunta, você escreve
cada linha, e só depois coloca no arquivo.

## Contexto
O dashboard conta quantos equipamentos de cada status há em cada sala e, com o
filtro, mostra só as salas que têm pelo menos um equipamento naquele status.
Aqui você faz uma versão em miniatura, com listas e dicionários comuns do Python,
**sem Flask, sem banco e sem importar nada de `app/`**.

## O que fazer
Complete as duas funções em `placar.py`:

1. `contar(status_da_sala)` recebe uma lista de textos de status, como
   `["VERDE", "VERDE", "VERMELHO"]`, e devolve um dicionário com a contagem dos
   três status, **sempre com as três chaves**:
   `{"VERDE": 2, "AMARELO": 0, "VERMELHO": 1}`.
2. `salas_com(salas, status)` recebe uma lista de salas (dicionários com `"nome"`
   e `"contagem"`) e devolve a **lista de nomes** das salas cuja contagem daquele
   status é **maior que zero**, na mesma ordem.

Os testes em `test_placar.py` já estão prontos. **Não altere os testes.**
Em `placar.py`, troque somente a linha `raise NotImplementedError` de cada função.

## Como rodar os testes
```bash
docker compose exec -w /app/desafios/issue-017 app python -m pytest -v -p no:cacheprovider test_placar.py
```

## Regras
- **Sem IA escrevendo por você** (nem o Codex).
- Escreva sua solução **exclusivamente** em `desafios/issue-017/`.
- Não importe nem altere nada da pasta `app/`.
- **Salve o arquivo** (Ctrl+S) antes de rodar os testes.
- Ao terminar, avise o agente para fazer o commit `learn(issue-017): concluir desafio prático`.
