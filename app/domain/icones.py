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

# Letra de cada ícone na fonte Bootstrap Icons, para desenhá-lo como texto no SVG
# da planta (Issue #18). Os três últimos são as marcas de status.
CODIGOS = {
    "pc-display": "\uf6a6",
    "pc": "\uf6a8",
    "laptop": "\uf456",
    "tablet": "\uf5ae",
    "display": "\uf302",
    "projector": "\uf6ac",
    "printer": "\uf501",
    "router": "\uf6ec",
    "hdd-network": "\uf40d",
    "server": "\uf52c",
    "keyboard": "\uf451",
    "mouse": "\uf499",
    "webcam": "\uf67d",
    "camera-video": "\uf21f",
    "headphones": "\uf413",
    "mic": "\uf490",
    "speaker": "\uf57e",
    "usb-drive": "\uf6f2",
    "plug": "\uf4f7",
    "thermometer-half": "\uf5cd",
    "check-lg": "\uf633",
    "wrench": "\uf621",
    "x-lg": "\uf659",
}


def icone_valido(nome):
    return nome in ICONES
