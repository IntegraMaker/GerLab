# Microdesafio — Issue #11: pulseiras e ingressos

**Tempo estimado:** ~5 minutos (tentativa inicial de até 10 minutos).

## Contexto
Na Issue #11, quando alguém redefine a senha:
- o banco sobe a **versão** da pessoa (`+= 1`), e toda pulseira (cookie) com
  número antigo deixa de valer;
- o link do e-mail é **gasto**: usado uma vez, não troca a senha de novo.

Aqui você faz isso em miniatura, **sem Flask, sem banco e sem importar nada de `app/`**.

## O que fazer
Complete as duas funções em `ingresso.py`:

1. `pulseira_vale(versao_pulseira, versao_banco)` devolve:
   - `True` se os dois números são **iguais**;
   - `False` se são diferentes.
2. `versao_depois(link_usado, versao_banco)` devolve a versão que o banco
   guarda depois que alguém tenta trocar a senha com o link:
   - se `link_usado` é `True` (ingresso rasgado): nada muda, devolve `versao_banco`;
   - se `link_usado` é `False`: a senha é trocada, devolve `versao_banco + 1`.

Os testes em `test_ingresso.py` já estão prontos. **Não altere os testes.**
Em `ingresso.py`, **não apague as linhas prontas** (os `def` e os textos entre
aspas triplas). Troque somente a linha `raise NotImplementedError` de cada função.

## Como rodar os testes
```bash
docker compose exec app pytest desafios/issue-011 -v
```
Antes da sua solução, os testes falham (é esperado). Depois, todos devem passar.

## Dicas (use só se travar)
1. "É igual?" em Python se escreve `==` (dois sinais). Um só `=` guarda valor.
2. Uma comparação como `a == b` já é `True` ou `False`: dá para devolver ela direto.
3. Na segunda função, a ideia é a mesma da Issue #10: `if` … `return` … senão `return` ….

## Regras
- **Sem IA escrevendo por você** (nem o Codex). Dúvidas: mostre a tentativa ao tutor.
- Escreva sua solução **exclusivamente** em `desafios/issue-011/`.
- Não importe nem altere nada da pasta `app/`.
- **Salve o arquivo** (Ctrl+S) antes de rodar os testes.
- Ao terminar, avise o agente para fazer o commit `learn(issue-011): concluir desafio prático`.
