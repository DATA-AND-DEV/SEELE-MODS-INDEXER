"""O catálogo, a documentação e os dois endereços do guia usam a mesma navegação."""
import re
from pathlib import Path

from ferramentas import biblioteca, gerar_docs, padrao

RAIZ = Path(__file__).resolve().parents[2]


def test_o_catalogo_traz_o_cabecalho_e_o_rodape_comuns_sem_desvio():
    pagina = (RAIZ / 'site/index.html').read_text(encoding='utf-8')
    assert biblioteca.cabecalho('mods', 'corpo') in pagina
    assert biblioteca.rodape(padrao.CREDITOS_MODS) in pagina
    assert biblioteca.chamada_vinland() in pagina
    assert 'class="pular" href="#corpo"' in pagina and 'id="topo"' in pagina
    assert '<script type="module" src="menu.js"></script>' in pagina
    assert pagina.index('tokens.css') < pagina.index('visual.css') < pagina.index('catalogo-visual.css')
    assert 'frequencia.css' not in pagina


def test_o_guia_gerado_herda_o_cabecalho_do_catalogo():
    guia = (RAIZ / 'site/guia/index.html').read_text(encoding='utf-8')
    assert biblioteca.cabecalho('mods', 'conteudo') in guia
    assert 'href="mailto:contact@seele.sh"' in guia, 'mailto não ganha ../ na frente'
    assert '../visual.css' in guia and '../menu.js' in guia and '../tema.js' in guia
    assert 'href="../#/catalogo"' in guia


def test_so_o_link_do_proprio_site_e_marcado():
    for site, dono in [('docs', biblioteca.DOCS), ('mods', biblioteca.MODS + '#/catalogo'), ('vinland', biblioteca.VINLAND)]:
        html = biblioteca.cabecalho(site, 'conteudo')
        assert re.findall(r'href="([^"]+)" aria-current="page"', html) == [dono]


def test_a_casca_da_documentacao_usa_o_padrao():
    pagina = gerar_docs.casca('Título', '<p>corpo</p>', '../', 'qualquer')
    assert biblioteca.cabecalho('docs', 'conteudo') in pagina
    assert biblioteca.rodape() in pagina
    assert '../visual.css' in pagina and '../menu.js' in pagina and '../tema.js' in pagina


def test_a_documentacao_do_guia_marca_docs_e_nao_mods():
    pagina = gerar_docs.para_o_indexador((RAIZ / 'site/guia/index.html').read_text(encoding='utf-8'))
    assert biblioteca.cabecalho('docs', 'conteudo') in pagina
    assert 'aria-current="page">MODs' not in pagina
    assert f'href="{gerar_docs.INDEXADOR}/catalogo.json"' in pagina


def test_menu_e_folha_vao_para_a_documentacao():
    for nome in ('visual.css', 'tokens.css', 'menu.js', 'tema.js', 'chama.svg', 'faixa-18.css', 'marca.svg', 'marca-noturna.svg'):
        assert nome in gerar_docs.COMPARTILHADOS
        fonte = (RAIZ / 'site' / nome).read_bytes()
        for destino in ('site-docs', 'publicado'):
            assert (RAIZ / destino / nome).read_bytes() == fonte, (destino, nome)


def test_a_navegacao_de_downloads_continua_separada_e_os_enderecos_continuam_disponiveis():
    for site in ['docs', 'mods']:
        anterior = padrao.cabecalho(site, 'conteudo') + padrao.rodape()
        atual = biblioteca.cabecalho(site, 'conteudo') + biblioteca.rodape()
        assert 'width="36" height="36"' in anterior and 'id="tema"' not in anterior
        assert 'class="marca"' in atual and 'id="tema"' in atual
        assert set(re.findall(r'href="([^"]+)"', anterior)) <= set(re.findall(r'href="([^"]+)"', atual))
