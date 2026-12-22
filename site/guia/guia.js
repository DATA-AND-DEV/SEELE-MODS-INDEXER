// Todos os capítulos já estão no HTML. As abas só organizam a leitura.
const artigos = [...document.querySelectorAll(".artigos [data-slug]")];
const modos = [...document.querySelectorAll(".modos [role=tab]")];
const busca = document.querySelector("#buscar-guia");
const resultados = document.querySelector("#resultados");
const lista = document.querySelector("#lista-resultados");
const contagem = document.querySelector("#contagem");
const normalizar = texto => texto.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
const indice = artigos.map(el => ({
  el, rota: el.dataset.mode + "/" + el.dataset.slug, titulo: el.dataset.title,
  texto: normalizar(el.textContent),
  resumo: el.querySelector("p:not(.coordenada)")?.textContent || "",
}));
const ultimos = { guia: "comecar", referencia: "visao" };
const celular = matchMedia("(max-width: 720px)");
let atual;

function ajustarSumarios() {
  for (const sumario of document.querySelectorAll(".sumario")) sumario.open = !celular.matches;
}
ajustarSumarios();
celular.addEventListener("change", ajustarSumarios);

function mostrarPainel() {
  for (const painel of document.querySelectorAll(".documentacao")) {
    painel.hidden = !resultados.hidden || painel.id !== "painel-" + atual.el.dataset.mode;
  }
}

function selecionar(aba, ativa) {
  aba.setAttribute("aria-selected", String(ativa));
  aba.tabIndex = ativa ? 0 : -1;
}

function abrir() {
  const rota = location.hash.slice(1).replace(/^\//, "");
  atual = indice.find(a => a.rota === rota) || indice[0];
  const modo = atual.el.dataset.mode;
  ultimos[modo] = atual.el.dataset.slug;
  modos.forEach(b => selecionar(b, b.id === "modo-" + modo));
  artigos.forEach(a => a.hidden = a !== atual.el);
  for (const aba of document.querySelectorAll(".sumario [role=tab]")) {
    selecionar(aba, aba.hash === "#" + atual.rota);
  }
  document.title = atual.titulo + " · SEELE MODs";
  mostrarPainel();
  const aba = document.querySelector("#painel-" + modo + ' .sumario [aria-selected="true"]');
  const nav = aba.parentElement;
  const b = aba.getBoundingClientRect(), n = nav.getBoundingClientRect();
  if (b.bottom > n.bottom) nav.scrollTop += b.bottom - n.bottom + 6;
  if (b.top < n.top) nav.scrollTop -= n.top - b.top + 6;
}

function ler() {
  atual.el.focus({ preventScroll: true });
  atual.el.scrollIntoView({ block: "start" });
}

function navegar(rota, irAoTexto) {
  busca.value = "";
  resultados.hidden = true;
  if (location.hash !== "#" + rota) history.pushState(null, "", "#" + rota);
  abrir();
  if (irAoTexto) ler();
}

for (const botao of modos) {
  const modo = botao.id.slice(5);
  botao.addEventListener("click", () => navegar(modo + "/" + ultimos[modo], false));
}
for (const link of document.querySelectorAll('.documentacao a[href^="#"]')) {
  link.addEventListener("click", e => {
    if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    const aba = link.getAttribute("role") === "tab";
    navegar(link.hash.slice(1), !aba || (celular.matches && e.detail > 0));
  });
}
window.addEventListener("hashchange", () => {
  if (location.hash === "#conteudo") return;
  busca.value = "";
  resultados.hidden = true;
  abrir();
  if (location.hash) ler();
});

// Nas abas, as setas movem a seleção sem tirar o foco da navegação.
for (const grupo of document.querySelectorAll("[role=tablist]")) {
  grupo.addEventListener("keydown", e => {
    const teclas = ["ArrowRight", "ArrowLeft", "ArrowUp", "ArrowDown", "Home", "End"];
    if (!teclas.includes(e.key)) return;
    const abas = [...grupo.querySelectorAll("[role=tab]")];
    const posicao = abas.indexOf(document.activeElement);
    if (posicao < 0) return;
    e.preventDefault();
    const passo = ["ArrowLeft", "ArrowUp"].includes(e.key) ? -1 : 1;
    const proxima = e.key === "Home" ? 0 : e.key === "End" ? abas.length - 1
      : (posicao + passo + abas.length) % abas.length;
    abas[proxima].click();
    abas[proxima].focus();
  });
}

function pesquisar() {
  const termos = normalizar(busca.value.trim()).split(/\s+/).filter(Boolean);
  resultados.hidden = !termos.length;
  mostrarPainel();
  lista.replaceChildren();
  if (!termos.length) return;
  const achados = indice.filter(a => termos.every(t => a.texto.includes(t)));
  contagem.textContent = !achados.length ? "Nenhum capítulo encontrado. Tente outro termo."
    : achados.length === 1 ? "1 capítulo encontrado." : `${achados.length} capítulos encontrados.`;
  for (const a of achados) {
    const link = document.createElement("a");
    link.href = "#" + a.rota;
    const titulo = document.createElement("strong");
    titulo.textContent = a.titulo;
    const resumo = document.createElement("span");
    resumo.textContent = a.resumo.slice(0, 200);
    link.append(titulo, resumo);
    link.addEventListener("click", e => {
      if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      navegar(a.rota, true);
    });
    lista.append(link);
  }
}

function limpar() {
  busca.value = "";
  pesquisar();
  busca.focus();
}
busca.addEventListener("input", pesquisar);
document.querySelector("#limpar-busca").addEventListener("click", limpar);
document.addEventListener("keydown", e => {
  if (e.key === "Escape" && !resultados.hidden) limpar();
  if (e.key === "ArrowDown" && e.target === busca && !resultados.hidden) {
    e.preventDefault();
    lista.querySelector("a")?.focus();
  }
});

let avisoTimer;
for (const botao of document.querySelectorAll(".copiar")) {
  botao.addEventListener("click", async () => {
    const codigo = botao.closest(".codigo").querySelector("code");
    const status = document.querySelector("#status-copia");
    clearTimeout(avisoTimer);
    try {
      await navigator.clipboard.writeText(codigo.textContent);
      status.textContent = "Código copiado.";
    } catch {
      const range = document.createRange();
      range.selectNodeContents(codigo);
      const selecao = getSelection();
      selecao.removeAllRanges();
      selecao.addRange(range);
      status.textContent = "Selecione Copiar no navegador para copiar o código destacado.";
    }
    avisoTimer = setTimeout(() => status.textContent = "", 5000);
  });
}
abrir();
