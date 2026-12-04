import { test } from "node:test";
import assert from "node:assert/strict";

import { estaLogado, INDICADOR, PAINEL } from "../menu.js";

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
  return { cookie, conta, createElement: criar, querySelector: (s) => (s === ".proto-header .proto-conta" ? conta : null) };
}

test("logado, o link da conta vira «Meu painel» no get", async () => {
  const { mostrarAConta } = await import("../menu.js");
  const doc = documento("tema=claro; seele_logado=1");
  assert.equal(mostrarAConta(doc), true);
  assert.equal(doc.conta.href, PAINEL);
  assert.ok(doc.conta.classes.has("proto-conta--logada"));
  assert.equal(doc.conta.filhos.at(-1).textContent, "Meu painel");
});

test("sem o indicador, o cabeçalho fica como veio", async () => {
  const { mostrarAConta } = await import("../menu.js");
  const doc = documento("seele_logado=0");
  assert.equal(mostrarAConta(doc), false);
  assert.equal(doc.conta.href, "https://seele.sh/");
  assert.deepEqual(doc.conta.filhos, ["Abrir no navegador"]);
});
