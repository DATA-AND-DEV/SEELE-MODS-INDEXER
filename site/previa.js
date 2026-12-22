// Pictogramas locais. O pacote de um MOD nunca fornece marcação para o site.
const TRACOS = new Map([
  ["seele/estilo", "M4 6h6m4 0h6M4 12h11m4 0h1M4 18h2m4 0h10M10 4h4v4h-4zM15 10h4v4h-4zM6 16h4v4H6z"],
  ["seele/mesa", "M12 2l9 5v10l-9 5-9-5V7zM3 7l9 5 9-5M12 12v10M12 2l-5 7m5-7 5 7"],
  ["seele/multiplayer", "M8 6h8q4 0 5 7l1 4q0 4-5 0l-2-2H9l-2 2q-5 4-5 0l1-4q1-7 5-7M6 11h4m-2-2v4m7-2h.1M18 10h.1"],
]);

export function criarPrevia(mod) {
  const icone = document.createElement("span");
  icone.className = "icone-mod";
  icone.dataset.mod = mod.id;
  icone.setAttribute("aria-hidden", "true");
  const traco = TRACOS.get(mod.id);
  if (traco) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    const linha = document.createElementNS(ns, "path");
    linha.setAttribute("d", traco);
    svg.append(linha);
    icone.append(svg);
  } else {
    icone.textContent = Array.from(mod.titulo)[0] ?? "+";
  }
  return icone;
}
