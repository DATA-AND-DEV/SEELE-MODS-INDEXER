"""O site de documentação (docs.seele.sh), montado do que já existe, sem framework novo.

docs.seele.sh = a documentação do SEELE e dos MODs; mods.seele.sh = o indexador (o catálogo). O guia de MODs continua
sendo gerado por `gerar_guia.py` (em site/guia, a fonte única); aqui ele é COPIADO para /mods/ do site de docs, com as
folhas de estilo e as fontes do catálogo ao lado, e os links que eram do catálogo (`../catalogo.json`, `../#/…`) passam a
apontar o indexador. O manifesto docs_site.json indica a origem e a versão de cada página.

Uso: SEELE_RAIZ=<checkout do SEELE> python3 -m ferramentas.gerar_docs [destino]   (padrão: site-docs/). Não publica nada.
"""
from pathlib import Path
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata

from ferramentas import gerar_guia

RAIZ = Path(__file__).resolve().parents[1]
SITE = RAIZ / 'site'
INDEXADOR = 'https://mods.seele.sh'
COMPARTILHADOS = ['casca.css', 'estilo.css', 'tokens.css', 'fontes.css', 'fontes', 'mascote.svg',
                  'favicon.ico', 'favicon.svg', 'apple-touch-icon.png', 'docs.css', 'docs.js', 'visual.css', 'docs-visual.css']
CABECALHOS = """# docs.seele.sh: páginas estáticas da documentação. Sem catálogo e sem MOD servido daqui.
/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: no-referrer
  Content-Security-Policy: default-src 'self'; img-src 'self' data:; style-src 'self'; font-src 'self'; script-src 'self'; connect-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'

/fontes/*
  Cache-Control: public, max-age=31536000, immutable
"""


def para_o_indexador(pagina: str) -> str:
    """Os links do guia que eram do CATÁLOGO (relativos a site/) passam a apontar o indexador; os do próprio guia ficam."""
    pagina = re.sub(r'href="\.\./#/([^"]*)"', lambda m: f'href="{INDEXADOR}/#/{m[1]}"', pagina)
    for arquivo in ('catalogo.json', 'revogacoes.json', 'chave.pub'):
        pagina = pagina.replace(f'href="../{arquivo}"', f'href="{INDEXADOR}/{arquivo}"')
    pagina = pagina.replace('href="https://mods.seele.sh/" aria-current="page">MODs', 'href="https://mods.seele.sh/">MODs')
    pagina = pagina.replace('href="https://docs.seele.sh/">Documentação', 'href="../" aria-current="page">Documentação')
    pagina = pagina.replace('<span class="cabecalho__sub">MODS</span>', '<span class="cabecalho__sub">/ docs</span>')
    pagina = pagina.replace('<span class="rodape__sub">MODS</span>', '<span class="rodape__sub">/ docs</span>')
    pagina = pagina.replace('<span class="rodape__dominio">mods.seele.sh</span>', '<span class="rodape__dominio">docs.seele.sh</span>')
    return pagina


MANIFESTO = Path(__file__).with_name('docs_site.json')
ESTADOS = {
    'atual': ('GUIA DE USO', 'Instruções para a versão indicada.'),
    'referencia': ('REFERÊNCIA TÉCNICA', 'Texto de referência do repositório SEELE.'),
    'versao_019': ('SEELE 0.19', 'Guia arquivado da 0.19. Confira os downloads disponíveis e os limites descritos nesta página.'),
    'decisao': ('DECISÃO ACEITA', 'Registro da decisão de arquitetura e das suas emendas.'),
    'historico': ('HISTÓRICO', 'Registro de uma versão anterior. Confira a versão e a nota desta página antes de aplicar os passos à versão que você usa.'),
}


# De onde veio o TEXTO que foi lido (o da árvore de trabalho): o último commit do arquivo e se o arquivo lido é igual a ele. Uma
# fonte alterada ou ainda sem commit NÃO é atribuída ao commit como se estivesse nele; o sha256 é sempre o do arquivo lido.
DIZ = {
    'igual': lambda c: f'igual ao commit {c[:12]}',
    'alterado': lambda c: f'ALTERADO na árvore de trabalho sobre o commit {c[:12]} (ainda sem commit)',
    'novo': lambda c: 'NOVO na árvore de trabalho (nunca teve commit)',
}


def proveniencia(raiz: Path, fonte: str) -> tuple[str, str]:
    commit = subprocess.run(['git', '-C', str(raiz), 'log', '-1', '--format=%H', '--', fonte], capture_output=True, text=True).stdout.strip()
    estado = subprocess.run(['git', '-C', str(raiz), 'status', '--porcelain', '--', fonte], capture_output=True, text=True).stdout.strip()
    if not commit or estado.startswith('??'):
        return '', 'novo'
    return commit, ('alterado' if estado else 'igual')


def manifesto() -> dict:
    return json.loads(MANIFESTO.read_text(encoding='utf-8'))


def paginas() -> list[dict]:
    return [p | {'secao': s['titulo']} for s in manifesto()['secoes'] for p in s['paginas']]


def ler_fonte(p: dict, raiz_seele: Path) -> tuple[str, str, str]:
    raiz = RAIZ if p.get('repositorio') == 'indexador' else raiz_seele
    fonte = p['fonte']
    if revisao := p.get('revisao'):
        arquivo = subprocess.run(['git', '-C', str(raiz), 'show', f'{revisao}:{fonte}'], capture_output=True)
        if arquivo.returncode:
            raise SystemExit(f'falta a revisão arquivada {revisao} de {fonte} no histórico de {raiz}')
        return arquivo.stdout.decode('utf-8'), revisao, 'igual'
    texto = (raiz / fonte).read_text(encoding='utf-8')
    commit, situacao = proveniencia(raiz, fonte)
    return texto, commit, situacao


# Uma CONDIÇÃO (`<!-- CONDIÇÃO: … -->`, a convenção das notas de release) marca a afirmação que vem logo depois como AINDA NÃO
# COMPROVADA. Apagá-la com os outros comentários publicava a afirmação sem a ressalva («Isso foi medido no Mac e no Windows» sem ter
# sido): então ela vira um aviso visível no lugar, a página com condição aberta sai como RASCUNHO, e o build de produção recusa.
CONDICAO = re.compile(r'<!--\s*CONDI[ÇC][ÃA]O\s*:\s*(.*?)\s*-->', re.S | re.I)
MARCA_DA_CONDICAO = '@@SEELE-CONDICAO-{}@@'
RASCUNHO = ('RASCUNHO: COM CONDIÇÕES ABERTAS', 'Esta página tem afirmações que ainda não foram comprovadas, marcadas abaixo; ela não vai à produção assim.')


def condicoes(texto: str) -> list[str]:
    return [' '.join(c.split()) for c in CONDICAO.findall(texto)]


def avisos_das_condicoes(pagina_html: str, lista: list[str]) -> str:
    """Troca cada marca pelo aviso visível. Uma marca que sumiu no caminho é erro: a condição não pode cair em silêncio."""
    for i, condicao in enumerate(lista):
        marca = MARCA_DA_CONDICAO.format(i)
        aviso = (f'<aside class="painel aviso condicao" role="note"><p><strong>AINDA NÃO COMPROVADO.</strong> '
                 f'A afirmação logo abaixo depende disto, que ainda não foi medido: {html.escape(condicao)}</p></aside>')
        feito = re.sub(rf'<p>\s*{re.escape(marca)}\s*</p>', aviso, pagina_html)
        if feito == pagina_html:
            raise SystemExit(f'a condição {i} («{condicao[:60]}…») sumiu ao montar a página: ela não pode ser apagada em silêncio')
        pagina_html = feito
    return pagina_html


def preparar(texto: str, fonte: str, slugs: dict[str, str]) -> str:
    """O Markdown do repositório no subconjunto que `gerar_guia.render` lê: os títulos `#`/`##`/`####` viram `###` (o `#` do
    topo sai: o título vem do manifesto), a citação `>` perde a marca, comentários e imagens saem (menos a CONDIÇÃO, que vira uma marca
    para o aviso visível, ver `avisos_das_condicoes`), e um link para outro .md do
    repositório vira a página dele aqui, se ela está no site, ou só o texto (sem link quebrado)."""
    contador = iter(range(10**6))
    texto = CONDICAO.sub(lambda _m: '\n\n' + MARCA_DA_CONDICAO.format(next(contador)) + '\n\n', texto)
    texto = re.sub(r'<!--.*?-->', '', texto, flags=re.S)
    linhas = []
    for linha in texto.splitlines():
        linha = re.sub(r'^> ?', '', linha)
        if re.match(r'^# ', linha):
            continue
        linha = re.sub(r'^#{2,6} ', '### ', linha)
        linhas.append(linha)
    texto = '\n'.join(linhas)
    texto = re.sub(r'!\[([^\]]*)\]\([^)]*\)', r'\1', texto)
    base = Path(fonte).parent

    def ligar(m):
        rotulo, alvo = m[1], m[2]
        if alvo.startswith(('https://', 'http://')):
            return m[0]
        caminho = alvo.split('#', 1)[0]
        if caminho:
            resolvido = str(Path(os.path.normpath(base / caminho)))
            if resolvido in slugs:
                return f'[{rotulo}](../{slugs[resolvido]}/)'
        return rotulo
    return re.sub(r'\[([^\]]+)\]\(([^\s)]+)\)', ligar, texto)


def casca(titulo: str, corpo: str, raiz: str, slug: str = '') -> str:
    vistos = set()
    def ancora(m):
        nome = re.sub(r'[^a-z0-9]+', '-', unicodedata.normalize('NFKD', re.sub(r'<[^>]+>', '', m[2])).encode('ascii', 'ignore').decode().lower()).strip('-') or 'secao'
        base = nome
        i = 2
        while nome in vistos:
            nome = f'{base}-{i}'
            i += 1
        vistos.add(nome)
        return f'<h{m[1]} id="{nome}">{m[2]}</h{m[1]}>'
    corpo = re.sub(r'<h([23])>(.*?)</h\1>', ancora, corpo)
    secoes = []
    dados = manifesto()
    for secao in dados['secoes']:
        links = ''.join(f'<li><a href="{raiz}{p["slug"]}/"' + (' aria-current="page"' if p['titulo'] == titulo else '') + f'>{html.escape(p["titulo"])}</a></li>' for p in secao['paginas'])
        if all(p.get('revisao') for p in secao['paginas']):
            aberto = ' open' if any(p['titulo'] == titulo for p in secao['paginas']) else ''
            secoes.append(f'<li><details{aberto}><summary>{html.escape(secao["titulo"])}</summary><ul>{links}</ul></details></li>')
        else:
            secoes.append(f'<li><span class="rotulo">{html.escape(secao["titulo"])}</span><ul>{links}</ul></li>')
    nav = ''.join(secoes)
    guia = dados['guia_de_tarefas']
    if slug in (guia, 'usar-a-0-18'):
        tarefas = [(slug + '/#' + ancora, nome) for ancora, nome in [
            ('instalar', 'Versão e instalação'), ('conversar-pelo-codigo', 'Chamar pelo código'),
            ('amigos-e-contatos', 'Amigos e contatos'), ('entrar-num-servidor', 'Entrar em um servidor'),
            ('hospedar', 'Hospedar um espaço'), ('voz-e-tela', 'Ajustar voz e tela')]]
        if slug == guia:
            tarefas.append((guia + '/#jogos-multiplayer-api-8', 'Jogos multiplayer'))
        rotulo = titulo
    else:
        tarefas = [('primeiros-passos/#instalar', 'Instalar o SEELE'), ('primeiros-passos/#hospedar', 'Hospedar um servidor'),
                   ('primeiros-passos/#entrar-num-servidor', 'Entrar por convite'), ('mods/', 'Criar um MOD')]
        rotulo = 'Por tarefa'
    atalhos = ''.join(f'<a href="{raiz}{url}">{nome}</a>' for url, nome in tarefas)
    inicio = raiz or './'
    visao_atual = ' aria-current="page"' if not raiz else ''
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(titulo)} · Documentação do SEELE</title>
<link rel="icon" href="{raiz}favicon.svg" type="image/svg+xml">
<link rel="icon" href="{raiz}favicon.ico" sizes="32x32"><link rel="apple-touch-icon" href="{raiz}apple-touch-icon.png">
<link rel="stylesheet" href="{raiz}tokens.css"><link rel="stylesheet" href="{raiz}fontes.css"><link rel="stylesheet" href="{raiz}casca.css"><link rel="stylesheet" href="{raiz}estilo.css"><link rel="stylesheet" href="{raiz}docs.css"><link rel="stylesheet" href="{raiz}visual.css"><link rel="stylesheet" href="{raiz}docs-visual.css">
</head>
<body>
<a href="#conteudo" class="pular">Pular para o conteúdo</a>
<header class="cabecalho">
<a class="cabecalho__marca" href="https://get.seele.sh/" aria-label="SEELE, página do produto"><img src="{raiz}mascote.svg" width="32" height="32" alt=""><span class="cabecalho__nome">SEELE</span><span class="cabecalho__sub">/ docs</span></a>
<nav class="cabecalho__nav" aria-label="Sites SEELE"><a class="cabecalho__link" href="https://get.seele.sh/#oque">Recursos</a><a class="cabecalho__link" href="https://get.seele.sh/#planos">Planos</a><a class="cabecalho__link" href="{inicio}" aria-current="page">Documentação</a><a class="cabecalho__link" href="{INDEXADOR}/">MODs</a><a class="cabecalho__link" href="https://get.seele.sh/#empresas">Empresas</a></nav><a class="cabecalho__acao" href="https://get.seele.sh/#baixar">Baixar</a></header>
<div class="docs">
<aside class="docs-lateral">
<label class="docs-busca" for="docs-busca">Buscar na documentação<span class="docs-campo"><input id="docs-busca" type="search" placeholder="Buscar…" autocomplete="off" aria-controls="busca-resultados"><kbd aria-hidden="true">/</kbd></span></label>
<div id="busca-resultados" role="region" aria-label="Resultados da busca" hidden><p id="busca-status" role="status" aria-live="polite"></p><ul></ul></div>
<details class="docs-menu" open><summary>Navegar na documentação</summary><nav class="docs-nav" aria-label="Documentação"><a href="{inicio}"{visao_atual}>Visão geral</a><div class="docs-tarefas"><span class="rotulo">{rotulo}</span>{atalhos}</div><ul>{nav}</ul></nav></details></aside>
<main id="conteudo" tabindex="-1" class="painel docs-artigo">{corpo}</main><aside class="docs-sumario"><details open><summary>Nesta página</summary><nav id="docs-sumario" aria-label="Nesta página"></nav></details></aside>
</div>
<footer class="rodape"><a class="rodape__marca" href="{inicio}"><img src="{raiz}mascote.svg" width="24" height="24" alt=""><span class="rodape__nome">SEELE</span><span class="rodape__dominio">docs.seele.sh</span></a><span class="rodape__espaco"></span><nav class="rodape__atalhos" aria-label="Mais do SEELE"><a class="rodape__link" href="https://seele.sh/">Abrir no navegador</a><a class="rodape__link" href="{INDEXADOR}/">Catálogo de MODs</a><a class="rodape__link" href="https://get.seele.sh/privacidade/">Privacidade</a></nav></footer>
<script type="module" src="{raiz}docs.js"></script>
</body>
</html>
"""


def pagina_inicial(pendentes: dict[str, list[str]] | None = None) -> str:
    pendentes = pendentes or {}
    def estado(p):
        return RASCUNHO[0] if p['slug'] in pendentes else ESTADOS[p['estado']][0]
    secoes = ''.join(
        f'<section class="docs-secao"><h2>{html.escape(s["titulo"])}</h2><ul class="docs-documentos">'
        + ''.join(f'<li><a href="{p["slug"]}/"><span>{html.escape(p["titulo"])}</span><span class="rotulo">{estado(p)}</span><span aria-hidden="true">→</span></a></li>' for p in s['paginas'])
        + '</ul></section>' for s in manifesto()['secoes'])
    previa = ('<aside class="painel aviso condicao" role="note"><p><strong>PRÉVIA.</strong> Há páginas com afirmações ainda não '
              'comprovadas (marcadas RASCUNHO). Esta montagem não é a de produção.</p></aside>') if pendentes else ''
    passos = (
        '<div class="docs-passos">'
        '<a class="web-painel docs-passo" href="primeiros-passos/#instalar"><strong>Instalar</strong><span>Escolha o pacote para o seu computador.</span><span class="docs-seta" aria-hidden="true">→</span></a>'
        '<a class="web-painel docs-passo" href="primeiros-passos/#hospedar"><strong>Hospedar</strong><span>Abra um servidor e convide o grupo.</span><span class="docs-seta" aria-hidden="true">→</span></a>'
        '<a class="web-painel docs-passo" href="mods/"><strong>Criar um MOD</strong><span>Explore a API e baixe um exemplo.</span><span class="docs-seta" aria-hidden="true">→</span></a></div>')
    corpo = ('<div class="docs-abertura"><h1>Documentação<br>do SEELE</h1>'
             '<p>Guias para usar o aplicativo, hospedar uma conversa e criar MODs para o seu servidor.</p>'
             '<img class="docs-mascote" src="mascote.svg" width="96" height="96" alt=""></div>' + previa + passos +
             '<aside class="docs-versoes" aria-label="Versões do SEELE">'
             '<div><span class="rotulo">Versão publicada</span><a href="https://github.com/DATA-AND-DEV/SEELE-RELEASES/releases/tag/v1.1.1">SEELE 1.1.1 ↗</a></div>'
             '<div><span class="rotulo">Em desenvolvimento</span><a href="primeiros-passos/#previa-da-1-2-0">Prévia da 1.2.0 →</a></div>'
             '<div><span class="rotulo">Antes de atualizar</span><a href="https://github.com/DATA-AND-DEV/SEELE-RELEASES/releases/latest">Notas da última versão ↗</a></div></aside>'
             + secoes)
    return casca('Início', corpo, '')


def abertas(raiz_seele: Path) -> dict[str, list[str]]:
    """As condições abertas de cada página do site, pela fonte."""
    return {p['slug']: condicoes(ler_fonte(p, raiz_seele)[0]) for p in paginas()}


def gerar(destino: Path, raiz_seele: Path | None = None, producao: bool = False) -> Path:
    raiz_seele = Path(raiz_seele or os.environ.get('SEELE_RAIZ', ''))
    if not (raiz_seele / 'README.md').is_file():
        raise SystemExit('falta SEELE_RAIZ (a raiz de um checkout do SEELE): a documentação vem de lá')
    lista = paginas()
    documentos = {p['slug']: ler_fonte(p, raiz_seele) for p in lista}
    pendentes = {slug: cond for slug, (texto, _, _) in documentos.items() if (cond := condicoes(texto))}
    if producao and pendentes:
        detalhe = '; '.join(f'{slug}: {len(lista)}' for slug, lista in pendentes.items())
        raise SystemExit(f'o build de PRODUÇÃO recusa: há condições abertas ({detalhe}). Comprove cada uma e tire a CONDIÇÃO da fonte '
                         'com a evidência, ou deixe a afirmação de fora; o build sem --producao é uma prévia, marcada RASCUNHO')
    slugs = {p['fonte']: p['slug'] for p in lista}
    guia = SITE / 'guia'
    if not (guia / 'index.html').is_file():
        raise SystemExit('falta site/guia/index.html: rode `python3 -m ferramentas.gerar_guia` antes (o guia é a fonte única)')
    if destino.exists():
        shutil.rmtree(destino)
    destino.mkdir(parents=True)
    for nome in COMPARTILHADOS:
        origem = SITE / nome
        if origem.is_dir():
            shutil.copytree(origem, destino / nome)
        elif origem.is_file():
            shutil.copy2(origem, destino / nome)
    shutil.copytree(guia, destino / 'mods')
    indice = destino / 'mods' / 'index.html'
    indice.write_text(para_o_indexador(indice.read_text(encoding='utf-8')), encoding='utf-8')
    (destino / 'index.html').write_text(pagina_inicial(pendentes), encoding='utf-8')
    fontes = []
    for p in lista:
        texto, commit, situacao = documentos[p['slug']]
        repositorio = 'SEELE-MODS-INDEXER' if p.get('repositorio') == 'indexador' else 'SEELE'
        sha = hashlib.sha256(texto.encode('utf-8')).hexdigest()
        rotulo, explica = ESTADOS[p['estado']]
        dela = condicoes(texto)
        if dela:
            rotulo, explica = RASCUNHO[0], f'{RASCUNHO[1]} ({len(dela)} condição(ões); o estado curado é «{rotulo}».)'
        aviso = (f'<aside class="painel aviso" aria-label="De onde vem esta página"><p><strong>{rotulo}.</strong> {html.escape(explica)} '
                 f'{html.escape(p["nota"])}</p><details><summary>Fonte e revisão</summary><p class="docs-origem">{repositorio}/{html.escape(p["fonte"])} · '
                 f'{html.escape(DIZ[situacao](commit))} · sha256 {sha[:12]}</p></details></aside>')
        corpo = (f'<h1>{html.escape(p["titulo"])}</h1>' + aviso
                 + avisos_das_condicoes(gerar_guia.render(preparar(texto, p['fonte'], slugs)), dela))
        (destino / p['slug']).mkdir()
        (destino / p['slug'] / 'index.html').write_text(casca(p['titulo'], corpo, '../', p['slug']), encoding='utf-8')
        fontes.append({'slug': p['slug'], 'repositorio': repositorio, 'fonte': p['fonte'], 'commit_base': commit, 'situacao': situacao,
                       'estado': p['estado'], 'sha256': sha, 'condicoes_abertas': dela})
    indice_busca = []
    for p in lista:
        texto = (destino / p['slug'] / 'index.html').read_text(encoding='utf-8')
        texto = re.sub(r'<[^>]+>', ' ', texto.split('class="painel docs-artigo">', 1)[-1].split('</main>', 1)[0])
        estado = RASCUNHO[0] if p['slug'] in pendentes else ESTADOS[p['estado']][0]
        indice_busca.append({'url': p['slug'] + '/', 'titulo': p['titulo'], 'estado': estado, 'texto': html.unescape(re.sub(r'\s+', ' ', texto))})
    indice_busca.append({'url': 'mods/', 'titulo': 'Criar um MOD', 'estado': 'GUIA DA API', 'texto': re.sub(r'<[^>]+>', ' ', indice.read_text(encoding='utf-8'))})
    (destino / 'busca-indice.js').write_text('export default ' + json.dumps(indice_busca, ensure_ascii=False) + ';\n', encoding='utf-8')
    (destino / 'fontes.json').write_text(json.dumps(fontes, ensure_ascii=False, indent=1), encoding='utf-8')
    (destino / '_headers').write_text(CABECALHOS, encoding='utf-8')
    # A raiz Pages é este diretório: não herdar ./publicado do catálogo pai.
    (destino / 'wrangler.jsonc').write_text(json.dumps({
        'name': 'seele-docs', 'pages_build_output_dir': './',
    }, indent=2) + '\n', encoding='utf-8')
    return destino


if __name__ == '__main__':
    argumentos = [a for a in sys.argv[1:] if a != '--producao']
    saida = gerar(Path(argumentos[0]) if argumentos else RAIZ / 'site-docs', os.environ.get('SEELE_RAIZ'),
                  producao='--producao' in sys.argv[1:])
    print(f'documentação montada em {saida}')
