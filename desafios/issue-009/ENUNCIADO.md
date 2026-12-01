# Microdesafio — Issue #9: a secretaria dos crachás

**Tempo estimado:** ~5 minutos (tentativa inicial de até 10 minutos).

## Contexto
Na Issue #9, o domínio do e-mail define o perfil da conta, e a pessoa digita
só a parte antes do `@`. Aqui você faz isso em miniatura, **sem Flask, sem
banco e sem importar nada de `app/`**.

## O que fazer
Complete as duas funções em `cracha.py`:

1. `prefixo_valido(prefixo)` devolve `True` se o texto **não está vazio** e
   **não tem `@`**. Nos outros casos, devolve `False`.
2. `perfil_do_dominio(dominio)` devolve:
   - `"ESTUDANTE"` para `"academico.ifpb.edu.br"`;
   - `"SERVIDOR"` para `"ifpb.edu.br"`;
   - `None` para qualquer outro domínio.

Os testes em `test_cracha.py` já estão prontos. **Não altere os testes.**
Em `cracha.py`, **não apague as linhas prontas** (os `def` e os textos entre
aspas triplas). Troque somente a linha `raise NotImplementedError` de cada função.

## Como rodar os testes
```bash
docker compose exec app pytest desafios/issue-009 -v
```
Antes da sua solução, os testes falham (é esperado). Depois, todos devem passar.

## Dicas (use só se travar)
1. Um texto vazio é `""`. Para comparar, use `==`.
2. Para saber se uma letra aparece num texto, use `in`. Exemplo: `"x" in palavra`.
3. Para decidir entre vários casos, use `if`, `elif` e `return`.
4. `None` quer dizer "nada" e se escreve sem aspas.

## Regras
- **Sem IA escrevendo por você** (nem o Codex). Dúvidas: mostre a tentativa ao tutor.
- Escreva sua solução **exclusivamente** em `desafios/issue-009/`.
- Não importe nem altere nada da pasta `app/`.
- **Salve o arquivo** (Ctrl+S) antes de rodar os testes.
- Ao terminar, avise o agente para fazer o commit `learn(issue-009): concluir desafio prático`.
