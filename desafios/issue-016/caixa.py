"""Microdesafio da Issue #16: a etiqueta da caixa de mudança (exclusao_id) e a sala que encolhe.

Escreva sua solução aqui. Troque só as linhas `raise NotImplementedError`.
"""


def para_restaurar(itens, exclusao_id):
    """Nomes dos itens com exatamente este exclusao_id, na ordem da lista.

    Exemplo: itens = [{"nome": "Mouse velho", "exclusao_id": "manha"},
                      {"nome": "PC-01", "exclusao_id": "tarde"},
                      {"nome": "PC-03", "exclusao_id": None}]
             para_restaurar(itens, "tarde") -> ["PC-01"]
             para_restaurar(itens, "noite") -> []
    """
    nomes = []
    for item in itens:
        if item["exclusao_id"] == exclusao_id:
            nomes.append(item["nome"])
    return nomes


def fica_fora(x, y, largura, comprimento):
    """True se a posição (x, y) passa das medidas da sala; na medida exata ainda está dentro.

    Exemplos: fica_fora(10, 6, 5, 5) -> True
              fica_fora(4.75, 0.25, 5, 5) -> False
              fica_fora(5, 5, 5, 5) -> False
    """
    if x < 0 or x > largura or y < 0 or y > comprimento:
        return True
    return False
