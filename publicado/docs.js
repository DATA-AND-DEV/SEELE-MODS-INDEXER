const campo = document.querySelector("#docs-busca");
const resultados = document.querySelector("#busca-resultados");
const lista = resultados?.querySelector("ul");
const status = document.querySelector("#busca-status");
const limpar = document.querySelector("#limpar-busca");
const raiz = new URL("./", import.meta.url);
const normalizar = texto => texto.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
let indice;

async function pesquisar() {
  const consulta = campo.value;
  const termos = normalizar(consulta.trim()).split(/\s+/).filter(Boolean);
  resultados.hidden = true;
  limpar.hidden = !consulta;
  lista.replaceChildren();
  status.textContent = "";
  if (!termos.length) return;

  // Evita carregar a íntegra da biblioteca para quem só quer ler uma página.
  if (!indice) {
    try {
      const modulo = await import("./busca-indice.js");
      indice = modulo.default.map(item => ({
        ...item,
        nome: normalizar(item.titulo),
        busca: normalizar(item.titulo + " " + item.texto),
      }));
    } catch {
      if (campo.value === consulta) status.textContent = "Não foi possível carregar a busca. Consulte os guias por assunto.";
      return;
    }
    if (campo.value !== consulta) return;
    lista.replaceChildren();
  }
  const relevancia = item => termos.filter(termo => item.nome.includes(termo)).length;
  const encontrados = indice.filter(item => termos.every(termo => item.busca.includes(termo)))
    .sort((a, b) => relevancia(b) - relevancia(a));
  const total = encontrados.length;
  status.textContent = total ? (total === 1 ? "1 resultado" : `${total} resultados`)
    : "Nenhum guia encontrado. Tente outra palavra.";
  for (const item of encontrados) {
    const li = document.createElement("li");
    const link = document.createElement("a");
    link.href = new URL(item.url, raiz).href;
    link.textContent = item.titulo;
    const estado = document.createElement("small");
    estado.textContent = item.estado;
    link.append(estado);
    li.append(link);
    lista.append(li);
  }
  resultados.hidden = !total;
}

function limparBusca() {
  campo.value = "";
  pesquisar();
  campo.focus();
}

if (campo) {
  campo.addEventListener("input", pesquisar);
  limpar.addEventListener("click", limparBusca);
  document.addEventListener("keydown", evento => {
    if (evento.ctrlKey || evento.metaKey || evento.altKey) return;
    const ativo = document.activeElement;
    if (evento.key === "/" && !ativo.matches("input, textarea, select, [contenteditable]")) {
      evento.preventDefault();
      campo.focus();
    } else if (evento.key === "Escape" && (ativo === campo || ativo === limpar || lista.contains(ativo))) {
      evento.preventDefault();
      limparBusca();
    } else if (evento.key === "ArrowDown" && ativo === campo && !resultados.hidden) {
      evento.preventDefault();
      lista.querySelector("a")?.focus();
    } else if (evento.key === "ArrowDown" && lista.contains(ativo)) {
      evento.preventDefault();
      ativo.parentElement.nextElementSibling?.querySelector("a")?.focus();
    } else if (evento.key === "ArrowUp" && lista.contains(ativo)) {
      evento.preventDefault();
      (ativo.parentElement.previousElementSibling?.querySelector("a") || campo).focus();
    }
  });
  window.addEventListener("pageshow", () => { if (campo.value) pesquisar(); });
}

// Inclusive ao seguir um endereço antigo para uma seção que agora é expansível.
function revelar(hash) {
  const alvo = document.getElementById(hash.slice(1));
  const grupo = alvo?.closest("details");
  if (!grupo) return;
  grupo.open = true;
  const foco = alvo === grupo ? grupo.querySelector("summary") : alvo;
  foco.focus({ preventScroll: true });
  foco.scrollIntoView({ block: "start" });
}
if (location.hash) revelar(location.hash);
window.addEventListener("hashchange", () => revelar(location.hash));
for (const link of document.querySelectorAll('a[href^="#"]')) {
  link.addEventListener("click", evento => {
    if (!evento.metaKey && !evento.ctrlKey && !evento.shiftKey && !evento.altKey && link.hash === location.hash) {
      revelar(link.hash);
    }
  });
}

for (const botao of document.querySelectorAll(".copiar")) {
  botao.addEventListener("click", async () => {
    const codigo = botao.closest(".codigo")?.querySelector("code");
    if (!codigo) return;
    try {
      await navigator.clipboard.writeText(codigo.textContent);
      botao.textContent = "Copiado";
    } catch {
      botao.textContent = "Selecione o código para copiar";
    }
  });
}
