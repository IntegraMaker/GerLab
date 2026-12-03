"""Biblioteca de ícones das categorias (SPEC-03 RF-028; decisão da Issue #13).

Lista curta de Bootstrap Icons de laboratório. O valor guardado no banco é o
nome do ícone sem o prefixo "bi-" (ex.: "pc-display" vira a classe "bi bi-pc-display").
Todos existem em app/static/vendor/bootstrap-icons.
"""

ICONES = {
    "pc-display": "Computador",
    "pc": "Gabinete",
    "laptop": "Notebook",
    "tablet": "Tablet",
    "display": "Monitor",
    "projector": "Projetor",
    "printer": "Impressora",
    "router": "Roteador",
    "hdd-network": "Switch / rede",
    "server": "Servidor",
    "keyboard": "Teclado",
    "mouse": "Mouse",
    "webcam": "Webcam",
    "camera-video": "Câmera",
    "headphones": "Fone de ouvido",
    "mic": "Microfone",
    "speaker": "Caixa de som",
    "usb-drive": "Pendrive / USB",
    "plug": "Tomada / energia",
    "thermometer-half": "Ar-condicionado / sensor",
}


def icone_valido(nome):
    return nome in ICONES
