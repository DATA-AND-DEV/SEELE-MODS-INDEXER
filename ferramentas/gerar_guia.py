"""Renderiza o guia estático e o Markdown para download, sem dependências externas.

Fonte: docs/guia-criacao-mods.md. Só aceita o subconjunto Markdown usado no guia;
HTML cru é escapado. A saída integra o copytree de site/ do gerador do catálogo.
"""
from itertools import count
from pathlib import Path
import html
import hashlib
import re
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
if __name__ == '__main__' and not __package__:
    # Também aceita a chamada já documentada: python3 ferramentas/gerar_guia.py
    sys.path.insert(0, str(ROOT))

from ferramentas import biblioteca, padrao

SOURCE = ROOT / 'docs/guia-criacao-mods.md'
DEST = ROOT / 'site/guia'


MARCAS = re.compile(
    r'`(?P<codigo>[^`]+)`|\[(?P<rotulo>[^\]]+)\]\((?P<href>[^\s)]+)\)'
    r'|\*\*(?P<strong>[^*]+)\*\*|\*(?!\s)(?P<em>[^*]+?)(?<!\s)\*'
    r'|~~(?P<del>[^~]+)~~|<(?P<endereco>https?://[^<>\s]+)>'
)


def inline(text):
    result, last = [], 0
    for m in MARCAS.finditer(text):
        result.append(html.escape(text[last:m.start()]))
        if m['codigo'] is not None:
            result.append('<code>' + html.escape(m['codigo']) + '</code>')
        elif m['href'] is not None:
            href = m['href']
            if not (href.startswith(('https://', 'http://', '../', '#', 'exemplos/'))):
                raise ValueError('Link não permitido: ' + href)
            result.append('<a href="' + html.escape(href, quote=True) + '">' + inline(m['rotulo']) + '</a>')
        elif m['endereco'] is not None:
            # Preserve o endereço em texto, sem criar novos destinos.
            result.append(html.escape(m['endereco']))
        else:
            tag = m.lastgroup  # strong, em ou del
            result.append(f'<{tag}>' + inline(m[tag]) + f'</{tag}>')
        last = m.end()
    result.append(html.escape(text[last:]))
    return ''.join(result)


def render(text):
    return _blocos(text.strip('\n').splitlines(), count(1))


def _blocos(lines, tabelas, item=False):
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if re.fullmatch(r' *-{3,} *', line):
            out.append('<hr>')
            i += 1
            continue
        if line.startswith('```'):
            lang = line[3:].strip()
            code = []
            i += 1
            while i < len(lines) and not lines[i].startswith('```'):
                code.append(lines[i]); i += 1
            if i == len(lines):
                raise ValueError('Bloco de código não terminado')
            out.append('<div class="codigo"><div class="codigo-topo"><span>' + html.escape(lang or 'texto') + '</span><button type="button" class="copiar botao">Copiar código</button></div><pre tabindex="0"><code>' + html.escape('\n'.join(code)) + '</code></pre></div>')
            i += 1
            continue
        if line.startswith('### '):
            out.append('<h3>' + inline(line[4:]) + '</h3>'); i += 1; continue
        if line.lstrip(' ').startswith('|'):
            rows = []
            while i < len(lines) and lines[i].lstrip(' ').startswith('|'):
                cells = [x.strip() for x in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r':?-+:?', c) for c in cells): rows.append(cells)
                i += 1
            cabecalho = [inline(c) for c in rows[0]]
            head = '<thead><tr>' + ''.join('<th scope="col">'+c+'</th>' for c in cabecalho) + '</tr></thead>'
            body = '<tbody>' + ''.join('<tr>' + ''.join('<td>'+inline(c)+'</td>' for c in row) + '</tr>' for row in rows[1:]) + '</tbody>'
            numero_tabela = next(tabelas)
            colunas = ' / '.join(re.sub(r'<[^>]+>', '', c) for c in cabecalho if c)
            nome = f'Tabela {numero_tabela}' + (f' · {colunas}' if colunas else '')
            out.append(f'<div class="tabela" tabindex="0" role="region" aria-label="{nome}">'
                       f'<table>{head}{body}</table></div>')
            continue
        if re.match(r'^(- |\d+\. )', line):
            ordered = bool(re.match(r'^\d+\.', line)); tag = 'ol' if ordered else 'ul'; items = []
            pat = r'^\d+\. ' if ordered else r'^- '
            inicio = int(line.split('.')[0]) if ordered else 1
            atributo = f' start="{inicio}"' if inicio != 1 else ''
            while i < len(lines) and (marca := re.match(pat, lines[i])):
                # Só retire o recuo do item. As quebras internas podem abrir
                # outra lista, uma tabela ou um exemplo de código.
                recuo = marca.end()
                trecho = [lines[i][recuo:]]
                i += 1
                while i < len(lines) and (not lines[i].strip() or lines[i].startswith(' ' * recuo)):
                    trecho.append(lines[i][recuo:])
                    i += 1
                items.append('<li>' + _blocos(trecho, tabelas, item=True) + '</li>')
            out.append(f'<{tag}{atributo}>' + ''.join(items) + f'</{tag}>')
            continue
        # Só o primeiro item de uma lista iniciada em 1 pode interromper
        # um parágrafo. Após uma linha vazia, vale qualquer número inicial.
        para = [line]; i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r'^(### |```| *\||- |0*1\. | *-{3,} *$)', lines[i]):
            para.append(lines[i]); i += 1
        conteudo = inline(' '.join(para))
        out.append(conteudo if item and not out else '<p>' + conteudo + '</p>')
    return '\n'.join(out)


def chapters():
    """Os capítulos, e a recusa de um cabeçalho que não virou capítulo.

    O dígito de `api4` não estava na classe de caracteres do slug, e um `##`
    que a expressão não reconhece não reprova: ele cai no corpo do capítulo
    anterior e é renderizado como parágrafo. A seção inteira da API 4 foi
    publicada assim — presente no HTML, ausente do sumário e da busca.

    Reconhecer dígitos é metade; a outra é o `assert`, que é o que impede a
    próxima forma de slug não prevista de sumir do mesmo jeito.
    """
    source = SOURCE.read_text()
    parts = re.split(r'^## \[(guia|referencia):([a-z0-9-]+)\] (.+)\n', source, flags=re.M)
    capitulos = [(parts[i],parts[i+1],parts[i+2],parts[i+3]) for i in range(1,len(parts),4)]
    cabecalhos = re.findall(r'^## (.*)$', source, flags=re.M)
    assert len(cabecalhos) == len(capitulos), (
        'estes `##` não viraram capítulo e vão sair como parágrafo no meio do '
        'capítulo anterior: '
        + str([c for c in cabecalhos if not re.match(r'\[(guia|referencia):[a-z0-9-]+\] ', c)])
    )
    return capitulos


def para_download(fonte):
    """O Markdown de download, com os títulos de capítulo convencionais.

    **O slug com dígito também.** A classe era `[a-z-]+`, sem os dígitos que
    `chapters()` reconhece desde a API 4: o `## [referencia:api4]` saía no
    download com a etiqueta, e o leitor de Markdown de quem baixou mostrava o
    colchete como título.
    """
    return re.sub(r'^## \[(?:guia|referencia):[a-z0-9-]+\] ', '## ', fonte, flags=re.M)


def generate():
    DEST.mkdir(exist_ok=True)
    entries = chapters()
    panels = []
    for mode,label in [('guia','Guia passo a passo'),('referencia','Referência técnica')]:
        own = [c for c in entries if c[0] == mode]
        tabs = ''.join(f'<a role="tab" id="aba-{mode}-{slug}" aria-controls="artigo-{mode}-{slug}" href="#{mode}/{slug}"><span class="numero">{i:02d}</span>{html.escape(title)}</a>' for i,(_,slug,title,_) in enumerate(own,1))
        articles = []
        for i,(_,slug,title,body) in enumerate(own):
            prev = own[i-1] if i else None
            nxt = own[i+1] if i+1<len(own) else None
            prevlink = f'<a href="#{mode}/{prev[1]}">← {html.escape(prev[2])}</a>' if prev else '<span></span>'
            nextlink = f'<a href="#{mode}/{nxt[1]}">{html.escape(nxt[2])} →</a>' if nxt else '<a href="#referencia/visao">Consultar a referência →</a>' if mode=='guia' else '<a href="#guia/comecar">Voltar ao início →</a>'
            articles.append(
                f'<div role="tabpanel" tabindex="0" aria-labelledby="aba-{mode}-{slug}" id="artigo-{mode}-{slug}" '
                f'data-mode="{mode}" data-slug="{slug}" data-title="{html.escape(title, quote=True)}">'
                f'<article aria-labelledby="aba-{mode}-{slug}"><span id="{mode}/{slug}"></span>'
                f'<p class="coordenada">{label} / {i+1:02d}</p><h2>{html.escape(title)}</h2>{render(body)}'
                f'<nav class="proximo" aria-label="Próximos capítulos">{prevlink}{nextlink}</nav></article></div>')
        panels.append(
            f'<section id="painel-{mode}" role="tabpanel" aria-labelledby="modo-{mode}" class="documentacao">'
            f'<details class="sumario" open><summary>Capítulos</summary><div role="tablist" aria-orientation="vertical" '
            f'aria-label="Capítulos de {label}">{tabs}</div></details><div class="artigos">'
            + ''.join(articles) + '</div></section>')
    page = f'''<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="Aprenda a criar MODs para o SEELE. Guia passo a passo, API 8, 7 e 6, superfícies, contribuições, pedidos, eventos, arquivos, permissões, servidores de jogo, exemplos e publicação. Não recomendado para menores de 18 anos.">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'">
<meta name="theme-color" content="#242F7B">
<title>Criar um MOD · SEELE</title>
<link rel="icon" href="../favicon.ico" sizes="32x32">
<link rel="icon" href="../favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="../apple-touch-icon.png">
<script src="../tema.js"></script>
<link rel="stylesheet" href="../tokens.css">
<link rel="stylesheet" href="../visual.css">
<link rel="stylesheet" href="../faixa-18.css">
<link rel="stylesheet" href="guia.css">
</head>
<body>
{biblioteca.cabecalho('mods', 'conteudo')}
<main id="conteudo" tabindex="-1">
<a class="voltar" href="../#/catalogo">← Catálogo de MODs</a>
<div class="guia-abertura">
  <div>
    <h1 id="titulo-guia">Criar um MOD</h1>
    <p>Crie um contador compartilhado para seu servidor ou consulte a referência técnica da API.</p>
    <small>API 8 (e 7, 6) · Schema 1 · Revisado em 01/11/2026</small>
  </div>
  <div>
    <div class="ferramentas" role="search">
      <input id="buscar-guia" type="search" aria-label="Buscar no guia" autocomplete="off"
             aria-controls="resultados" placeholder="Buscar pedidos, arquivos e erros">
    </div>
    <div class="linha">
      <a href="guia-criacao-mods.md" download>Baixar guia (.md) ↓</a>
      <a href="exemplos/contador.zip" download>Baixar MOD de exemplo (.zip) ↓</a>
    </div>
  </div>
</div>
<noscript><p>Todos os capítulos estão abaixo. Ative o JavaScript para usar a busca e as abas.</p></noscript>
<div role="tablist" aria-label="Modo de leitura" class="modos linha">
  <button type="button" role="tab" id="modo-guia" aria-controls="painel-guia">Guia passo a passo</button>
  <button type="button" role="tab" id="modo-referencia" aria-controls="painel-referencia">Referência técnica</button>
</div>
<section id="resultados" aria-label="Resultados da busca" hidden>
  <h2>Resultados</h2>
  <p id="contagem" role="status"></p>
  <button type="button" id="limpar-busca">Limpar busca</button>
  <div id="lista-resultados"></div>
</section>
{''.join(panels)}
<p class="status-copia" id="status-copia" role="status"></p>
</main>
{biblioteca.rodape(padrao.CREDITOS_MODS.replace('href="', 'href="../'))}
<script type="module" src="../menu.js"></script>
<script type="module" src="guia.js"></script>
</body>
</html>
'''
    for asset in ('guia.css', 'guia.js'):
        version = hashlib.sha256((DEST / asset).read_bytes()).hexdigest()[:12]
        page = page.replace(f'"{asset}"', f'"{asset}?v={version}"')
    (DEST/'index.html').write_text(page)
    # A versão para download usa títulos Markdown convencionais.
    (DEST/'guia-criacao-mods.md').write_text(para_download(SOURCE.read_text()))
    with zipfile.ZipFile(DEST/'exemplos/contador.zip','w',zipfile.ZIP_DEFLATED) as z:
        for rel in ['mod.json','cliente/main.js','servidor/main.js']:
            info=zipfile.ZipInfo(rel,date_time=(2026,9,18,0,0,0)); info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,(DEST/'exemplos/contador'/rel).read_bytes())
    print(f'{len(entries)} capítulos gerados em {DEST}')

if __name__ == '__main__':
    generate()
