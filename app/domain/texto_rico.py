"""Texto com formatação simples (SPEC-05 RF-013; Issue #23): negrito, itálico, listas e links.

O texto é guardado em HTML, já limpo pela biblioteca nh3: só passa o que está nas listas
abaixo; <script>, eventos (onclick) e links que não sejam http/https são removidos.
"""
import html
import re

import nh3

TAGS = {"b", "strong", "i", "em", "ul", "ol", "li", "a"}
ATRIBUTOS = {"a": {"href"}}
ESQUEMAS = {"http", "https"}


def _so_links_completos(_tag, atributo, valor):
    """O nh3 aceitaria endereços relativos (/sair, //site); aqui só http:// e https://."""
    if atributo != "href":   # o rel que o próprio nh3 acrescenta em exibir()
        return valor
    return valor if valor.strip().lower().startswith(("http://", "https://")) else None


def _limpar(texto, rel):
    return nh3.clean(texto, tags=TAGS, attributes=ATRIBUTOS, url_schemes=ESQUEMAS,
                     attribute_filter=_so_links_completos, link_rel=rel)


def limpar(texto):
    """Versão segura para guardar no banco."""
    return _limpar(texto, None).strip()


def exibir(texto):
    """HTML seguro para a página. Limpa de novo: observações antigas foram gravadas como
    texto simples, sem passar por limpar()."""
    return _limpar(texto or "", "noopener noreferrer")


def para_editar(texto):
    """O que aparece na caixa de edição: "&" em vez de "&amp;", quando não muda o sentido."""
    return re.sub(r"&amp;(?!#?\w+;)", "&", texto or "")


def sem_formatacao(texto):
    """Só as palavras, sem as marcas (para listas e para o histórico)."""
    separado = re.sub(r"</li>\s*", "\n", exibir(texto))
    return html.unescape(nh3.clean(separado, tags=set())).strip()
