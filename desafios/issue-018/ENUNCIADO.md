# Microdesafio — Issue #18: da sala para a tela

**Tempo estimado:** ~5 minutos (tentativa inicial de até 10 minutos).
**Vamos fazer passo a passo no chat:** uma função de cada vez.

## Contexto
O banco guarda a posição dos equipamentos em metros, e o navegador converte para
pixels conforme o tamanho da tela. Cada ícone também tem um texto para o leitor
de tela. Aqui você faz uma versão em miniatura das duas ideias, com Python comum,
**sem Flask, sem banco e sem importar nada de `app/`**.

## O que fazer
Complete as duas funções em `escala.py`:

1. `para_pixels(metros, largura_sala, largura_tela)` devolve a quantos pixels da
   borda esquerda o equipamento aparece.
   Exemplo: 3 metros, numa sala de 12, numa tela de 800 pixels → `200`.
2. `rotulo(categoria, nome, status)` devolve o texto do `aria-label`.
   Exemplo: `"Computador"`, `"PC-02"`, `"Falha"` → `"Computador PC-02, Falha"`.

Os testes em `test_escala.py` já estão prontos. **Não altere os testes.**
Em `escala.py`, troque somente a linha `raise NotImplementedError` de cada função.

## Como rodar os testes
```bash
docker compose exec -w /app/desafios/issue-018 app python -m pytest -v -p no:cacheprovider test_escala.py
```

## Regras
- **Sem IA escrevendo por você** (nem o Codex).
- Escreva sua solução **exclusivamente** em `desafios/issue-018/`.
- Não importe nem altere nada da pasta `app/`.
- **Salve o arquivo** (Ctrl+S) antes de rodar os testes.
- Ao terminar, avise o agente para fazer o commit `learn(issue-018): concluir desafio prático`.
