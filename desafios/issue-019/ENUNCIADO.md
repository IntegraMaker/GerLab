# Microdesafio — Issue #19: zoom e gesto

**Tempo estimado:** ~5 minutos (tentativa inicial de até 10 minutos).
**Vamos fazer passo a passo no chat:** uma função de cada vez.

## Contexto
Na planta, dar zoom é mostrar menos metros da sala no mesmo espaço da tela. E o
código separa clique de arrasto medindo quanto o mouse andou. Aqui você faz uma
versão em miniatura das duas ideias, com Python comum, **sem Flask, sem banco e
sem importar nada de `app/`**.

## O que fazer
Complete as duas funções em `zoom.py`:

1. `metros_visiveis(largura_sala, zoom)` devolve quantos metros de largura
   aparecem na tela.
   Exemplo: sala de 12 metros com zoom 2 → `6`.
2. `gesto(pixels)` devolve `"clique"` se o mouse andou **menos de 5** pixels;
   senão, devolve `"arrasto"`.
   Exemplos: `2` → `"clique"`; `30` → `"arrasto"`.

Os testes em `test_zoom.py` já estão prontos. **Não altere os testes.**
Em `zoom.py`, troque somente a linha `raise NotImplementedError` de cada função.

## Como rodar os testes
```bash
docker compose exec -w /app/desafios/issue-019 app python -m pytest -v -p no:cacheprovider test_zoom.py
```

## Regras
- **Sem IA escrevendo por você** (nem o Codex).
- Escreva sua solução **exclusivamente** em `desafios/issue-019/`.
- Não importe nem altere nada da pasta `app/`.
- **Salve o arquivo** (Ctrl+S) antes de rodar os testes.
- Ao terminar, avise o agente para fazer o commit `learn(issue-019): concluir desafio prático`.
