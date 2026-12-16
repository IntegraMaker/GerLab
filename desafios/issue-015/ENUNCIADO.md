# Microdesafio — Issue #15: o segurança que abre a mochila

**Tempo estimado:** ~5 minutos (tentativa inicial de até 10 minutos).

## Contexto
Na Issue #15, o guarda de fotos decide pelo **conteúdo** do arquivo, não pelo nome.
Por dentro, todo arquivo é uma sequência de **bytes** (pedacinhos de dados), e os
formatos de imagem começam sempre com uma "assinatura" fixa, como um carimbo na
primeira página:

| Formato | Os primeiros bytes são |
|---|---|
| PNG | `b"\x89PNG"` |
| JPG | `b"\xff\xd8\xff"` |

(O Pillow faz isso e muito mais; aqui você faz uma versão em miniatura,
**sem Flask, sem Pillow e sem importar nada de `app/`**.)

## O que fazer
Complete as duas funções em `seguranca.py`:

1. `tipo_pelo_conteudo(dados)` recebe os bytes do arquivo e devolve:
   - `"png"` se os dados **começam com** `b"\x89PNG"`;
   - `"jpg"` se os dados **começam com** `b"\xff\xd8\xff"`;
   - `None` em qualquer outro caso (texto, arquivo vazio...).
   Repare: a função **nem recebe o nome do arquivo**. Só o conteúdo decide.
2. `cabe_no_limite(tamanho_bytes, limite_mb)` devolve `True` se o tamanho for
   **menor ou igual** ao limite; senão `False`. Lembre: 1 MB = 1024 × 1024 bytes.

Os testes em `test_seguranca.py` já estão prontos. **Não altere os testes.**
Em `seguranca.py`, **não apague as linhas prontas** (os `def` e os textos entre
aspas triplas). Troque somente a linha `raise NotImplementedError` de cada função.

## Como rodar os testes
```bash
docker compose exec app pytest desafios/issue-015 -v
```
Antes da sua solução, os testes falham (é esperado). Depois, todos devem passar.

## Dicas (use só se travar)
1. Bytes têm o mesmo `startswith` dos textos: `dados.startswith(b"\x89PNG")`
   devolve `True` ou `False`.
2. Use `if` / `elif` / `else` (ou dois `if` com `return` e um `return None` no fim).
3. Para o limite: primeiro calcule `limite_bytes = limite_mb * 1024 * 1024`;
   depois compare com `<=`.

## Regras
- **Sem IA escrevendo por você** (nem o Codex). Dúvidas: mostre a tentativa ao tutor.
- Escreva sua solução **exclusivamente** em `desafios/issue-015/`.
- Não importe nem altere nada da pasta `app/`.
- **Salve o arquivo** (Ctrl+S) antes de rodar os testes.
- Ao terminar, avise o agente para fazer o commit `learn(issue-015): concluir desafio prático`.
