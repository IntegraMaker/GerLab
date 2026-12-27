// Botões de formatação do editor de observações (Issue #23): só escrevem as marcas
// na caixa de texto. Quem limpa e decide o que vale é o servidor.
(function () {
  var caixa = document.getElementById("observacoes");
  var botoes = document.getElementById("formatacao");
  if (!caixa || !botoes) return;
  botoes.hidden = false;
  document.getElementById("area-previa").hidden = false;

  // Troca o trecho selecionado e deixa selecionado o pedaço [de, ate) do texto novo.
  function trocar(novo, de, ate) {
    var inicio = caixa.selectionStart;
    if (caixa.value.length - (caixa.selectionEnd - inicio) + novo.length > caixa.maxLength) return;
    caixa.focus();
    // insertText mantém o Ctrl+Z funcionando; setRangeText é a reserva.
    if (!document.execCommand("insertText", false, novo)) {
      caixa.setRangeText(novo);
      caixa.dispatchEvent(new Event("input", { bubbles: true }));
    }
    caixa.setSelectionRange(inicio + de, inicio + ate);
  }

  function envolver(abre, texto, fecha) {
    trocar(abre + texto + fecha, abre.length, abre.length + texto.length);
  }

  function lista(tag, texto) {
    var linhas = texto.split("\n").filter(function (linha) { return linha.trim(); });
    if (!linhas.length) linhas = ["item"];
    var abre = "<" + tag + ">\n<li>";
    var meio = linhas.join("</li>\n<li>");
    envolver(abre, meio, "</li>\n</" + tag + ">");
  }

  function link(texto) {
    var endereco = window.prompt("Endereço do link:", "https://");
    if (!endereco || endereco.trim() === "https://") { caixa.focus(); return; }
    endereco = endereco.trim();
    if (!/^https?:\/\//i.test(endereco)) endereco = "https://" + endereco;
    endereco = endereco.replace(/"/g, "%22").replace(/</g, "%3C").replace(/>/g, "%3E");
    envolver('<a href="' + endereco + '">', texto || endereco, "</a>");
  }

  botoes.addEventListener("click", function (evento) {
    var botao = evento.target.closest("button");
    if (!botao) return;
    var marca = botao.dataset.marca;
    var texto = caixa.value.slice(caixa.selectionStart, caixa.selectionEnd);
    if (marca === "a") link(texto);
    else if (marca === "ul" || marca === "ol") lista(marca, texto);
    else envolver("<" + marca + ">", texto || "texto", "</" + marca + ">");
  });
})();
