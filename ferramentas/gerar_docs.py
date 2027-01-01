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

from ferramentas import biblioteca, gerar_guia

RAIZ = Path(__file__).resolve().parents[1]
SITE = RAIZ / 'site'
INDEXADOR = 'https://mods.seele.sh'
EXEMPLOS_VINLAND = (
    'livro-v1-minimo.json', 'livro-v1-completo.json',
    'faisca-minima.efeito.json', 'geada-completa.efeito.json',
)
COMPARTILHADOS = ['casca.css', 'estilo.css', 'tokens.css', 'fontes.css', 'fontes', 'mascote.svg',
                  'favicon.ico', 'favicon.svg', 'apple-touch-icon.png', 'docs.css', 'docs.js', 'visual.css', 'docs-visual.css',
                  'frequencia.css', 'menu.js', 'tema.js', 'chama.svg', 'faixa-18.css', 'marca.svg', 'marca-noturna.svg']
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
    # Preserva a descrição e os créditos de Docs. A faixa no topo é comum aos dois sites.
    pagina = pagina.replace(' Não recomendado para menores de 18 anos.">', '">', 1)
    pagina = pagina.replace(biblioteca.IDADE_NO_RODAPE, '')
    return pagina.replace(biblioteca.cabecalho('mods', 'conteudo'), biblioteca.cabecalho('docs', 'conteudo'))


MANIFESTO = Path(__file__).with_name('docs_site.json')
ESTADOS = {
    'atual': ('GUIA DE USO', 'Instruções para a versão indicada.'),
    'novidades': ('NOTAS DA VERSÃO', 'O que mudou, como foi publicado nas notas da versão.'),
    'proposta': ('DECISÃO PROPOSTA', 'Registro de arquitetura ainda com status «proposto» no repositório. O que já saiu está nas notas da versão.'),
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


def cartela_do_readme(texto: str, raiz_seele: Path, pasta: Path) -> tuple[str, str]:
    """Só a cartela local da abertura. O restante do HTML continua escapado pelo renderizador."""
    linha, _, restante = texto.partition('\n')
    marca = re.fullmatch(r'<img src="docs/imagens/marca-cartela\.png" alt="([^"]*)" width="440">', linha)
    if not marca:
        return '', texto
    shutil.copyfile(raiz_seele / 'docs/imagens/marca-cartela.png', pasta / 'marca-cartela.png')
    alt = html.escape(html.unescape(marca[1]))
    return f'<p><img src="marca-cartela.png" alt="{alt}" width="440"></p>\n', restante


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
    # Links e imagens dentro de exemplos são literais, inclusive nas listas.
    partes = re.split(r'(^ *```[^\n]*\n.*?^ *``` *$)', texto, flags=re.M | re.S)
    for i in range(0, len(partes), 2):
        prosa = re.sub(r'!\[([^\]]*)\]\([^)]*\)', r'\1', partes[i])
        partes[i] = re.sub(r'\[([^\]]+)\]\(([^\s)]+)\)', ligar, prosa)
    return ''.join(partes)


def atalho(destino: str, texto: str) -> str:
    return (f'<a class="atalho" href="{html.escape(destino)}">{html.escape(texto)}'
            '<span aria-hidden="true">→</span></a>')


BUSCA = '''<div class="ferramentas" role="search">
  <input type="search" id="docs-busca" aria-label="Buscar nos guias" placeholder="Buscar nos guias"
         autocomplete="off" aria-controls="busca-resultados" aria-keyshortcuts="/">
  <button type="button" id="limpar-busca" hidden>Limpar</button>
</div>
<p id="busca-status" role="status"></p>
<nav id="busca-resultados" aria-label="Resultados da busca" hidden><ul></ul></nav>'''


def casca(titulo: str, corpo: str, raiz: str, slug: str = '') -> str:
    secao = 'vinland' if slug == 'vinland' else 'docs'
    voltar = '<a class="voltar" href="../"><span aria-hidden="true">←</span> Documentação</a>' if raiz else ''
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#242F7B">
<title>{html.escape(titulo)} · Documentação do SEELE</title>
<script src="{raiz}tema.js"></script>
<link rel="icon" href="{raiz}favicon.svg" type="image/svg+xml">
<link rel="icon" href="{raiz}favicon.ico" sizes="32x32">
<link rel="apple-touch-icon" href="{raiz}apple-touch-icon.png">
<link rel="stylesheet" href="{raiz}tokens.css">
<link rel="stylesheet" href="{raiz}visual.css">
<link rel="stylesheet" href="{raiz}faixa-18.css">
<link rel="stylesheet" href="{raiz}docs-visual.css">
</head>
<body>
{biblioteca.cabecalho(secao, 'conteudo')}
<main id="conteudo" tabindex="-1">
{voltar}
{corpo}
</main>
{biblioteca.rodape()}
<script type="module" src="{raiz}menu.js"></script>
<script type="module" src="{raiz}docs.js"></script>
</body>
</html>
"""


def com_ancoras(corpo: str) -> tuple[str, str]:
    """Mantém os fragmentos publicados, inclusive os sufixos dos títulos repetidos."""
    vistos = set()
    links = []

    def ancora(m):
        texto = re.sub(r'<[^>]+>', '', m[2])
        sem_acentos = unicodedata.normalize('NFKD', texto).encode('ascii', 'ignore').decode().lower()
        base = nome = re.sub(r'[^a-z0-9]+', '-', sem_acentos).strip('-') or 'secao'
        i = 2
        while nome in vistos:
            nome = f'{base}-{i}'
            i += 1
        vistos.add(nome)
        links.append(f'<a href="#{nome}">{texto}</a>')
        # Os títulos das fontes em Markdown vêm todos no mesmo nível abaixo do h1.
        return f'<h2 id="{nome}" tabindex="-1">{m[2]}</h2>'

    artigo = re.sub(r'<h([23])>(.*?)</h\1>', ancora, corpo)
    return artigo, ''.join(links)


def artigo(p: dict, aviso: str, corpo: str) -> str:
    texto, links = com_ancoras(corpo)
    sumario = (f'<details class="sumario"><summary>Nesta página</summary>'
               f'<nav id="docs-sumario" aria-label="Nesta página">{links}</nav></details>') if links else ''
    slug = p['slug']
    if slug in (manifesto()['guia_de_tarefas'], 'usar-a-0-18'):
        tarefas = [('instalar', 'Versão e instalação'), ('conversar-pelo-codigo', 'Chamar pelo código'),
                   ('amigos-e-contatos', 'Amigos e contatos'), ('entrar-num-servidor', 'Entrar em um servidor'),
                   ('hospedar', 'Hospedar um espaço'), ('voz-e-tela', 'Ajustar voz e tela')]
        if slug == manifesto()['guia_de_tarefas']:
            tarefas.append(('jogos-multiplayer-api-8', 'Jogos multiplayer'))
        destinos = [(f'../{slug}/#{chave}', nome) for chave, nome in tarefas]
    else:
        destinos = [(f'../{outro["slug"]}/', outro['titulo']) for outro in paginas()
                    if outro['secao'] == p['secao'] and outro['slug'] != slug]
        if slug == 'primeiros-passos':
            destinos.insert(0, ('../entrar-por-convite/', 'Entrar por convite'))
        if slug == 'api-dos-mods':
            destinos.insert(0, ('../mods/', 'Criar um MOD'))
    destinos.append(('../', 'Todos os guias'))
    sugeridos = ''.join(atalho(url, nome) for url, nome in destinos)
    return f'''<div class="leitura">
<article class="docs-artigo">
  <span class="categoria">{html.escape(p["secao"].upper())}</span>
  <h1>{html.escape(p["titulo"])}</h1>
  {aviso}
{sumario}
  {texto}
</article>
<aside class="painel relacionados">
  {BUSCA}
  <h2>Continue lendo</h2>
  {sugeridos}
</aside>
</div>'''


def pagina_inicial(pendentes: dict[str, list[str]] | None = None) -> str:
    pendentes = pendentes or {}
    dados = manifesto()

    def estado(p):
        return RASCUNHO[0] if p['slug'] in pendentes else ESTADOS[p['estado']][0]

    atuais, anteriores = [], []
    for secao in dados['secoes']:
        lista = anteriores if all(p.get('revisao') for p in secao['paginas']) else atuais
        paginas_da_secao = ''.join(
            f'<a href="{p["slug"]}/"><span>{html.escape(p["titulo"])}</span><small>{estado(p)}</small></a>'
            for p in secao['paginas'])
        lista.append(f'<section><h2>{html.escape(secao["titulo"])}</h2>{paginas_da_secao}</section>')
    grupos, _ = com_ancoras(''.join(atuais))
    historico, _ = com_ancoras(''.join(anteriores))
    previa = ('<aside class="painel aviso condicao" role="note"><p><strong>PRÉVIA.</strong> Há páginas com afirmações ainda não '
              'comprovadas (marcadas RASCUNHO). Esta montagem não é a de produção.</p></aside>') if pendentes else ''
    tarefas = ''.join(atalho(item['url'], item['titulo']) for item in dados['tarefas'])
    corpo = f'''<div class="indice">
<nav class="arvore" aria-label="Documentação">
  <span class="categoria">Documentação</span>
  <a class="atual" href="./" aria-current="page">Visão geral</a>
  <a href="primeiros-passos/">Primeiros passos</a>
  <span class="categoria">Criação</span>
  <a href="{INDEXADOR}/#/catalogo">Catálogo de MODs</a>
  <a href="mods/">Criar um MOD</a>
  <a href="vinland/">Guia do Vinland</a>
  <span class="categoria">Consulta</span>
  <a href="#versoes-anteriores">Versões anteriores</a>
</nav>
<div>
  <h1>Documentação</h1>
  <p>Encontre um guia para conversar, hospedar ou criar.</p>
  <aside class="painel aviso" id="para-quem-e" aria-label="Para quem é o SEELE"><p><strong>Feito para adultos e grupos privados.</strong> Não é recomendado para menores de 18 anos. Só entra quem é chamado: não existe lista nem busca de servidores.</p><p>Quem hospeda aprova quem entra, dá permissões, apaga mensagens, expulsa e bane. É proibido usar o SEELE para explorar, aliciar ou expor crianças e adolescentes. Alguém em perigo: ligue 190. Violência contra criança ou adolescente: Disque 100.</p></aside>
{previa}
  {BUSCA}
  <nav class="tarefas" id="docs-sumario" aria-label="Por tarefa">{tarefas}</nav>
  {biblioteca.chamada_vinland()}
  <nav class="atalhos-moveis" aria-label="Mais guias">
    {atalho('primeiros-passos/', 'Primeiros passos')}
    {atalho(INDEXADOR + '/#/catalogo', 'Catálogo de MODs')}
  </nav>
  <details class="colecao" id="por-assunto"><summary>Todos os assuntos</summary>
    {grupos}
    <a href="https://github.com/DATA-AND-DEV/SEELE-RELEASES/releases/tag/v2.0.0">SEELE 2.0.0 · notas e downloads ↗</a>
  </details>
  <details class="colecao" id="versoes-anteriores"><summary>Versões anteriores</summary>
    {historico}
  </details>
</div>
</div>'''
    return casca('Início', corpo, '')


def entrada_busca(slug: str, titulo: str, estado: str, corpo: str) -> dict:
    texto = html.unescape(re.sub(r'<[^>]+>', ' ', corpo))
    return {'url': slug + '/', 'titulo': titulo, 'estado': estado, 'texto': ' '.join(texto.split())}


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
    fontes, indice_busca = [], []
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
        pasta = destino / p['slug']
        pasta.mkdir()
        abertura = ''
        if p['fonte'] == 'README.md' and repositorio == 'SEELE':
            abertura, texto = cartela_do_readme(texto, raiz_seele, pasta)
        conteudo = abertura + avisos_das_condicoes(gerar_guia.render(preparar(texto, p['fonte'], slugs)), dela)
        corpo = artigo(p, aviso, conteudo)
        indice_busca.append(entrada_busca(p['slug'], p['titulo'], rotulo, aviso + conteudo))
        (pasta / 'index.html').write_text(casca(p['titulo'], corpo, '../', p['slug']), encoding='utf-8')
        fontes.append({'slug': p['slug'], 'repositorio': repositorio, 'fonte': p['fonte'], 'commit_base': commit, 'situacao': situacao,
                       'estado': p['estado'], 'sha256': sha, 'condicoes_abertas': dela})
    guia_html = indice.read_text(encoding='utf-8').split('<main', 1)[1].split('>', 1)[1].split('</main>', 1)[0]
    indice_busca.append(entrada_busca('mods', 'Criar um MOD', 'GUIA DA API', guia_html))
    for slug, titulo, origem, estado in [
        ('entrar-por-convite', 'Entrar por convite', 'entrar-por-convite.html', 'PRIMEIROS PASSOS'),
        ('vinland', 'Guia de criação para o Vinland', 'vinland/guia.html', 'VINLAND'),
    ]:
        corpo = (RAIZ / 'docs' / origem).read_text(encoding='utf-8')
        (destino / slug).mkdir()
        (destino / slug / 'index.html').write_text(casca(titulo, corpo, '../', slug), encoding='utf-8')
        indice_busca.append(entrada_busca(slug, titulo, estado, corpo.split('</article>', 1)[0]))
    # A pasta de trabalho pode conter outros exemplos. Só estes quatro são públicos.
    exemplos = destino / 'vinland' / 'exemplos'
    exemplos.mkdir()
    for nome in EXEMPLOS_VINLAND:
        shutil.copyfile(RAIZ / 'docs' / 'vinland' / 'exemplos' / nome, exemplos / nome)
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
