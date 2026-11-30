# Microdesafio — Issue #8: o sino da Ana

**Tempo estimado:** ~5 minutos (tentativa inicial de até 10 minutos).

## Contexto
Na Issue #8, cada pessoa vê e marca **somente os próprios avisos**. O número
no sino é a quantidade de avisos **não lidos daquela pessoa**.

Aqui você vai fazer o sino em miniatura, **sem Flask, sem banco e sem importar
nada de `app/`**. Cada aviso é um dicionário:

```python
{"para": "Ana", "texto": "Falha no PC 3", "lido": False}
```

## O que fazer
Complete as duas funções em `sino.py`:

1. `contar_nao_lidas(avisos, pessoa)` devolve **quantos** avisos são da pessoa
   **e** ainda não foram lidos.
2. `marcar_todas(avisos, pessoa)` muda `"lido"` para `True` em todos os avisos
   **da pessoa**. Os avisos das outras pessoas **não podem mudar**.

Os testes em `test_sino.py` já estão prontos. **Não altere os testes.**
Em `sino.py`, **não apague as linhas prontas** (os `def` e os textos entre
aspas triplas). Troque somente a linha `raise NotImplementedError` de cada função.

## Como rodar os testes
```bash
docker compose exec app pytest desafios/issue-008 -v
```
Antes da sua solução, os testes falham (é esperado). Depois, todos devem passar.

## Dicas (use só se travar)
1. Percorra os avisos com `for aviso in avisos:`.
2. Para contar, comece uma variável em zero antes do `for` e some 1 quando o
   aviso servir. Não esqueça o `return` no final.
3. Para exigir duas condições ao mesmo tempo, use `and` no `if`.
4. Para ler um valor do dicionário: `aviso["para"]`. Para mudar, coloque o novo
   valor depois do `=`, como em qualquer variável.

## Regras
- Escreva sua solução **exclusivamente** em `desafios/issue-008/`.
- Não importe nem altere nada da pasta `app/`.
- **Salve o arquivo** antes de rodar os testes.
- Ao terminar, avise o agente para fazer o commit `learn(issue-008): concluir desafio prático`.
