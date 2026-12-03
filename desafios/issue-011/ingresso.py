"""Microdesafio da Issue #11: pulseiras (sessões) e ingressos (links de uso único).

Escreva sua solução aqui. Troque só as linhas `raise NotImplementedError`.
"""


def pulseira_vale(versao_pulseira, versao_banco):
    """True se o número da pulseira (cookie) é igual ao do banco; senão False.
    Exemplos: pulseira_vale(2, 2) -> True; pulseira_vale(1, 2) -> False.
    """
    if versao_pulseira == versao_banco:
            return True
    else:
        return False


def versao_depois(link_usado, versao_banco):
    """Versão guardada no banco depois de tentar trocar a senha com o link.

    Link já usado (True): nada muda, devolve versao_banco.
    Link novo (False): a senha é trocada, devolve versao_banco + 1.
    Exemplos: versao_depois(False, 1) -> 2; versao_depois(True, 2) -> 2.
    """
    if link_usado:
        return versao_banco
    else:
        return versao_banco + 1
    
