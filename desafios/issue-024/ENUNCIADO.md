# Microdesafio — Issue #24: o porteiro dos status

**Tempo estimado:** ~5 minutos (tentativa inicial de até 10 minutos).
**Vamos fazer passo a passo no chat:** uma função de cada vez.

## Contexto
O motor de transições confere se a mudança está na tabela e se a versão é a atual. Aqui você
faz uma versão em miniatura das duas ideias, com Python comum, **sem Flask, sem banco e sem
importar nada de `app/`**.

## O que fazer
Complete as duas funções em `porteiro.py`:

1. `existe_na_tabela(de, para)` procura a mudança em `TABELA` e devolve `True` se ela existe
   e `False` se não existe. **Use um `for`** para olhar linha por linha.
   Exemplos: `existe_na_tabela("verde", "vermelho")` → `True`;
   `existe_na_tabela("verde", "verde")` → `False`.
2. `mudar(pc, novo, versao)` confere se `versao` é igual a `pc["versao"]`:
   - se for **diferente**, devolve `409` e não muda nada;
   - se for **igual**, troca `pc["status"]` pelo novo, soma 1 em `pc["versao"]` e devolve `200`.

Os testes em `test_porteiro_mini.py` já estão prontos. **Não altere os testes.**
Em `porteiro.py`, troque somente a linha `raise NotImplementedError` de cada função.

## Como rodar os testes
```bash
docker compose exec -w /app/desafios/issue-024 app python -m pytest -v -p no:cacheprovider test_porteiro_mini.py
```

## Regras
- **Sem IA escrevendo por você** (nem o Codex).
- Escreva sua solução **exclusivamente** em `desafios/issue-024/`.
- Não importe nem altere nada da pasta `app/`.
- **Salve o arquivo** (Ctrl+S) antes de rodar os testes.
- Ao terminar, avise o agente para fazer o commit `learn(issue-024): concluir desafio prático`.
