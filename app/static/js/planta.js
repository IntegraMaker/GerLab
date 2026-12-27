// Planta da sala: escolher equipamento (Issue #18), zoom e pan (Issue #19),
// editar o layout (Issue #21).
//
// Ideia central: o viewBox diz que PEDAÇO da sala aparece. Para aproximar,
// mostramos um pedaço menor no mesmo espaço da tela. O zoom nunca muda a
// posição dos equipamentos (em metros); só o modo "Editar layout" muda.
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
    if (tecladoLayout(evento)) { evento.preventDefault(); return; }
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
    if (icone && icone.matches(":focus-visible")) trazerParaVista(icone);
  });

  function trazerParaVista(icone) {
    if (zoom === 1) return;
    var lugar = lugarDe(icone), margem = icone.dataset.lado / 2;
    if (lugar.x - margem < x || lugar.x + margem > x + largura / zoom ||
        lugar.y - margem < y || lugar.y + margem > y + comprimento / zoom) {
      mostrar(zoom, lugar.x - largura / zoom / 2, lugar.y - comprimento / zoom / 2);
    }
  }

  // --- Editar layout (Issue #21) ---------------------------------------------------
  //
  // Aqui o ícone só muda de lugar na tela. Quem decide se pode é o servidor: a resposta
  // traz a posição gravada (#posicao-gravada) e o ícone vai para ela, aceita ou recusada.

  var PASSO_TECLA_M = 0.1;
  var LADO_DESENHO = 45;             // o ícone é desenhado com 45 unidades de lado
  var botaoEditar = document.getElementById("editar-layout");   // não existe para o Estudante
  var aviso = document.getElementById("layout-aviso");
  var editando = false;
  var arrastado = null;              // { icone, dx, dy }: ícone preso ao ponteiro
  var tentouMover = false;           // arrastou um ícone com o modo desligado
  var pendente = null;               // ícone movido pelas setas e ainda não gravado
  var salvando = new Set();          // ids à espera da resposta do servidor

  function lugarDe(icone) {
    var matriz = icone.transform.baseVal.consolidate().matrix;   // e, f = x, y em metros
    return { x: matriz.e, y: matriz.f };
  }

  function desenhar(icone, lugarX, lugarY) {
    icone.setAttribute("transform", "translate(" + lugarX + " " + lugarY + ") scale(" +
                       icone.dataset.lado / LADO_DESENHO + ")");
  }

  // Guarda onde o ícone está gravado, para poder voltar.
  function lembrar(icone) {
    if (icone.dataset.x !== undefined) return;
    var lugar = lugarDe(icone);
    icone.dataset.x = lugar.x;
    icone.dataset.y = lugar.y;
  }

  function voltar(icone) {
    desenhar(icone, icone.dataset.x, icone.dataset.y);
    icone.classList.remove("movendo");
  }

  function avisar(texto) {
    aviso.replaceChildren();
    if (!texto) return;
    var caixa = document.createElement("div");
    caixa.className = "alert alert-warning py-2 mb-3";
    caixa.textContent = texto;
    aviso.append(caixa);
  }

  function gravar(icone) {
    var lugar = lugarDe(icone), id = icone.dataset.id;
    salvando.add(id);
    marcar(icone);
    htmx.ajax("POST", "/equipamentos/" + id + "/posicao", {
      source: icone, target: "#detalhes", swap: "innerHTML",
      values: { x: lugar.x.toFixed(2), y: lugar.y.toFixed(2), sala: planta.dataset.sala }
    }).catch(function () {});   // a falha é tratada em htmx:afterRequest
  }

  function cancelarTeclado(texto) {
    if (!pendente) return;
    voltar(pendente);
    pendente = null;
    avisar(texto);
  }

  // Devolve true se a tecla foi usada para mover um equipamento.
  function tecladoLayout(evento) {
    var icone = editando && evento.target.closest("a.equipamento");
    if (!icone) return false;
    var seta = SETAS[evento.key];
    if (seta) {
      if (salvando.has(icone.dataset.id)) return true;
      if (pendente !== icone) lembrar(icone);
      pendente = icone;
      icone.classList.add("movendo");
      var lugar = lugarDe(icone), meio = icone.dataset.lado / 2;
      desenhar(icone, limitar(lugar.x + seta[0] * PASSO_TECLA_M, meio, largura - meio),
               limitar(lugar.y + seta[1] * PASSO_TECLA_M, meio, comprimento - meio));
      trazerParaVista(icone);
      return true;
    }
    if (pendente !== icone) return false;   // Enter sem mover continua abrindo os detalhes
    if (evento.key === "Enter") { pendente = null; gravar(icone); return true; }
    if (evento.key === "Escape") { cancelarTeclado("Movimento cancelado."); return true; }
    return false;
  }

  if (botaoEditar && window.htmx) {
    botaoEditar.hidden = false;
    botaoEditar.addEventListener("click", function () {
      editando = !editando;
      botaoEditar.setAttribute("aria-pressed", editando);
      botaoEditar.classList.toggle("active", editando);
      area.classList.toggle("editando", editando);
      aviso.classList.toggle("reservado", editando);   // o aviso não empurra a planta
      document.getElementById("layout-dica").hidden = !editando;
      avisar("");
    });
    // Saiu do ícone sem apertar Enter: nada foi gravado, então ele volta.
    planta.addEventListener("focusout", function (evento) {
      if (pendente && document.hasFocus() && evento.target.closest("a.equipamento") === pendente) {
        cancelarTeclado("O equipamento voltou ao lugar: use Enter para gravar o movimento.");
      }
    });
  }

  // A resposta chegou e o painel já foi trocado.
  document.body.addEventListener("htmx:afterRequest", function (evento) {
    var pedido = /^\/equipamentos\/(\d+)\/posicao$/.exec(evento.detail.pathInfo.requestPath);
    if (!pedido) return;
    salvando.delete(pedido[1]);
    var icone = planta.querySelector('a.equipamento[data-id="' + pedido[1] + '"]');
    if (icone && icone.dataset.x !== undefined && icone !== pendente) voltar(icone);
    if ([200, 403, 409, 422].indexOf(evento.detail.xhr.status) < 0) {   // estes já trazem mensagem
      avisar("Não foi possível gravar. Recarregue a página e tente de novo.");
    }
    // Conflito ou acesso negado: a mensagem vai para o alto da página (#avisos).
    var noAlto = evento.detail.xhr.getResponseHeader("HX-Retarget");
    (noAlto ? document.querySelector(noAlto) : aviso).scrollIntoView({ block: "nearest" });
  });

  // O painel sempre diz o que está gravado: o ícone acompanha.
  function acompanharPainel() {
    var gravado = document.getElementById("posicao-gravada");
    var icone = gravado && planta.querySelector('a.equipamento[data-id="' + gravado.dataset.id + '"]');
    // Levado para outra sala (Issue #22): a posição gravada não vale nesta planta.
    if (gravado && gravado.dataset.sala !== planta.dataset.sala) return;
    if (!icone || icone === pendente || (arrastado && arrastado.icone === icone)) return;
    icone.dataset.x = gravado.dataset.x;
    icone.dataset.y = gravado.dataset.y;
    icone.dataset.lado = gravado.dataset.lado;
    if (!salvando.has(icone.dataset.id)) voltar(icone);
  }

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
      var icone = evento.target.closest("a.equipamento");
      // Ampliada, arrastar com o modo desligado move a planta: não é engano.
      tentouMover = Boolean(icone && botaoEditar && !editando && zoom === 1);
      if (icone && editando && !salvando.has(icone.dataset.id)) {
        cancelarTeclado("Movimento cancelado.");
        lembrar(icone);
        // Distância entre o ponteiro e o centro: o ícone não "pula" ao ser pego.
        var ponto = paraMetros(evento.clientX, evento.clientY), lugar = lugarDe(icone);
        arrastado = { icone: icone, dx: lugar.x - ponto.x, dy: lugar.y - ponto.y };
      }
    } else {
      largarSemGravar();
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
      if (arrastado) arrastado.icone.classList.add("movendo");
    }
    dedos.set(evento.pointerId, agora);
    if (arrastado) {
      var ponto = paraMetros(agora.x, agora.y);
      desenhar(arrastado.icone, ponto.x + arrastado.dx, ponto.y + arrastado.dy);
    } else if (zoom > 1) moverPixels(agora.x - antes.x, agora.y - antes.y);
  });

  function largarSemGravar() {
    if (arrastado) voltar(arrastado.icone);
    arrastado = null;
  }

  function soltar(evento) {
    if (!dedos.delete(evento.pointerId)) return;
    if (tentouMover && arrastou && evento.type === "pointerup") {
      avisar("Para mover o equipamento, clique antes em “Editar layout”.");
      aviso.scrollIntoView({ block: "nearest" });
    }
    tentouMover = false;
    if (!arrastado) return;
    if (evento.type === "pointercancel" || !arrastou) { largarSemGravar(); return; }
    var icone = arrastado.icone;
    arrastado = null;
    gravar(icone);
  }
  // Na janela: o botão pode ser solto fora da planta.
  window.addEventListener("pointerup", soltar);
  window.addEventListener("pointercancel", soltar);

  // Dois dedos são sempre a pinça da planta, nunca a rolagem da página.
  // Com um equipamento preso ao dedo, a página também não rola.
  function segurarPinca(evento) {
    var levando = arrastado && evento.type === "touchmove";
    if ((evento.touches.length > 1 || levando) && evento.cancelable) evento.preventDefault();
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
    marcar(icone);
  });

  function marcar(icone) {
    planta.querySelectorAll("[aria-current]").forEach(function (outro) {
      outro.removeAttribute("aria-current");
    });
    icone.setAttribute("aria-current", "true");
  }

  // No celular o painel fica abaixo da planta: leva a tela até ele.
  document.body.addEventListener("htmx:afterSwap", function (evento) {
    if (evento.detail.target.id !== "detalhes") return;
    acompanharPainel();
    // Ao mover, a atenção fica na planta.
    if (!/\/posicao$/.test(evento.detail.pathInfo.requestPath)) {
      evento.detail.target.scrollIntoView({ block: "nearest" });
    }
  });

  mostrar(1, 0, 0);
})();
