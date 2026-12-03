"""Renderiza o guia estático e o Markdown para download, sem dependências externas.

Fonte: docs/guia-criacao-mods.md. Só aceita o subconjunto Markdown usado no guia;
HTML cru é escapado. A saída integra o copytree de site/ do gerador do catálogo.
"""
from pathlib import Path
import html
import hashlib
import re
import shutil
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'docs/guia-criacao-mods.md'
DEST = ROOT / 'site/guia'


def inline(text):
    pattern = r'`([^`]+)`|\[([^\]]+)\]\(([^\s)]+)\)|\*\*([^*]+)\*\*'
    result, last = [], 0
    for m in re.finditer(pattern, text):
        result.append(html.escape(text[last:m.start()]))
        if m[1] is not None:
            result.append('<code>' + html.escape(m[1]) + '</code>')
        elif m[2] is not None:
            href = m[3]
            if not (href.startswith(('https://', 'http://', '../', '#', 'exemplos/'))):
                raise ValueError('Link não permitido: ' + href)
            result.append('<a href="' + html.escape(href, quote=True) + '">' + html.escape(m[2]) + '</a>')
        else:
            # O negrito leva o que a linha leva: código e link dentro dele
            # saíam com as crases e os colchetes à vista.
            result.append('<strong>' + inline(m[4]) + '</strong>')
        last = m.end()
    result.append(html.escape(text[last:]))
    return ''.join(result)


def render(text):
    lines, out, i = text.strip().splitlines(), [], 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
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
        if line.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                cells = [x.strip() for x in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch(r':?-+:?', c) for c in cells): rows.append(cells)
                i += 1
            head = '<thead><tr>' + ''.join('<th scope="col">'+inline(c)+'</th>' for c in rows[0]) + '</tr></thead>'
            body = '<tbody>' + ''.join('<tr>' + ''.join('<td>'+inline(c)+'</td>' for c in row) + '</tr>' for row in rows[1:]) + '</tbody>'
            out.append('<div class="tabela" tabindex="0" role="region" aria-label="Tabela de referência">' + '<table>'+head+body+'</table></div>'); continue
        if re.match(r'^(- |\d+\. )', line):
            ordered = bool(re.match(r'^\d+\.', line)); tag = 'ol' if ordered else 'ul'; items = []
            pat = r'^\d+\. ' if ordered else r'^- '
            while i < len(lines) and re.match(pat, lines[i]):
                items.append('<li>'+inline(re.sub(pat,'',lines[i]))+'</li>'); i += 1
            out.append('<'+tag+'>'+''.join(items)+'</'+tag+'>'); continue
        para = [line]; i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r'^(### |```|\||- |\d+\. )',lines[i]):
            para.append(lines[i]); i += 1
        out.append('<p>'+inline(' '.join(para))+'</p>')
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


def shell():
    """Cabeçalho e rodapé vêm do catálogo; só destinos e busca são adaptados."""
    source = (ROOT / 'site/index.html').read_text()
    header = re.search(r'<header\b.*?</header>', source, re.S)[0]
    header = re.sub(r'\s*<!--.*?-->', '', header, flags=re.S)
    # As telas do catálogo moram no fragmento da página de cima, e `data-ir` é
    # só a marca da tela atual para o app.js de lá, que aqui não roda.
    header = re.sub(r'href="#/([^"]*)"', lambda m: 'href="../' + ('#/' + m[1] if m[1] else '') + '"', header)
    header = re.sub(r' data-ir="[^"]+"', '', header)
    # O cabeçalho comum (ferramentas/padrao.py) só tem links absolutos: o guia mora em mods.seele.sh/guia, e o «Mods»
    # continua marcado como a página atual.
    header = header.replace('src="mascote.svg"', 'src="../mascote.svg"')
    busca = re.search(r'<label class="cabecalho__busca">.*?</label>', source, re.S)[0]
    busca = busca.replace('id="busca"', 'id="buscar-guia" aria-controls="resultados"').replace('Buscar no catálogo', 'Buscar no guia')
    busca = re.sub(r'placeholder="[^"]+"', 'placeholder="Buscar pedidos, arquivos e erros"', busca)
    footer = re.search(r'<footer\b.*?</footer>', source, re.S)[0]
    # Só os caminhos locais sobem um nível; os links absolutos (get.seele.sh) ficam.
    # `mailto:` também é absoluto: só o que não tem esquema sobe.
    footer = re.sub(r'href="(?![a-z][a-z0-9+.-]*:)([^"#]+)"', lambda m:'href="../'+m[1]+'"', footer)
    footer = footer.replace('src="mascote.svg"', 'src="../mascote.svg"')
    return header, busca, footer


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
            articles.append(f'<article role="tabpanel" tabindex="0" aria-labelledby="aba-{mode}-{slug}" id="artigo-{mode}-{slug}" data-mode="{mode}" data-slug="{slug}" data-title="{html.escape(title,quote=True)}"><span id="{mode}/{slug}"></span><p class="coordenada">{label} / {i+1:02d}</p><h2>{html.escape(title)}</h2>{render(body)}<nav class="proximo" aria-label="Próximos capítulos">{prevlink}{nextlink}</nav></article>')
        panels.append(f'<section id="painel-{mode}" role="tabpanel" aria-labelledby="modo-{mode}" class="documentacao"><aside class="sumario"><nav role="tablist" aria-orientation="vertical" aria-label="Capítulos de {label}">{tabs}</nav></aside><div class="artigos">'+''.join(articles)+'</div></section>')
    page = '''<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="Aprenda a criar MODs para o SEELE: guia passo a passo, API 8, 7 e 6, superfícies, contribuições, pedidos, eventos, arquivos, permissões, servidores de jogo, exemplos e publicação.">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'">
<meta name="theme-color" content="#14151b">
<title>SEELE MODS: como criar um MOD</title><link rel="icon" href="../favicon.ico" sizes="32x32"><link rel="icon" href="../favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="../apple-touch-icon.png"><link rel="stylesheet" href="../fontes.css"><link rel="stylesheet" href="../tokens.css"><link rel="stylesheet" href="../casca.css"><link rel="stylesheet" href="guia.css"><link rel="stylesheet" href="../estilo.css"><link rel="stylesheet" href="../visual.css"><link rel="stylesheet" href="../docs-visual.css"><link rel="stylesheet" href="../frequencia.css"></head>
<body class="guia-mods"><div class="pagina"><a class="pular" href="#conteudo">Pular para a documentação</a>
__CABECALHO__
<section class="painel guia-abertura" aria-labelledby="titulo-guia">
  <div class="guia-apresentacao">
    <h1 id="titulo-guia">Criar um MOD</h1>
    <p class="cartao-resumo">Crie um contador compartilhado para seu servidor ou consulte a referência técnica da API.</p>
    <p class="rotulo">API 8 (e 7, 6) · Schema 1 · Revisado em 01/11/2026</p>
  </div>
  <div class="guia-ferramentas">
    <div class="guia-busca">__BUSCA__</div>
    <div class="guia-recursos">
      <a class="botao" href="guia-criacao-mods.md" download>Baixar guia (.md) ↓</a>
      <a class="botao" href="exemplos/contador.zip" download>Baixar MOD de exemplo (.zip) ↓</a>
    </div>
  </div>
</section>
<div class="barra-consulta"><div role="tablist" aria-label="Modo de leitura" class="modos"><button type="button" role="tab" class="botao botao-forte" id="modo-guia" aria-controls="painel-guia">Guia passo a passo</button><button type="button" role="tab" class="botao" id="modo-referencia" aria-controls="painel-referencia">Referência técnica</button></div></div>
<main class="corpo" id="conteudo" tabindex="-1"><section id="resultados" aria-label="Resultados da busca" hidden><h2>Resultados</h2><p id="contagem" role="status"></p><div id="lista-resultados"></div><button type="button" id="limpar-busca" class="botao">Limpar busca</button></section>'''+''.join(panels)+'''</main>
<p class="status-copia" id="status-copia" role="status" aria-live="polite"></p>__RODAPE__
<noscript><p>JavaScript está desativado. O conteúdo completo permanece disponível abaixo dos índices. Busca e abas requerem JavaScript; você também pode baixar o Markdown.</p></noscript></div><script type="module" src="../menu.js"></script><script type="module" src="guia.js"></script></body></html>'''
    header, busca, footer = shell()
    page = page.replace('__CABECALHO__', header).replace('__BUSCA__', busca).replace('__RODAPE__', footer)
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
