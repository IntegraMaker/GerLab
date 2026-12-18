"""Microdesafio da Issue #14: a fita métrica (medidas) e o endereço da sala (bloco + nome).

Escreva sua solução aqui. Troque só as linhas `raise NotImplementedError`.
"""


def ler_medida(texto):
    """Número (float) se o texto for uma medida maior que 0 e até 100; senão None.

    Aceita vírgula ou ponto e ignora espaços nas pontas.
    Exemplos: ler_medida("12,5") -> 12.5;   ler_medida(" 100 ") -> 100.0;
              ler_medida("abc") -> None;    ler_medida("0") -> None;
              ler_medida("100,01") -> None.
    """
    if not isinstance(texto, str):
        return None

    texto = texto.strip()
    if not texto:
        return None

    # Substituir vírgula por ponto para lidar com separadores decimais
    texto = texto.replace(',', '.')

    try:
        valor = float(texto)
        if 0 < valor <= 100:
            return valor
    except ValueError:
        pass

    return None


def mesma_sala(a, b):
    """True se as salas têm o mesmo nome E o mesmo bloco (sem maiúsculas/espaços nas pontas).

    Cada sala é um dicionário: {"nome": "Lab 1", "bloco": "Bloco C"}.
    Exemplos: mesma_sala({"nome": "Lab 1", "bloco": "Bloco C"},
                         {"nome": " lab 1", "bloco": "bloco c "}) -> True;
              mesma_sala({"nome": "Lab 1", "bloco": "Bloco C"},
                         {"nome": "Lab 1", "bloco": "Bloco D"}) -> False.
    """
    if not isinstance(a, dict) or not isinstance(b, dict):
        return False

    nome_a = a.get("nome", "").strip().lower()
    bloco_a = a.get("bloco", "").strip().lower()
    nome_b = b.get("nome", "").strip().lower()
    bloco_b = b.get("bloco", "").strip().lower()

    return nome_a == nome_b and bloco_a == bloco_b
