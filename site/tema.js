// O documento lê a preferência deste domínio antes de carregar as folhas de estilo.
(() => {
  const chave = "seele-tema";
  const raiz = document.documentElement;
  raiz.dataset.tema = "claro";
  try {
    if (localStorage.getItem(chave) === "escuro") raiz.dataset.tema = "escuro";
  } catch {
    // Armazenamento desativado. O controle ainda funciona nesta página.
  }

  document.addEventListener("DOMContentLoaded", () => {
    const botao = document.querySelector("#tema");
    function rotular() {
      const claro = raiz.dataset.tema === "claro";
      botao.textContent = claro ? "☾ Escuro" : "☼ Claro";
      botao.setAttribute("aria-label", claro ? "Usar tema escuro" : "Usar tema claro");
    }
    rotular();
    botao.disabled = false;
    botao.addEventListener("click", () => {
      raiz.dataset.tema = raiz.dataset.tema === "claro" ? "escuro" : "claro";
      rotular();
      try {
        localStorage.setItem(chave, raiz.dataset.tema);
      } catch {
        // Não há persistência, mas a mudança já foi aplicada.
      }
    });
  });
})();
