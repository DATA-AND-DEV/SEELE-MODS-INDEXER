"""O cabeçalho e o rodapé comuns (ferramentas/padrao.py) são os mesmos no catálogo, no guia e na documentação."""
import re
from pathlib import Path

from ferramentas import gerar_docs, padrao

RAIZ = Path(__file__).resolve().parents[2]


def test_o_catalogo_traz_o_cabecalho_e_o_rodape_comuns_sem_desvio():
    pagina = (RAIZ / 'site/index.html').read_text(encoding='utf-8')
    assert padrao.cabecalho('mods', 'corpo') in pagina
    assert padrao.rodape(padrao.CREDITOS_MODS) in pagina
    # app.js pula para o conteúdo pelo .pular e mede o cabeçalho pelo #topo.
    assert 'class="proto-pular pular"' in pagina and 'id="topo"' in pagina
    assert '<script type="module" src="menu.js"></script>' in pagina
    assert pagina.index('frequencia.css') > pagina.index('catalogo-visual.css'), 'a folha do padrão vem por último'


def test_o_guia_gerado_herda_o_cabecalho_do_catalogo():
    guia = (RAIZ / 'site/guia/index.html').read_text(encoding='utf-8')
    assert 'href="https://mods.seele.sh/" aria-current="page">Mods' in guia
    assert 'href="mailto:contact@seele.sh"' in guia, 'mailto não ganha ../ na frente'
    assert '../frequencia.css' in guia and '../menu.js' in guia


def test_so_o_link_do_proprio_site_e_marcado():
    for site, dono in (('docs', 'https://docs.seele.sh/'), ('mods', 'https://mods.seele.sh/')):
        html = padrao.cabecalho(site, 'conteudo')
        assert re.findall(r'href="([^"]+)" aria-current="page"', html) == [dono]


def test_a_casca_da_documentacao_usa_o_padrao():
    pagina = gerar_docs.casca('Título', '<p>corpo</p>', '../', 'qualquer')
    assert padrao.cabecalho('docs', 'conteudo') in pagina
    assert padrao.rodape() in pagina
    assert '../frequencia.css' in pagina and '../menu.js' in pagina


def test_a_documentacao_do_guia_marca_docs_e_nao_mods():
    pagina = gerar_docs.para_o_indexador((RAIZ / 'site/guia/index.html').read_text(encoding='utf-8'))
    assert 'href="https://docs.seele.sh/" aria-current="page">Docs' in pagina
    assert 'aria-current="page">Mods' not in pagina
    assert f'href="{gerar_docs.INDEXADOR}/catalogo.json"' in pagina


def test_menu_e_folha_vao_para_a_documentacao():
    for nome in ('frequencia.css', 'menu.js', 'chama.svg'):
        assert nome in gerar_docs.COMPARTILHADOS
        assert (RAIZ / 'site' / nome).is_file()
