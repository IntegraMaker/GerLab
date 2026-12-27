// Clique duplo em "Salvar" ou "Excluir" mandava o formulário duas vezes: cadastrava
// repetido, ou dava 404 na segunda exclusão. Aqui, só o primeiro envio vale.
(function () {
  var ESPERA_MS = 10000;   // se a resposta não vier, libera para tentar de novo
  var enviados = new Map();   // formulário → momento do envio

  document.addEventListener("submit", function (evento) {
    var formulario = evento.target;
    // Buscas (GET) podem repetir; os do HTMX já cancelaram o envio normal.
    if (formulario.method !== "post" || evento.defaultPrevented) return;
    if (Date.now() - (enviados.get(formulario) || -Infinity) < ESPERA_MS) {
      evento.preventDefault();
      return;
    }
    enviados.set(formulario, Date.now());
  });

  // Botão "voltar" do navegador: a página reaparece como estava, pronta para novo envio.
  window.addEventListener("pageshow", function () { enviados.clear(); });
})();
