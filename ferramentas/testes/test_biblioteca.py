"""Rotas, conteúdo indexado, componentes locais e privacidade do guia de criação."""
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

from ferramentas import gerar_docs

RAIZ = Path(__file__).resolve().parents[2]
DOCS = RAIZ / 'site-docs'
SITE = RAIZ / 'site'
LIVROS = {'livro-v1-minimo.json', 'livro-v1-completo.json'}
EFEITOS = {'faisca-minima.efeito.json', 'geada-completa.efeito.json'}


class Estrutura(HTMLParser):
    def __init__(self, pagina):
        super().__init__()
        self.ids, self.links, self.downloads = set(), set(), set()
        self.scripts = []
        self.feed(pagina.read_text(encoding='utf-8'))

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        assert tag != 'style' and 'style' not in a
        assert not any(k.startswith('on') for k in a)
        if 'id' in a:
            assert a['id'] not in self.ids, a['id']
            self.ids.add(a['id'])
        if tag == 'script':
            self.scripts.append(a['src'])
        if 'download' in a:
            self.downloads.add(a['href'])
        if 'src' in a or (tag == 'link' and a.get('rel') == 'stylesheet'):
            assert not urlsplit(a.get('src') or a['href']).netloc
        for nome in ('href', 'src'):
            if nome in a:
                self.links.add(a[nome])


def test_links_arquivos_fragmentos_e_politica_da_biblioteca():
    paginas = [*DOCS.rglob('*.html'), SITE / 'index.html', SITE / 'guia/index.html']
    estruturas = {p: Estrutura(p) for p in paginas}
    for pagina, estrutura in estruturas.items():
        assert any(s.endswith('tema.js') for s in estrutura.scripts)
        for link in estrutura.links:
            u = urlsplit(link)
            if u.netloc in ('docs.seele.sh', 'mods.seele.sh'):
                pasta = DOCS if u.netloc == 'docs.seele.sh' else SITE
                caminho = pasta / u.path.lstrip('/')
            elif u.scheme:
                assert u.scheme in ('https', 'mailto', 'http'), link
                continue
            else:
                caminho = pagina.parent / u.path if u.path else pagina
            caminho = caminho.resolve()
            if caminho.is_dir():
                caminho /= 'index.html'
            if caminho.parent == SITE and caminho.name in ('catalogo.json', 'revogacoes.json', 'chave.pub'):
                caminho = RAIZ / 'publicado' / caminho.name
            assert caminho.is_file(), (pagina, link)
            if u.fragment and caminho in estruturas:
                if caminho == SITE / 'index.html' and u.fragment.startswith('/'):
                    assert u.fragment in ('/', '/catalogo', '/publicar', '/revogacoes')
                else:
                    assert unquote(u.fragment) in estruturas[caminho].ids, (pagina, link)
        assert {'topo', 'links-principais', 'abrir-menu', 'tema'} <= estrutura.ids
        assert 'conteudo' in estrutura.ids or 'corpo' in estrutura.ids


def test_todas_as_rotas_do_manifesto_continuam_na_busca_e_no_indice():
    indice = (DOCS / 'index.html').read_text(encoding='utf-8')
    bruto = (DOCS / 'busca-indice.js').read_text(encoding='utf-8')
    dados = json.loads(bruto.removeprefix('export default ').removesuffix(';\n'))
    por_url = {pagina['url']: pagina for pagina in dados}
    rotas = {p['slug'] + '/' for p in gerar_docs.paginas()} | {'mods/', 'vinland/', 'entrar-por-convite/'}
    assert len(dados) == len(rotas)
    assert set(por_url) == rotas
    for rota in rotas:
        assert (DOCS / rota / 'index.html').is_file()
        assert 'href="' + rota + '"' in indice, rota
        assert por_url[rota]['texto'].strip()
    assert 'Explorador' in por_url['vinland/']['texto']
    assert 'Ver servidor' in por_url['entrar-por-convite/']['texto']
    assert 'SeeleUI' in por_url['mods/']['texto']
    assert 'Apoie o SEELE' not in por_url['vinland/']['texto']


def test_ancoras_do_indice_e_links_de_entrada():
    inicio = Estrutura(DOCS / 'index.html')
    assert {'comecar', 'servidor-sempre-no-ar', 'conexao-voz-e-video', 'identidade-e-permissoes',
            'mods', 'arquitetura', 'referencias-historicas-1-2', 'referencias-historicas-0-19',
            'referencias-historicas-0-18', 'referencias-historicas-ate-a-0-17-3',
            'referencias-historicas-escritas-para-a-0-16'} <= inicio.ids
    assert {'entrar-por-convite/', 'primeiros-passos/#hospedar', 'mods/', 'vinland/', '#versoes-anteriores'} <= inicio.links
    for slug in ('primeiros-passos', 'usar-a-0-18', 'usar-a-0-19'):
        assert {'instalar', 'hospedar', 'entrar-num-servidor'} <= Estrutura(DOCS / slug / 'index.html').ids
    guia = Estrutura(DOCS / 'mods/index.html')
    assert guia.ids == Estrutura(SITE / 'guia/index.html').ids
    assert 'https://mods.seele.sh/#/catalogo' in guia.links


def test_guia_de_criacao_so_expoe_os_quatro_exemplos_publicos():
    pasta = DOCS / 'vinland'
    pagina = pasta / 'index.html'
    guia = Estrutura(pagina)
    permitidos = {'exemplos/' + n for n in LIVROS | EFEITOS}
    assert guia.downloads == permitidos
    assert {p.relative_to(pasta).as_posix() for p in pasta.rglob('*') if p.is_file()} == permitidos | {'index.html'}
    for rel in permitidos:
        assert (pasta / rel).read_bytes() == (RAIZ / 'docs' / 'vinland' / rel).read_bytes()
        exemplo = json.loads((pasta / rel).read_text(encoding='utf-8'))
        if Path(rel).name in LIVROS:
            assert exemplo['versao'] == 1
    minimo = json.loads((pasta / 'exemplos/livro-v1-minimo.json').read_text(encoding='utf-8'))
    completo = json.loads((pasta / 'exemplos/livro-v1-completo.json').read_text(encoding='utf-8'))
    assert [o['nome'] for o in minimo['origens']] == ['Viajante'] and not minimo.get('poderes')
    assert len(completo['origens']) == 3 and len(completo['poderes']) == 6


def test_guia_de_criacao_tem_aviso_passos_e_formatos_sem_material_interno():
    guia = (DOCS / 'vinland/index.html').read_text(encoding='utf-8')
    assert guia.index('O Vinland chega com o SEELE 2.1.0.') < guia.index('Seu primeiro livro')
    assert 'aria-current="page">Vinland' in guia
    for n in range(1, 7):
        assert f'id="passo-{n}"' in guia
    assert 'href="#outros"' in guia
    for nome in ('Efeitos', 'Imagens', 'Universal VTT', 'Objetos 3D', 'Áudio', 'Importar uma ficha'):
        assert nome in guia
    assert not re.search(r'YouTube|oficina|versão 2|mapa animado|prévia local|sha256|/Users/|[0-9a-f]{12,}|GUIA-FONTE|efeito ligado', guia, re.I)


def test_sem_textos_de_demonstracao_na_interface():
    proibidos = ('Prévia local', 'Dados locais, sem verificação', 'Comparar com os sites atuais',
                 'No computador, abra o Vinland', 'Destino indicado para navegação')
    for pasta in (DOCS, SITE):
        for arquivo in pasta.rglob('*'):
            if arquivo.suffix not in {'.html', '.js'} or 'testes' in arquivo.parts:
                continue
            texto = arquivo.read_text(encoding='utf-8')
            assert not any(t in texto for t in proibidos), arquivo


def test_rotulos_diferentes_em_tabelas_e_paineis_do_guia():
    for arquivo in DOCS.rglob('index.html'):
        pagina = arquivo.read_text(encoding='utf-8')
        assert '<article role="tabpanel"' not in pagina
        if arquivo.parent.name == 'mods':
            assert len(re.findall(r'<div role="tabpanel" tabindex="0"', pagina)) == 29
            continue
        nomes = re.findall(r'role="region" aria-label="([^"]+)"', pagina)
        assert len(nomes) == len(set(nomes)), arquivo
    assert 'id="docs-sumario"' in (DOCS / 'index.html').read_text(encoding='utf-8')
    assert 'id="titulo-catalogo"' in (SITE / 'index.html').read_text(encoding='utf-8')


def test_previa_avisada_e_publicacao_bloqueada_mesmo_sem_fontes_pendentes_no_checkout(tmp_path, monkeypatch):
    import pytest

    # A mesma barreira com uma fonte simulada, inclusive no CI sem checkout externo.
    (tmp_path / 'README.md').write_text('# SEELE', encoding='utf-8')
    fonte = gerar_docs.paginas()[0]
    marca = '<!-- CONDIÇÃO: comprovar antes do lançamento -->'
    monkeypatch.setattr(gerar_docs, 'paginas', lambda: [fonte])
    monkeypatch.setattr(gerar_docs, 'ler_fonte', lambda p, raiz: (marca + '\nPasso em teste.', '', 'novo'))
    pasta = gerar_docs.gerar(tmp_path / 'rascunho', tmp_path)
    texto = (pasta / fonte['slug'] / 'index.html').read_text(encoding='utf-8')
    assert 'PRÉVIA' in (pasta / 'index.html').read_text(encoding='utf-8')
    assert gerar_docs.RASCUNHO[0] in texto and 'comprovar antes do lançamento' in texto
    assert texto.index('AINDA NÃO COMPROVADO') < texto.index('Passo em teste')
    with pytest.raises(SystemExit, match='PRODUÇÃO recusa'):
        gerar_docs.gerar(tmp_path / 'publico', tmp_path, producao=True)
    assert not (tmp_path / 'publico').exists()


def test_a_indicacao_de_idade_esta_no_topo_de_todo_o_catalogo_e_da_documentacao():
    from ferramentas import biblioteca
    from ferramentas.gerar_docs import para_o_indexador
    frase = 'Não recomendado para menores de 18 anos'
    for pagina in ('site/index.html', 'site/guia/index.html', 'publicado/index.html', 'publicado/guia/index.html'):
        texto = (RAIZ / pagina).read_text(encoding='utf-8')
        # Na descrição, na faixa e no rodapé.
        assert texto.count(frase) == 3, pagina
        assert texto.index('class="faixa-18"') < texto.index('id="topo"'), pagina
        assert texto.count('faixa-18.css') == 1, pagina
    guia = (RAIZ / 'site/guia/index.html').read_text(encoding='utf-8')
    assert biblioteca.FAIXA_18 in para_o_indexador(guia)
    for pagina in DOCS.rglob('*.html'):
        texto = pagina.read_text(encoding='utf-8')
        assert texto.count(biblioteca.FAIXA_18) == 1, pagina
        assert texto.index(biblioteca.FAIXA_18) < texto.index('id="topo"'), pagina
        assert texto.count('faixa-18.css') == 1, pagina
    assert frase not in biblioteca.rodape()
