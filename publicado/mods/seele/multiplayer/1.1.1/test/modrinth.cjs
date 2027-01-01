// A API do Modrinth de mentira: a lista da mais nova para a mais velha, com
// `limit` e `offset`, e a versão direta. Medido na API em 01/01/2027: um número
// repetido devolve, no pedido direto, a mais velha; o que não existe é um 404
// de corpo vazio, e `mundo.buscar` o entrega como texto vazio.
'use strict';

const ARQUIVO = { url: 'https://cdn.modrinth.com/data/prova/p.mrpack', filename: 'p.mrpack', primary: true, size: 1434, hashes: { sha512: 'a'.repeat(128) } };

/** `quantas` versões, a mais nova primeiro: ids `id000…`, números `1.<n>.0`. */
function versoes(quantas, mudar = {}) {
  return Array.from({ length: quantas }, (_, i) => ({
    id: `id${String(i).padStart(6, '0')}`, version_number: `1.${quantas - i}.0`, name: `v${quantas - i}`, files: [ARQUIVO], ...mudar[i],
  }));
}

/** O `buscar` dessa API; `pedidos` guarda cada URL e quantos caracteres ela devolveu. */
function modrinth(slug, lista, antes = () => {}) {
  const base = `https://api.modrinth.com/v2/project/${slug}/version`;
  const pedidos = [];
  const responder = url => {
    antes(url);
    const u = new URL(url);
    if (u.origin + u.pathname === base) {
      const de = Number(u.searchParams.get('offset') ?? 0);
      const ate = u.searchParams.has('limit') ? de + Number(u.searchParams.get('limit')) : undefined;
      return JSON.stringify(lista.slice(de, ate));
    }
    if (!url.startsWith(base + '/')) return '';
    const qual = url.slice(base.length + 1);
    const v = lista.find(x => x.id === qual) ?? lista.findLast(x => x.version_number === qual);
    return v ? JSON.stringify(v) : '';
  };
  const buscar = url => {
    const texto = responder(url);
    pedidos.push({ url, tamanho: texto.length });
    return texto;
  };
  return { buscar, pedidos, base };
}

module.exports = { modrinth, versoes };
