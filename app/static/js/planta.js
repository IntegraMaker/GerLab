// Planta da sala (Issue #18). O HTMX busca os detalhes; aqui só evitamos que o
// link do ícone também troque de página (o HTMX não faz isso em links de SVG)
// e marcamos o ícone escolhido. Sem JavaScript, o link comum continua valendo.
(function () {
  var planta = document.getElementById("planta");
  if (!planta || !window.htmx) return;

  planta.addEventListener("click", function (evento) {
    var icone = evento.target.closest("a.equipamento");
    if (!icone) return;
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
})();
