# Microdesafio — Issue #12: o segurança da porta

**Tempo estimado:** ~5 minutos (tentativa inicial de até 10 minutos).

## Contexto
Na Issue #12, o pedido de perfil Administrador passa por um "segurança":
- quem **não é Servidor** é barrado com **403** (o `@exige`);
- quem já tem um pedido **PENDENTE** recebe **409**;
- os outros podem pedir (**"OK"**).

E, ao trocar a senha, a pessoa ganha uma pulseira nova no formato `"id:versão"`.

Aqui você faz isso em miniatura, **sem Flask, sem banco e sem importar nada de `app/`**.

## O que fazer
Complete as duas funções em `porta.py`:

1. `pulseira(usuario_id, versao)` devolve o texto `"id:versão"`.
   Exemplo: `pulseira(7, 2)` → `"7:2"`.
2. `responder_pedido(perfil, ultimo_estado)` devolve:
   - `403` se `perfil` **não** é `"SERVIDOR"` (mesmo que tenha pedido pendente);
   - `409` se `ultimo_estado` é `"PENDENTE"`;
   - `"OK"` nos outros casos (nunca pediu = `None`, ou `"RECUSADA"`).

Os testes em `test_porta.py` já estão prontos. **Não altere os testes.**
Em `porta.py`, **não apague as linhas prontas** (os `def` e os textos entre
aspas triplas). Troque somente a linha `raise NotImplementedError` de cada função.

## Como rodar os testes
```bash
docker compose exec app pytest desafios/issue-012 -v
```
Antes da sua solução, os testes falham (é esperado). Depois, todos devem passar.

## Dicas (use só se travar)
1. Olhe como `get_id` monta a pulseira em `app/models/usuario.py` (só olhar, não importar).
2. "Diferente de" se escreve `!=`.
3. A ordem das perguntas importa: o segurança da porta vem **antes** de olhar o pedido.

## Regras
- **Sem IA escrevendo por você** (nem o Codex). Dúvidas: mostre a tentativa ao tutor.
- Escreva sua solução **exclusivamente** em `desafios/issue-012/`.
- Não importe nem altere nada da pasta `app/`.
- **Salve o arquivo** (Ctrl+S) antes de rodar os testes.
- Ao terminar, avise o agente para fazer o commit `learn(issue-012): concluir desafio prático`.
