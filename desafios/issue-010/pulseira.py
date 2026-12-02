"""Microdesafio da Issue #10: a portaria do evento.

Não apague as linhas prontas. Troque somente cada `raise NotImplementedError`.
"""


def pode_pedir_outra(segundos):
    """Devolve True se a pessoa pode pedir outra pulseira."""
    """segundos: quantos segundos faz desde a última (None = nunca pediu)."""
    
    if segundos == None:
        return True
    elif segundos >= 60:
        return True
    else:
        return False

    

def situacao(usada, horas):
    """Devolve "INVALIDA", "VENCIDA" ou "VALIDA"."""
    """usada: True se já foi usada. horas: há quantas horas foi criada."""
    if usada == True:
        return "INVALIDA"
    elif horas >= 24:
        return "VENCIDA"
    else:
        return "VALIDA"


