// SEELE MODS — ligar os seis.
//
// A ordem é a do «o que o cliente faz» da doc, e o site suporta isso e nada
// além: baixa o catálogo e a assinatura, confere, busca localmente, e baixa
// as revogações com a assinatura delas, que também é conferida antes de a
// lista ser lida. Nenhum passo precisa de mais do que arquivo parado.

"use strict";

import { ORDENS, cruzarRevogacoes, filtrar, listaveis, ordenar } from "./catalogo.js";
import { CONSULTANDO, carregarRevogacoes } from "./revogacoes.js";
import { frase } from "./frases.js";
import { analisar } from "./rotas.js";
import { desenhar, desenharAviso } from "./tela.js";
import { temEd25519, verificar } from "./verificar.js";

const estado = {
  // `catalogo` são os MODs como vieram; `todos` são os mesmos cruzados com
  // as revogações. Dois campos e não um porque as duas consultas são
  // independentes e chegam em qualquer ordem — quem chegar por último
  // recruza com o que o outro já deixou aqui.
  carregamento: "consultando", catalogo: [], todos: [], lista: [], revogacoes: CONSULTANDO,
  tela: "catalogo", id: null, nivel: null, ordem: "recentes", busca: "",
  // A versão escolhida em cada MOD, por id. Um MOD ausente do mapa quer dizer
  // «a mais recente», e não «nenhuma»: é estado de tela, e por isso não entra
  // na rota. Pôr o número no `#/` faria dele contrato de link permanente — uma
  // versão que saísse do catálogo transformaria links guardados por aí em rota
  // morta.
  //
  // Por id, e não uma escolha só: a lista mostra vários MODs ao mesmo tempo, e
  // é o cartão de cada um que carrega o selo daquela versão. Com uma escolha
  // única, ou a 1.0.0 escolhida num MOD carimbava a 1.0.0 do vizinho — outra
  // avaliação, que ninguém escolheu —, ou ela tinha de ser apagada ao sair da
  // ficha, e aí o cartão nunca voltaria a mostrar o que a pessoa escolheu.
  // `Map` e não objeto: as chaves vêm do catálogo, e um objeto tem nomes que
  // já querem dizer outra coisa.
  escolhas: new Map(),
  agora: Math.floor(Date.now() / 1000),
};

const corpo = document.getElementById("corpo");
const aviso = document.getElementById("aviso");
const situacao = aviso.parentElement;
const resumo = document.getElementById("resumo");
const busca = document.getElementById("busca");
const nivel = document.getElementById("nivel");
const ordem = document.getElementById("ordem");
const resultados = document.getElementById("resultados");

for (const valor of ["oficial", "verificado", "com-notas"]) {
  nivel.add(new Option(frase("rotulos", valor), valor));
}
for (const opcao of ORDENS) ordem.add(new Option(opcao.nome, opcao.id));

const acoes = {
  limpar() {
    busca.value = nivel.value = "";
    consultar();
    busca.focus();
  },
  reconsultarRevogacoes() {
    atualizarRevogacoes();
    corpo.focus();
  },
  escolherVersao(versao) {
    estado.escolhas.set(estado.id, versao);
    redesenhar();
  },
};

function consultar() {
  estado.busca = busca.value;
  estado.nivel = nivel.value || null;
  estado.ordem = ordem.value;
  redesenhar();
}

function redesenhar() {
  estado.lista = ordenar(
    filtrar(listaveis(estado.todos), { nivel: estado.nivel, busca: estado.busca }),
    estado.ordem,
  );
  desenhar(resultados, estado, acoes);
  // Um alerta sempre vem antes do conteúdo, inclusive na ordem de tabulação.
  const catalogo = estado.tela === "catalogo";
  const rodape = !catalogo && aviso.dataset.estado === "integro";
  if (rodape && situacao.previousElementSibling !== resultados) resultados.after(situacao);
  if (!rodape && situacao.nextElementSibling !== resumo) resumo.before(situacao);

  const titulo = corpo.querySelector(catalogo ? "#consulta h1" : "#resultados h1")?.textContent || "MODs";
  document.title = titulo + " · SEELE";
  const contagem = resultados.querySelector("#total")?.textContent;
  const versao = resultados.querySelector(".painel h2")?.textContent;
  const leitura = catalogo ? contagem || "" : [titulo, versao].filter(Boolean).join(". ");
  if (resumo.textContent !== leitura) resumo.textContent = leitura;
}

function indisponivel(causa) {
  estado.carregamento = "indisponivel";
  if (aviso.dataset.estado !== "falhou") desenharAviso(aviso, { estado: "falhou", causa });
  redesenhar();
}

async function baixar(nome) {
  const resposta = await fetch(nome, { cache: "no-store" });
  if (!resposta.ok) throw new Error(nome);
  return new Uint8Array(await resposta.arrayBuffer());
}

async function carregar() {
  let catalogoCru;
  let assinaturaCrua;
  let chaveCrua;
  try {
    [catalogoCru, assinaturaCrua, chaveCrua] = await Promise.all([
      baixar("catalogo.json"),
      baixar("catalogo.json.minisig"),
      baixar("chave.pub"),
    ]);
  } catch {
    // A falha que vai acontecer, e ela liga as duas coisas na mesma frase:
    // sem isto, não se entra em servidor com mod.
    indisponivel("sem-resposta");
    return;
  }

  const decodificador = new TextDecoder();

  if (!(await temEd25519())) {
    // Diz que não conferiu, mostra o catálogo, e não finge.
    desenharAviso(aviso, { estado: "sem-conferir", causa: "sem-ed25519" });
  } else {
    const veredito = await verificar(
      catalogoCru,
      decodificador.decode(assinaturaCrua),
      decodificador.decode(chaveCrua),
    );
    desenharAviso(
      aviso,
      veredito.integro
        ? { estado: "integro" }
        : {
            estado: "falhou",
            causa:
              veredito.causa === "assinatura-ilegivel" || veredito.causa === "chave-diferente"
                ? "assinatura-nao-confere"
                : veredito.causa,
          },
    );
    // Não há «tentar assim mesmo» (ADR 0029), e também não há tela em
    // branco: o catálogo é mostrado com o aviso vermelho por cima dele,
    // porque esconder tudo esconderia a informação que explica a falha.
  }

  // Mantemos o aviso da assinatura mesmo se o arquivo também estiver ilegível.
  let catalogo;
  try {
    catalogo = JSON.parse(decodificador.decode(catalogoCru));
    const textos = lista => Array.isArray(lista) && lista.every(item => typeof item === "string");
    if (!Array.isArray(catalogo?.mods) || !catalogo.mods.every(mod =>
      typeof mod?.id === "string" && typeof mod.titulo === "string" && textos(mod.notas ?? []) &&
      Array.isArray(mod.versoes) && mod.versoes.length > 0 &&
      mod.versoes.every(v => typeof v?.versao === "string" && textos(v.arquivos) &&
        textos(v.notas ?? []) && textos(v.alcanca ?? []))
    )) throw new Error();
  } catch {
    return indisponivel("json-ilegivel");
  }
  estado.carregamento = "pronto";
  estado.catalogo = catalogo.mods;
  recruzar();
}

/** Qual consulta de revogações é a atual — ver `atualizarRevogacoes`. */
let consultaDasRevogacoes = 0;

/** O cruzamento é refeito sempre que uma das duas consultas responde. */
function recruzar() {
  // `dados` é `null` fora do estado `integro`, e `cruzarRevogacoes` trata
  // isso como «nenhuma revogação conhecida» — que é o que ele pode fazer.
  // Quem diz que não sabemos é a tela, que lê `estado.revogacoes.estado`.
  estado.todos = cruzarRevogacoes(estado.catalogo, estado.revogacoes.dados);
  redesenhar();
}

/**
 * Consulta as revogações, e é o caminho de volta depois de uma falha.
 *
 * Roda em paralelo com o catálogo e não depois dele: são dois arquivos
 * parados independentes, e um catálogo que não chegou não é motivo para a
 * aba de revogações ficar sem um estado a mostrar.
 */
async function atualizarRevogacoes() {
  // Duas consultas em voo respondem fora de ordem, e quem clica «CONSULTAR
  // DE NOVO» duas vezes põe duas em voo. Sem o contador, a resposta lenta da
  // primeira — a que falhou — chegaria depois da segunda e apagaria o
  // resultado bom: a tela voltaria a recusar uma lista que já conferiu.
  const minha = (consultaDasRevogacoes += 1);
  estado.revogacoes = CONSULTANDO;
  redesenhar();
  const resultado = await carregarRevogacoes(baixar);
  if (minha !== consultaDasRevogacoes) return;
  estado.revogacoes = resultado;
  recruzar();
}

function aoTrocarRota(evento) {
  const rota = analisar(location.hash);
  estado.tela = rota.tela;
  estado.id = rota.id;
  const catalogo = rota.tela === "catalogo";
  document.getElementById("consulta").hidden = !catalogo;
  situacao.querySelector("nav").hidden = !catalogo;
  document.querySelector(".chamada").hidden = !catalogo;
  consultar();
  if (evento) {
    corpo.focus({ preventScroll: true });
    window.scrollTo(0, 0);
  }
}

busca.addEventListener("input", consultar);
nivel.addEventListener("change", consultar);
ordem.addEventListener("change", consultar);
document.querySelector(".pular").addEventListener("click", (evento) => {
  evento.preventDefault();
  corpo.focus();
  corpo.scrollIntoView();
});
window.addEventListener("hashchange", aoTrocarRota);
aoTrocarRota();
carregar();
atualizarRevogacoes();
