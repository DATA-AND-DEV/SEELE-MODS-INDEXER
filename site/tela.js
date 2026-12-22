// Dados do catálogo entram no DOM como texto, nunca como marcação.

"use strict";

import {
  compararVersoesRecentes,
  acaoDeInstalar,
  avaliacaoDaVersao,
  versaoEscolhida,
} from "./catalogo.js";
import { criarPrevia } from "./previa.js";
import { frase } from "./frases.js";
import { foiConferida, paraTela } from "./revogacoes.js";

import { paraHash } from "./rotas.js";

/**
 * A versão que a pessoa escolheu NESTE MOD, ou `null`.
 *
 * As escolhas ficam por id porque a lista mostra vários MODs ao mesmo tempo:
 * uma escolha só, guardada solta, ou vazaria de um MOD para o outro — a 1.0.0
 * que alguém escolheu aqui carimbando a 1.0.0 de lá, que é outra avaliação —
 * ou teria de ser apagada ao sair da ficha, e então o cartão nunca teria o que
 * mostrar além da mais recente.
 */
function escolhaDe(estado, id) {
  return estado.escolhas?.get(id) ?? null;
}

function elemento(etiqueta, classe, texto) {
  const no = document.createElement(etiqueta);
  if (classe) no.className = classe;
  if (texto !== undefined) no.textContent = texto;
  return no;
}

/**
 * Há quanto tempo, em texto curto.
 *
 * O `Math.max(0, …)` é cinto e suspensório, não a única defesa: hoje o
 * ramo `segundos < 3600` já devolve "agora" para qualquer valor negativo,
 * então o clamp não muda a saída de nenhum caso atual. Ele garante o
 * invariante localmente — sem depender da ordem dos ramos abaixo — para
 * que, se um dia alguém inserir um ramo antes deste, a proteção contra um
 * relógio local atrasado (que produziria `agora - publicado_em` negativo)
 * continue de pé, e não dependa de ninguém lembrar por quê.
 */
export function textoDaIdade(publicado_em, agora) {
  const segundos = Math.max(0, agora - publicado_em);
  if (segundos < 3600) return "agora";
  if (segundos < 86400) return `há ${Math.floor(segundos / 3600)} h`;
  const dias = Math.floor(segundos / 86400);
  if (dias < 365) return `há ${dias} d`;
  return `há ${Math.floor(dias / 365)} a`;
}

/**
 * A ficha técnica de uma versão.
 *
 * O hash e o commit saem **inteiros**: o primeiro é o número que uma pessoa
 * compara a olho com o que o app mostra, e o segundo abreviado colide.
 *
 * Nível e commit saem de `avaliacaoDaVersao` e não do MOD: esta ficha fala de
 * UMA versão, e todas as linhas dela têm de falar da mesma. Com o nível do MOD
 * aqui, escolher a versão antiga trocava o hash e os arquivos e deixava o
 * veredito da versão nova no lugar — a ficha afirmando sobre estes bytes uma
 * revisão que foi feita em outros.
 *
 * Não há estrelas nem downloads. Não os medimos — e o índice não coleta
 * nada, que é metade do argumento de ele ser arquivo parado.
 */
export function linhasDaFicha(mod, versao) {
  const avaliacao = avaliacaoDaVersao(mod, versao);
  return [
    { rotulo: "VERSÃO", valor: versao.versao },
    { rotulo: "API", valor: String(versao.api) },
    { rotulo: "ARQUIVOS", valor: String(versao.arquivos.length) },
    { rotulo: "NÍVEL", valor: frase("niveis", avaliacao.nivel) },
    { rotulo: "HASH DO CONTEÚDO", valor: versao.hash, mono: true },
    { rotulo: "COMMIT AVALIADO", valor: avaliacao.commit, mono: true },
  ];
}

/**
 * O que muda para quem usa um MOD que o próprio SEELE passa a substituir, dito
 * no painel da ficha. `null` para os outros: o MOD continua no catálogo.
 */
export function avisoDeMudanca(id) {
  return id === "seele/mesa"
    ? "A partir do SEELE 2.1.0 para computador, a mesa de RPG passa a ser o Vinland. " +
      "Se você já instalou a Mesa, pode continuar usando e recebendo atualizações."
    : null;
}

/**
 * A frase do selo de descontinuação, ou `null` se o MOD segue vivo.
 *
 * «Descontinuado: agora faz parte do SEELE 0.19». O motivo vem de lista
 * fechada e tem frase em `frases.js`; o produto é o que o catálogo assinado
 * diz. Não é aviso de revogação: o MOD continua instalável para quem está num
 * servidor da versão anterior, e a tela não o pinta como retirado.
 */
export function textoDaDescontinuacao(mod) {
  const d = mod?.descontinuado;
  if (!d) return null;
  return `Descontinuado: ${frase("descontinuacoes", d.motivo)} ${d.produto}`.trim();
}

function selo(nivel) {
  const no = elemento("span", "selo", frase("rotulos", nivel));
  no.dataset.nivel = nivel;
  return no;
}

/**
 * O que o cartão da lista diz: número, idade e selo — todos da MESMA versão.
 *
 * A versão é a escolhida, e não a mais recente. Enquanto a escolha morria ao
 * sair da ficha, as duas coincidiam sempre, e por isso o cartão podia ler o
 * MOD sem que nada caísse: o número vinha de `versaoMaisRecente(mod)` e o selo
 * do veredito do MOD. São duas contas diferentes sobre coisas diferentes, e um
 * cartão que anuncia «1.0.0» com o selo da 2.0.0 diz sobre estes bytes uma
 * revisão feita em outros — no lugar em que os selos são olhados em série, que
 * é onde se decide qual MOD abrir.
 *
 * `outraRevogada` existe para não perder o que o selo por MOD dizia. Ele
 * ficava vermelho quando QUALQUER versão do MOD tinha sido retirada, e isso é
 * informação que vale; só não é o selo desta versão. Vermelho sobre um número
 * que ninguém retirou é tão falso quanto a falta dele sobre um que foi.
 */
export function dadosDoCartao(mod, numeroEscolhido, agora) {
  const versao = versaoEscolhida(mod, numeroEscolhido);
  return {
    versao: versao.versao,
    idade: textoDaIdade(versao.publicado_em, agora),
    nivel: versao.revogada ? "revogada" : avaliacaoDaVersao(mod, versao).nivel,
    descontinuado: textoDaDescontinuacao(mod),
    outraRevogada: (mod.versoes ?? []).some(
      (v) => v.revogada && v.versao !== versao.versao,
    ),
  };
}

/**
 * O que dizer quando a versão escolhida não é a que o identificador traz.
 *
 * O app aceita `autor/nome` e instala a mais recente — é o passo 5 do «o que o
 * cliente faz», e não há hoje forma de pedir uma versão por ali. Então a tela
 * não pode oferecer o id em silêncio embaixo de uma ficha da 1.0.0: quem
 * digitasse instalaria a 2.0.0 achando que instalou o que leu.
 *
 * O aviso nomeia o número que o identificador traz de verdade, e aponta para o
 * caminho que traz ESTES bytes: a lista de arquivos desta versão, com o hash
 * desta versão para conferir. Um `autor/nome@versao` resolveria melhor, e é
 * mudança no app SEELE — escrevê-lo aqui seria anunciar um contrato que o
 * outro lado não tem.
 */
export function avisoDaEscolha(acao) {
  if (acao.ehMaisRecente) return null;
  return `O identificador instala a versão mais recente (${acao.maisRecente}). ` +
    `Você está consultando a ${acao.versao}. Confira os arquivos e o hash desta versão.`;
}

function link(texto, href, classe) {
  const a = elemento("a", classe, texto);
  a.href = href;
  return a;
}

function cartao(mod, numeroEscolhido, agora) {
  const raiz = link(null, paraHash({ tela: "mod", id: mod.id }), "cartao");
  const dados = dadosDoCartao(mod, numeroEscolhido, agora);
  const topo = elemento("div", "distribuir");
  const nomes = elemento("div", "nomes");
  nomes.append(elemento("h3", null, mod.titulo), elemento("small", null, mod.id));
  const linha = elemento("div", "linha");
  linha.append(criarPrevia(mod), nomes);
  topo.append(linha, selo(dados.nivel));
  raiz.append(topo);
  if (dados.descontinuado) raiz.append(elemento("span", "alerta", dados.descontinuado));
  if (dados.outraRevogada) raiz.append(elemento("span", "alerta", "Outra versão deste MOD foi retirada."));
  raiz.append(elemento("p", null, mod.resumo));
  const rodape = elemento("div", "distribuir");
  const escolhida = versaoEscolhida(mod, numeroEscolhido);
  rodape.append(
    elemento("small", null, `v${dados.versao} · API ${escolhida.api}`),
    elemento("span", "detalhes", "Detalhes →"),
  );
  raiz.append(rodape);
  return raiz;
}

function telaCatalogo(estado, acoes) {
  const raiz = elemento("div");
  if (!foiConferida(estado.revogacoes)) {
    const nota = elemento("p", "alerta", estado.revogacoes.estado === "consultando"
      ? "Consultando as revogações. Ainda não sabemos se algum MOD foi retirado. "
      : "A lista de revogações não foi conferida. Os selos não indicam se um MOD foi retirado. ");
    nota.dataset.estado = estado.revogacoes.estado;
    nota.append(link("Ver revogações", "#/revogacoes"));
    raiz.append(nota);
  }

  const n = estado.lista.length;
  const total = elemento("h2", null, n === 1 ? "1 MOD" : `${n} MODs`);
  total.id = "total";
  raiz.append(total);
  if (n === 0) {
    if (estado.nivel || estado.busca.trim()) {
      raiz.append(elemento("p", null, "Nenhum resultado. Tente outra palavra ou escolha outro nível."));
      const limpar = elemento("button", null, "Limpar busca e filtros");
      limpar.type = "button";
      limpar.addEventListener("click", acoes.limpar);
      raiz.append(limpar);
    } else {
      raiz.append(elemento("p", null, "Ainda não há MODs para mostrar."));
    }
  } else {
    const grade = elemento("div", "grade");
    grade.id = "lista";
    for (const mod of estado.lista) grade.append(cartao(mod, escolhaDe(estado, mod.id), estado.agora));
    raiz.append(grade);
  }
  return raiz;
}

/**
 * A lista de versões como ela é LIDA: número, selo e qual está escolhida.
 *
 * É função exportada e pura pelo mesmo motivo de `linhasDaFicha`: as decisões
 * saem do meio dos `createElement` para poderem ter teste sem DOM. A que mora
 * aqui é a que o defeito desta rodada tinha errado — de quem é o selo.
 *
 * Da mais recente para a mais antiga, porque é a ordem em que se procura.
 */
export function botoesDeVersao(mod, escolhida) {
  return [...mod.versoes]
    .sort(compararVersoesRecentes)
    .map((v) => ({
      versao: v.versao,
      // O selo é o da versão da linha, nunca o do MOD: é ele que diz que
      // trocar de versão troca o veredito, e é a única coisa na tela que
      // avisa disso antes de a pessoa clicar.
      nivel: v.revogada ? "revogada" : avaliacaoDaVersao(mod, v).nivel,
      escolhida: v.versao === escolhida.versao,
    }));
}

/**
 * Os botões que trocam a versão em exibição.
 *
 * Só aparece com mais de uma versão: um botão sozinho não é uma escolha, e o
 * número da única versão já está na ficha logo abaixo.
 */
function blocoDasVersoes(mod, escolhida, acoes) {
  const bloco = elemento("details", "historico");
  bloco.append(elemento("summary", null, "Trocar versão"));
  const linha = elemento("div", "versoes");
  for (const item of botoesDeVersao(mod, escolhida)) {
    const botao = elemento("button", "filtro", item.versao);
    botao.type = "button";
    botao.dataset.versao = item.versao;
    botao.setAttribute("aria-pressed", String(item.escolhida));
    botao.append(selo(item.nivel));
    botao.addEventListener("click", () => {
      // O WebKit não foca o botão ao clicar. Reponha o foco também nesse caso.
      botao.focus({ preventScroll: true });
      acoes.escolherVersao(item.versao);
    });
    linha.append(botao);
  }
  bloco.append(linha);
  return bloco;
}

function lista(titulo, itens, destino) {
  if (!itens?.length) return;
  const ul = elemento("ul");
  for (const item of itens) ul.append(elemento("li", null, item));
  destino.append(elemento("h2", null, titulo), ul);
}

function conferirOrigem(mod, versao, agora) {
  const dados = elemento("details");
  dados.append(elemento("summary", null, "Conferir origem desta versão"));
  const ficha = elemento("dl", "ficha");
  for (const linha of linhasDaFicha(mod, versao)) {
    ficha.append(elemento("dt", null, linha.rotulo), elemento("dd", linha.mono ? "hash" : null, linha.valor));
  }
  dados.append(ficha, elemento("p", null, "Publicada " + textoDaIdade(versao.publicado_em, agora) + "."));
  dados.append(elemento("p", null, "A avaliação do código não garante a segurança do MOD."));
  if (/^https:\/\//i.test(mod.repo)) {
    const repo = link("Abrir o repositório →", mod.repo);
    repo.rel = "noopener noreferrer";
    dados.append(repo);
  }
  return dados;
}

function arquivosDaVersao(acao) {
  const bloco = elemento("details", "arquivos");
  bloco.append(elemento("summary", null, `Arquivos da versão (${acao.arquivos.length})`));
  for (const arquivo of acao.arquivos) bloco.append(link(arquivo.caminho, arquivo.url));
  return bloco;
}

function copiarIdentificador(identificador, destino) {
  const botao = elemento("button", "acao", "Copiar identificador");
  botao.type = "button";
  const resposta = elemento("p", "resposta");
  resposta.setAttribute("role", "status");
  botao.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(identificador);
      resposta.textContent = "Identificador copiado.";
    } catch {
      resposta.textContent = "Selecione o identificador acima e copie manualmente.";
    }
  });
  destino.append(botao, resposta);
}

function telaMod(estado, acoes) {
  // A busca e fora_da_lista só afetam a descoberta. A ficha direta segue disponível.
  const mod = estado.todos.find((m) => m.id === estado.id);
  if (!mod) return elemento("h1", null, "Este MOD não está no catálogo");
  const versao = versaoEscolhida(mod, escolhaDe(estado, mod.id));
  const avaliacao = avaliacaoDaVersao(mod, versao);
  const acao = acaoDeInstalar(mod, versao);
  const leitura = elemento("div", "leitura");
  const artigo = elemento("article");
  const titulo = elemento("div", "linha titulo-mod");
  titulo.append(criarPrevia(mod), elemento("h1", null, mod.titulo));
  artigo.append(titulo);
  const descontinuado = textoDaDescontinuacao(mod);
  if (descontinuado) artigo.append(elemento("p", "alerta", descontinuado));

  if (!foiConferida(estado.revogacoes)) {
    artigo.append(elemento("h2", "alerta", "Ainda não sabemos se esta versão foi retirada"));
    artigo.append(elemento("p", null, estado.revogacoes.estado === "consultando"
      ? "Consultando a lista de revogações."
      : frase("revogacoes", estado.revogacoes.causa)));
  } else if (versao.revogada) {
    const r = versao.revogada;
    artigo.append(elemento("h2", "alerta", "Esta versão foi retirada"));
    artigo.append(elemento("p", null, frase("motivos", r.motivo)));
    if (r.corrigido_em) artigo.append(elemento("p", null, `Consertado na versão ${r.corrigido_em}.`));
  }
  artigo.append(elemento("h2", null, "O que faz"), elemento("p", null, mod.resumo));
  lista("Antes de instalar", avaliacao.notas.map(nota => frase("notas", nota)), artigo);
  lista("O que pode acessar", versao.alcanca, artigo);
  artigo.append(arquivosDaVersao(acao), conferirOrigem(mod, versao, estado.agora));

  const painel = elemento("aside", "painel");
  painel.setAttribute("aria-label", "Instalação e versões");
  painel.append(selo(versao.revogada ? "revogada" : avaliacao.nivel));
  painel.append(elemento("h2", null, `Versão ${versao.versao}`), elemento("small", null, `API ${versao.api}`));
  if (mod.versoes.length > 1) painel.append(blocoDasVersoes(mod, versao, acoes));

  painel.append(elemento("p", "instalacao", versao.revogada
    ? "Esta versão não pode ser instalada."
    : "A instalação é feita no app para computador."));
  const mudanca = avisoDeMudanca(mod.id);
  if (mudanca) painel.append(elemento("p", null, mudanca));
  painel.append(elemento("code", null, acao.identificador));
  const aviso = avisoDaEscolha(acao);
  if (aviso) painel.append(elemento("p", "alerta", aviso));
  if (!versao.revogada) copiarIdentificador(acao.identificador, painel);
  painel.append(link("Ver revogações →", "#/revogacoes"));
  leitura.append(artigo, painel);
  return leitura;
}

/**
 * O bloco que ocupa o lugar da tabela quando a consulta não foi conferida.
 *
 * Ele tem um botão e o aviso de integridade do catálogo não tem, e não é
 * incoerência: o ADR 0029 recusa «tentar assim mesmo», que é usar o dado
 * ruim. Consultar de novo é o contrário disso — é buscar um dado bom, e é
 * o único caminho de volta, porque a lista chega por uma requisição que
 * pode simplesmente ter pegado um nó ruim da CDN.
 */
function blocoDaConsultaRecusada(oQue, acoes) {
  const bloco = elemento("section", "aviso-das-revogacoes");
  bloco.dataset.estado = oQue.estado;
  bloco.append(elemento("h2", null, "A lista de revogações não foi conferida"));
  bloco.append(elemento("p", null, frase("revogacoes", oQue.causa)));

  // Fora de `sem-ed25519`: ali o que falta é o navegador, e um botão que
  // não pode funcionar é uma promessa falsa.
  if (oQue.causa !== "sem-ed25519" && acoes?.reconsultarRevogacoes) {
    const botao = elemento("button", "botao", "Consultar de novo");
    botao.type = "button";
    botao.addEventListener("click", () => acoes.reconsultarRevogacoes());
    bloco.append(botao);
  }
  return bloco;
}

function telaRevogacoes(estado, acoes) {
  const painel = elemento("article", "texto-curto");
  painel.append(elemento("h1", null, "Revogações"));
  painel.append(
    elemento("p", "cartao-resumo", "Aqui aparecem os MODs e as versões do SEELE que foram retirados. Uma revogação impede a instalação e a hospedagem. Os arquivos já instalados continuam no computador."),
  );

  const oQue = paraTela(estado.revogacoes);

  if (oQue.mostrar === "consultando") {
    painel.append(elemento("p", "vazio", "Consultando a lista de revogações…"));
    return painel;
  }

  if (oQue.mostrar === "recusa") {
    painel.append(blocoDaConsultaRecusada(oQue, acoes));
    return painel;
  }

  if (oQue.mostrar === "vazio") {
    // A única frase deste site que afirma ausência de revogação, e ela só
    // é alcançável depois de a assinatura conferir. Antes, qualquer falha
    // caía aqui e dizia isto sem ter conferido nada.
    painel.append(elemento("p", "vazio", "Nada foi retirado até agora."));
    return painel;
  }

  const linhas = oQue.linhas;
  const rolagem = elemento("div", "tabela");
  rolagem.tabIndex = 0;
  rolagem.setAttribute("role", "region");
  rolagem.setAttribute("aria-label", "Versões retiradas");
  const tabela = elemento("table");
  const cabecalho = elemento("tr");
  for (const titulo of ["Item", "Motivo", "Desde", "Correção"]) {
    const coluna = elemento("th", null, titulo);
    coluna.scope = "col";
    cabecalho.append(coluna);
  }
  const thead = elemento("thead");
  thead.append(cabecalho);
  tabela.append(thead);

  const corpo = elemento("tbody");
  for (const linha of linhas) {
    const tr = elemento("tr");
    tr.append(elemento("td", null, linha.o_que));
    tr.append(elemento("td", null, frase("motivos", linha.motivo)));
    tr.append(elemento("td", null, new Date(linha.desde * 1000).toISOString().slice(0, 10)));
    tr.append(elemento("td", null, linha.corrigido_em ?? "não há versão corrigida"));
    corpo.append(tr);
  }
  tabela.append(corpo);
  rolagem.append(tabela);
  painel.append(rolagem);
  return painel;
}

/**
 * O endereço da solicitação de inclusão, montado inteiro.
 *
 * # Por que ele é uma função exportada, e não um literal lá dentro
 *
 * Para poder ser provado. **A organização já esteve errada aqui**: o endereço
 * dizia `seele/SEELE-MODS-INDEXER`, que é 404, e toda solicitação deste botão
 * caía numa página de repositório inexistente. Quem tentasse publicar um MOD
 * não teria como saber que o caminho é que estava quebrado — concluiria que o
 * projeto não aceita submissões. Um canal que existe e não leva a lugar nenhum
 * é pior que canal nenhum, porque ninguém vai procurá-lo.
 *
 * # Por que uma issue, e não um formulário que escreve
 *
 * Porque este site é hospedagem estática, e continuar assim é o que impede uma
 * rota de busca de existir um dia. Com API o indexador aprende cada termo
 * digitado; com arquivo parado, aprende que alguém buscou o arquivo. A
 * submissão sai daqui e vai para o GitHub, que o projeto já usa — o indexador
 * não fica sabendo de nada.
 */
export function enderecoDaSolicitacao() {
  return (
    "https://github.com/DATA-AND-DEV/SEELE-MODS-INDEXER/issues/new?labels=inclus%C3%A3o&title=" +
    encodeURIComponent("inclusão: <autor>/<nome>") +
    "&body=" +
    encodeURIComponent(
      "URL do repositório:\nCommit a avaliar:\nO que o mod faz:\nO que ele alcança (o `reach` do mod.json):\n",
    )
  );
}

function telaPublicar() {
  const painel = elemento("article", "texto-curto");
  painel.append(elemento("h1", null, "Publicar um MOD"));
  painel.append(elemento("p", null, "O catálogo distribui os arquivos da versão que você enviar para avaliação."));
  const passos = elemento("ol");
  for (const instrucao of [
    "Publique o código em um repositório público.",
    "Envie o endereço, o commit da versão, o que o MOD faz e os dados que ele acessa.",
    "Aguarde a avaliação. A versão pode ser aprovada, publicada com notas ou recusada.",
    "Para distribuir uma atualização, envie o novo commit para avaliação.",
  ]) passos.append(elemento("li", null, instrucao));
  painel.append(passos, elemento("h2", null, "O que a avaliação cobre"));
  painel.append(elemento("p", null, "A leitura do código pode identificar problemas como o envio de dados sem aviso. Passar pela avaliação não garante que um MOD seja seguro."));
  const abrir = link("Abrir solicitação no GitHub →", enderecoDaSolicitacao(), "acao");
  abrir.rel = "noopener noreferrer";
  painel.append(abrir, link("Guia de criação de MODs →", "guia/", "guia-link"));
  return painel;
}

const TELAS = { catalogo: telaCatalogo, mod: telaMod, revogacoes: telaRevogacoes, publicar: telaPublicar };

export function desenhar(raiz, estado, acoes) {
  const foco = document.activeElement;
  const mudandoVersao = estado.tela === "mod" && raiz.contains(foco) && foco.hasAttribute("data-versao");
  const fragmento = document.createDocumentFragment();
  if (estado.tela !== "catalogo") fragmento.append(link("← Catálogo de MODs", "#/catalogo", "voltar"));

  // A consulta de revogações e a publicação não dependem da resposta do catálogo.
  if (["mod", "catalogo"].includes(estado.tela) && estado.carregamento !== "pronto") {
    const mensagem = estado.carregamento === "consultando" ? "Consultando o catálogo…" : "Catálogo indisponível";
    fragmento.append(elemento(estado.tela === "mod" ? "h1" : "p", null, mensagem));
  } else {
    fragmento.append(TELAS[estado.tela](estado, acoes));
  }

  raiz.replaceChildren(fragmento);
  const historico = raiz.querySelector(".historico");
  if (mudandoVersao && historico) {
    historico.open = true;
    historico.querySelector('[aria-pressed="true"]')?.focus({ preventScroll: true });
  }
}

export function desenharAviso(no, integridade) {
  no.dataset.estado = integridade.estado;
  no.replaceChildren();
  const detalhes = elemento("details");
  const integro = integridade.estado === "integro";
  if (!integro) no.append(elemento("p", "alerta", frase("falhas", integridade.causa)));
  detalhes.append(elemento("summary", null, integro ? "Catálogo íntegro" : "Como funciona a conferência"));
  if (integro) detalhes.append(elemento("p", null, "Os dados do catálogo conferem com a assinatura recebida."));
  detalhes.append(elemento("p", null, "O navegador detecta arquivos corrompidos ou desatualizados. Como a chave e o catálogo vêm do mesmo site, a decisão de instalar cabe ao app, que usa sua própria cópia da chave."));
  no.append(detalhes);
}
