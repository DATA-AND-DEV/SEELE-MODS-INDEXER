import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";
import { analisar } from "../rotas.js";
import { filtrar, listaveis } from "../catalogo.js";

const ler = nome => readFileSync(new URL("../" + nome, import.meta.url), "utf8");

test("os endereços antigos e as fichas fora da lista ainda abrem", () => {
  for (const tela of ["catalogo", "publicar", "revogacoes"]) {
    assert.deepEqual(analisar("#/" + tela), { tela, id: null });
  }
  for (const nome of ["mesa", "estilo", "multiplayer", "perfis"]) {
    const id = "seele/" + nome;
    assert.deepEqual(analisar("#/mod/" + id), { tela: "mod", id });
  }
  assert.equal(analisar("#/").tela, "catalogo");
});

test("a busca local inclui repositório e autor, sem revelar itens fora da lista", () => {
  const mesa = { id: "seele/mesa", autor: "Estúdio", repo: "https://exemplo.org/projeto" };
  const perfis = { ...mesa, id: "seele/perfis", fora_da_lista: true };
  const visiveis = listaveis([mesa, perfis]);
  for (const busca of ["seele", "estudio", "projeto"]) {
    assert.deepEqual(filtrar(visiveis, { busca }), [mesa]);
  }
  assert.deepEqual(filtrar(visiveis, { busca: "perfis" }), []);
});

test("a entrada do catálogo oferece as rotas e o guia sem simular integridade", () => {
  const pagina = ler("index.html");
  for (const destino of ["#/catalogo", "#/publicar", "#/revogacoes", "https://docs.seele.sh/vinland/"]) {
    assert.ok(pagina.includes('href="' + destino + '"'), destino);
  }
  assert.match(pagina, /id="aviso"[^>]*role="status"/);
  assert.doesNotMatch(pagina, /Catálogo íntegro|[Pp]révia local|[Dd]ados locais|Comparar com os sites/);
  assert.ok(pagina.indexOf('src="tema.js"') > 0);
  assert.ok(pagina.indexOf('src="tema.js"') < pagina.indexOf('rel="stylesheet"'));
});

function tema(valor, bloquear = false) {
  const raiz = { dataset: {} };
  const botao = { setAttribute(nome, texto) { this[nome] = texto; },
    addEventListener(nome, acao) { this[nome] = acao; } };
  let iniciar;
  const doc = { documentElement: raiz, querySelector: () => botao,
    addEventListener(evento, acao) { if (evento === "DOMContentLoaded") iniciar = acao; } };
  const localStorage = {
    getItem() { if (bloquear) throw Error(); return valor; },
    setItem(_, novo) { if (bloquear) throw Error(); valor = novo; },
  };
  vm.runInNewContext(ler("tema.js"), {document: doc, localStorage});
  const inicial = raiz.dataset.tema;
  iniciar();
  return { inicial, botao, raiz, ler: () => valor };
}

test("tema claro inicial, preferência antes do corpo e botão que anuncia o destino", () => {
  for (const valor of [null, "", "outro", "claro"]) assert.equal(tema(valor).inicial, "claro");
  assert.equal(tema("escuro").inicial, "escuro");
  const { inicial, raiz, botao, ler } = tema("claro");
  assert.equal(inicial, "claro");
  assert.match(botao["aria-label"], /escuro/i);
  botao.click();
  assert.equal(raiz.dataset.tema, "escuro");
  assert.equal(ler(), "escuro");
  assert.match(botao["aria-label"], /claro/i);
});

test("armazenamento bloqueado ainda permite alternar o tema do documento", () => {
  const { inicial, raiz, botao } = tema(null, true);
  assert.equal(inicial, "claro");
  botao.click();
  assert.equal(raiz.dataset.tema, "escuro");
});
