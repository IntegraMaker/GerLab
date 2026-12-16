# Microdesafio — Issue #14: a fita métrica e o endereço da sala

**Tempo estimado:** ~5 minutos (tentativa inicial de até 10 minutos).

## Contexto
Na Issue #14, a pessoa digita as medidas da sala como texto ("12,5", "abc"...),
e o sistema só aceita números **maiores que 0 e até 100**, com vírgula ou ponto.
E o nome da sala é único **dentro do bloco**: "Lab 1" no Bloco C e "Lab 1" no
Bloco D podem existir juntos (como a "casa 10" em ruas diferentes).

Aqui você faz uma versão em miniatura, **sem Flask, sem banco e sem importar
nada de `app/`**. Cada sala é um dicionário assim:

```python
{"nome": "Lab 1", "bloco": "Bloco C"}
```

## O que fazer
Complete as duas funções em `fita.py`:

1. `ler_medida(texto)` devolve o número (`float`) se o texto for uma medida válida;
   senão devolve `None`.
   - Tire os espaços das pontas e troque a vírgula por ponto ("12,5" vira "12.5").
   - Se o texto não for um número ("abc", ""), devolva `None`.
   - Se o número for 0, negativo ou maior que 100, devolva `None`.
2. `mesma_sala(a, b)` devolve `True` se as duas salas têm o **mesmo nome E o mesmo
   bloco**, sem diferenciar maiúsculas e sem os espaços das pontas; senão `False`.

Os testes em `test_fita.py` já estão prontos. **Não altere os testes.**
Em `fita.py`, **não apague as linhas prontas** (os `def` e os textos entre
aspas triplas). Troque somente a linha `raise NotImplementedError` de cada função.

## Como rodar os testes
```bash
docker compose exec app pytest desafios/issue-014 -v
```
Antes da sua solução, os testes falham (é esperado). Depois, todos devem passar.

## Dicas (use só se travar)
1. `texto.strip().replace(",", ".")` limpa as pontas e troca a vírgula pelo ponto.
2. `float("12.5")` vira o número 12.5, mas `float("abc")` dá **erro** (`ValueError`).
   Para "pegar" o erro sem o programa quebrar:
   ```python
   try:
       numero = float(limpo)
   except ValueError:
       return None
   ```
3. "Maior que 0 e até 100" em Python: `0 < numero <= 100`.
4. Em `mesma_sala`, compare `a["nome"]` com `b["nome"]` **e** `a["bloco"]` com
   `b["bloco"]` (lembra do `strip().lower()` da #13?). As duas comparações precisam
   ser verdadeiras: use `and`.

## Regras
- **Sem IA escrevendo por você** (nem o Codex). Dúvidas: mostre a tentativa ao tutor.
- Escreva sua solução **exclusivamente** em `desafios/issue-014/`.
- Não importe nem altere nada da pasta `app/`.
- **Salve o arquivo** (Ctrl+S) antes de rodar os testes.
- Ao terminar, avise o agente para fazer o commit `learn(issue-014): concluir desafio prático`.
