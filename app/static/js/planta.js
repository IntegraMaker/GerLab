// Planta da sala: escolher equipamento (Issue #18), zoom e pan (Issue #19).
//
// Ideia central: o viewBox diz que PEDAÇO da sala aparece. Para aproximar,
// mostramos um pedaço menor no mesmo espaço da tela. As posições dos
// equipamentos (em metros) nunca mudam aqui.
(function () {
  var planta = document.getElementById("planta");
  if (!planta) return;

  var PASSO_ZOOM = 1.5;      // botões e teclas + e −
  var PASSO_SETA = 0.15;     // cada seta anda 15% do pedaço visível
  var FOLGA_M = 0.3;         // ampliada, mostra um pouco além da parede (ícones encostados nela)
  var ARRASTO_MIN_PX = 5;    // menos que isso é clique, não arrasto

  var sala = planta.viewBox.baseVal;
  var largura = sala.width, comprimento = sala.height;
  var area = document.getElementById("planta-area");
  var controles = document.getElementById("planta-controles");
  var barra = document.getElementById("planta-zoom");
  var valor = document.getElementById("planta-zoom-valor");
  var ZOOM_MAX = Number(barra.max);   // 8; 1 = sala inteira (decisão da Issue #19)
  var zoom = 1, x = 0, y = 0;   // x, y: canto do pedaço visível, em metros

  // --- Desenhar o pedaço visível --------------------------------------------

  function limitar(valor, minimo, maximo) {
    return Math.min(Math.max(valor, minimo), maximo);
  }

  function mostrar(novoZoom, novoX, novoY) {
    zoom = limitar(novoZoom, 1, ZOOM_MAX);
    if (zoom < 1.001) {
      zoom = 1; x = 0; y = 0;   // sala inteira: sempre encaixada
    } else {
      x = limitar(novoX, -FOLGA_M, largura - largura / zoom + FOLGA_M);
      y = limitar(novoY, -FOLGA_M, comprimento - comprimento / zoom + FOLGA_M);
    }
    planta.setAttribute("viewBox", [x, y, largura / zoom, comprimento / zoom].join(" "));
    area.classList.toggle("ampliada", zoom > 1);
    // A barra e o número acompanham o zoom, venha ele dos botões, da roda ou dos dedos.
    var texto = (Math.round(zoom * 10) / 10).toLocaleString("pt-BR");
    barra.value = zoom;
    barra.setAttribute("aria-valuetext", texto + (texto === "1" ? " vez" : " vezes"));
    valor.textContent = texto + "×";
    controles.querySelectorAll("button").forEach(function (botao) {
      var noLimite = botao.dataset.zoom === "mais" ? zoom >= ZOOM_MAX : zoom === 1;
      // aria-disabled (e não disabled) para o botão não perder o foco do teclado.
      botao.setAttribute("aria-disabled", noLimite);
    });
  }

  function centro() {
    return { x: x + largura / zoom / 2, y: y + comprimento / zoom / 2 };
  }

  // Aproxima ou afasta mantendo parado na tela o ponto da sala indicado (em metros).
  function aplicarZoom(fator, ponto) {
    var novo = limitar(zoom * fator, 1, ZOOM_MAX);
    var proporcao = zoom / novo;
    mostrar(novo, ponto.x - (ponto.x - x) * proporcao, ponto.y - (ponto.y - y) * proporcao);
  }

  // Ponto da tela (pixels) → ponto da sala (metros).
  function paraMetros(telaX, telaY) {
    return new DOMPoint(telaX, telaY).matrixTransform(planta.getScreenCTM().inverse());
  }

  function moverPixels(dx, dy) {
    var pixelsPorMetro = planta.getScreenCTM().a;
    mostrar(zoom, x - dx / pixelsPorMetro, y - dy / pixelsPorMetro);
  }

  // --- Botões e barra de zoom ----------------------------------------------------

  controles.hidden = false;   // sem JavaScript eles não funcionariam, por isso nascem escondidos
  controles.addEventListener("click", function (evento) {
    var botao = evento.target.closest("button");
    if (!botao) return;
    if (botao.dataset.zoom === "mais") aplicarZoom(PASSO_ZOOM, centro());
    else if (botao.dataset.zoom === "menos") aplicarZoom(1 / PASSO_ZOOM, centro());
    else mostrar(1, 0, 0);
  });
  barra.addEventListener("input", function () {
    aplicarZoom(Number(barra.value) / zoom, centro());
  });

  // --- Teclado: só com o foco na planta ou nos botões dela ----------------------

  var SETAS = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };

  function teclado(evento) {
    if (evento.ctrlKey || evento.altKey || evento.metaKey) return;   // ex.: Ctrl + é do navegador
    var seta = SETAS[evento.key];
    if (seta && evento.target === barra) return;   // na barra, a seta muda o zoom
    if (evento.key === "+" || evento.key === "=") aplicarZoom(PASSO_ZOOM, centro());
    else if (evento.key === "-") aplicarZoom(1 / PASSO_ZOOM, centro());
    else if (seta && zoom > 1) {
      mostrar(zoom, x + seta[0] * PASSO_SETA * largura / zoom,
              y + seta[1] * PASSO_SETA * comprimento / zoom);
    } else return;   // com a sala inteira na tela, a seta continua rolando a página
    evento.preventDefault();
  }
  planta.addEventListener("keydown", teclado);
  controles.addEventListener("keydown", teclado);

  // Tab chegou a um ícone fora do pedaço visível: traz o ícone para o centro.
  planta.addEventListener("focusin", function (evento) {
    var icone = evento.target.closest("a.equipamento");
    if (!icone || zoom === 1 || !icone.matches(":focus-visible")) return;
    var lugar = icone.transform.baseVal.consolidate().matrix;   // e, f = pos_x, pos_y em metros
    var margem = 0.25;
    if (lugar.e - margem < x || lugar.e + margem > x + largura / zoom ||
        lugar.f - margem < y || lugar.f + margem > y + comprimento / zoom) {
      mostrar(zoom, lugar.e - largura / zoom / 2, lugar.f - comprimento / zoom / 2);
    }
  });

  // --- Roda do mouse: só com Ctrl; sozinha, rola a página -------------------------

  planta.addEventListener("wheel", function (evento) {
    if (!evento.ctrlKey) return;
    evento.preventDefault();
    var pixels = evento.deltaMode === 0 ? evento.deltaY : evento.deltaY * 33;   // linhas → pixels
    aplicarZoom(Math.exp(-limitar(pixels, -200, 200) * 0.002),
                paraMetros(evento.clientX, evento.clientY));
  }, { passive: false });

  // --- Arrastar (mouse ou um dedo) e pinça (dois dedos) ------------------------------

  var dedos = new Map();   // ponteiros encostados: id → última posição na tela
  var inicio = null, arrastou = false;

  function meioEDistancia() {
    var p = Array.from(dedos.values());
    return { x: (p[0].x + p[1].x) / 2, y: (p[0].y + p[1].y) / 2,
             distancia: Math.hypot(p[0].x - p[1].x, p[0].y - p[1].y) };
  }

  planta.addEventListener("pointerdown", function (evento) {
    if (evento.pointerType === "mouse" && evento.button !== 0) return;
    if (dedos.size >= 2) return;
    dedos.set(evento.pointerId, { x: evento.clientX, y: evento.clientY });
    if (dedos.size === 1) {
      inicio = { x: evento.clientX, y: evento.clientY };
      arrastou = false;
    } else {
      arrastou = true;   // pinça nunca conta como clique
    }
  });

  planta.addEventListener("pointermove", function (evento) {
    var antes = dedos.get(evento.pointerId);
    if (!antes) return;
    var agora = { x: evento.clientX, y: evento.clientY };

    if (dedos.size === 2) {
      var velho = meioEDistancia();
      dedos.set(evento.pointerId, agora);
      var novo = meioEDistancia();
      if (velho.distancia > 0 && novo.distancia > 0) {
        aplicarZoom(novo.distancia / velho.distancia, paraMetros(velho.x, velho.y));
      }
      if (zoom > 1) moverPixels(novo.x - velho.x, novo.y - velho.y);
      return;
    }

    if (!arrastou) {
      if (Math.hypot(agora.x - inicio.x, agora.y - inicio.y) < ARRASTO_MIN_PX) return;
      arrastou = true;
      planta.setPointerCapture(evento.pointerId);   // continua mesmo se sair da planta
    }
    dedos.set(evento.pointerId, agora);
    if (zoom > 1) moverPixels(agora.x - antes.x, agora.y - antes.y);
  });

  function soltar(evento) { dedos.delete(evento.pointerId); }
  // Na janela: o botão pode ser solto fora da planta.
  window.addEventListener("pointerup", soltar);
  window.addEventListener("pointercancel", soltar);

  // Dois dedos são sempre a pinça da planta, nunca a rolagem da página.
  function segurarPinca(evento) {
    if (evento.touches.length > 1 && evento.cancelable) evento.preventDefault();
  }
  planta.addEventListener("touchstart", segurarPinca, { passive: false });
  planta.addEventListener("touchmove", segurarPinca, { passive: false });
  planta.addEventListener("dragstart", function (evento) { evento.preventDefault(); });

  // --- Escolher um equipamento -----------------------------------------------------------

  // O fim de um arrasto não é um clique: barra antes de chegar ao HTMX.
  // (detail 0 = clique vindo do Enter, que sempre vale.)
  planta.addEventListener("click", function (evento) {
    if (arrastou && evento.detail !== 0) {
      evento.preventDefault();
      evento.stopImmediatePropagation();
    }
  }, true);

  // O HTMX busca os detalhes; aqui só evitamos que o link do ícone também troque
  // de página (o HTMX não faz isso em links de SVG) e marcamos o escolhido.
  planta.addEventListener("click", function (evento) {
    var icone = evento.target.closest("a.equipamento");
    if (!icone || !window.htmx) return;
    evento.preventDefault();
    planta.querySelectorAll("[aria-current]").forEach(function (outro) {
      outro.removeAttribute("aria-current");
    });
    icone.setAttribute("aria-current", "true");
  });

  // No celular o painel fica abaixo da planta: leva a tela até ele.
  document.body.addEventListener("htmx:afterSwap", function (evento) {
    if (evento.detail.target.id === "detalhes") {
      evento.detail.target.scrollIntoView({ block: "nearest" });
    }
  });

  mostrar(1, 0, 0);
})();
