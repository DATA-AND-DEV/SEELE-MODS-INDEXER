import { test } from "node:test";
import assert from "node:assert/strict";

import { ativarMenu, estaLogado, INDICADOR, PAINEL } from "../menu.js";

test("o indicador é o mesmo cookie que o get.seele.sh escreve", () => {
  assert.equal(INDICADOR, "seele_logado");
  assert.equal(PAINEL, "https://get.seele.sh/painel/");
});

test("só o valor exato «1» conta como logado", () => {
  assert.equal(estaLogado("seele_logado=1"), true);
  assert.equal(estaLogado("a=b; seele_logado=1; c=d"), true);
  assert.equal(estaLogado("seele_logado=0"), false);
  assert.equal(estaLogado("seele_logado=11"), false);
  assert.equal(estaLogado("seele_logado="), false);
  assert.equal(estaLogado("xseele_logado=1"), false);
  assert.equal(estaLogado("seele_logado_velho=1"), false);
  assert.equal(estaLogado(""), false);
  assert.equal(estaLogado(undefined), false);
});

// Um documento mínimo, só com o que `mostrarAConta` usa.
function documento(cookie) {
  const criar = (tag) => ({
    tag, className: "", textContent: "", atributos: {}, filhos: [],
    setAttribute(n, v) { this.atributos[n] = v; },
  });
  const conta = {
    href: "https://seele.sh/", atributos: {}, filhos: ["Abrir no navegador"], classes: new Set(["proto-conta"]),
    classList: { add(c) { conta.classes.add(c); } },
    setAttribute(n, v) { this.atributos[n] = v; },
    replaceChildren() { this.filhos = []; },
    append(...f) { this.filhos.push(...f); },
  };
  return { cookie, conta, createElement: criar, querySelector: (s) => (s === ".rodape .proto-conta" ? conta : null) };
}

test("logado, o link da conta vira «Meu painel» no get", async () => {
  const { mostrarAConta } = await import("../menu.js");
  const doc = documento("tema=claro; seele_logado=1");
  assert.equal(mostrarAConta(doc), true);
  assert.equal(doc.conta.href, PAINEL);
  assert.ok(doc.conta.classes.has("proto-conta--logada"));
  assert.equal(doc.conta.filhos.at(-1).textContent, "Meu painel");
});

test("sem o indicador, o rodapé fica como veio", async () => {
  const { mostrarAConta } = await import("../menu.js");
  const doc = documento("seele_logado=0");
  assert.equal(mostrarAConta(doc), false);
  assert.equal(doc.conta.href, "https://seele.sh/");
  assert.deepEqual(doc.conta.filhos, ["Abrir no navegador"]);
});

test("o menu móvel fecha ao navegar e devolve o foco ao botão com Escape", () => {
  const botao = new EventTarget();
  const links = new EventTarget();
  const doc = new EventTarget();
  doc.getElementById = id => ({ "abrir-menu": botao, "links-principais": links })[id];
  botao.disabled = true;
  botao.getAttribute = nome => botao[nome];
  botao.setAttribute = (nome, valor) => { botao[nome] = valor; };
  botao.focus = () => { doc.activeElement = botao; };

  ativarMenu(doc);
  assert.equal(botao.disabled, false);
  botao.dispatchEvent(new Event("click"));
  assert.equal(botao["aria-expanded"], "true");
  links.dispatchEvent(new Event("click"));
  assert.equal(botao["aria-expanded"], "false");

  botao.dispatchEvent(new Event("click"));
  doc.dispatchEvent(Object.assign(new Event("keydown"), { key: "Escape" }));
  assert.equal(botao["aria-expanded"], "false");
  assert.equal(doc.activeElement, botao);
});
