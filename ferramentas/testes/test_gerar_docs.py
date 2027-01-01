"""O site de documentação (docs.seele.sh): montado do guia que existe, com todo link local resolvendo e nada do domínio antigo."""
import re
from pathlib import Path

import json
import os

import pytest

from ferramentas import gerar_docs

SEELE = os.environ.get('SEELE_RAIZ', '')
precisa_do_seele = pytest.mark.skipif(not os.path.isfile(os.path.join(SEELE, 'README.md')), reason='sem SEELE_RAIZ')


@precisa_do_seele
def test_o_site_de_docs_traz_o_guia_os_estilos_e_nenhum_link_local_quebrado(tmp_path):
    destino = gerar_docs.gerar(tmp_path / 'site-docs', SEELE)
    config = json.loads((destino / 'wrangler.jsonc').read_text(encoding='utf-8'))
    assert config['name'] == 'seele-docs'
    assert config['pages_build_output_dir'] == './'
    assert (destino / config['pages_build_output_dir']).resolve() == destino.resolve()
    for arquivo in ['index.html', 'mods/index.html', '_headers', 'casca.css', 'estilo.css', 'tokens.css', 'fontes.css']:
        assert (destino / arquivo).exists(), arquivo
    inicio = (destino / 'inicio/index.html').read_text(encoding='utf-8')
    assert '<img src="marca-cartela.png" alt="SEELE — dois nós e uma ligação" width="440">' in inicio
    assert (destino / 'inicio/marca-cartela.png').read_bytes() == (Path(SEELE) / 'docs/imagens/marca-cartela.png').read_bytes()
    assert '<img ' not in (destino / 'busca-indice.js').read_text(encoding='utf-8')
    for pagina in [destino / 'index.html', destino / 'mods/index.html'] + [destino / p['slug'] / 'index.html' for p in gerar_docs.paginas()]:
        texto = pagina.read_text(encoding='utf-8')
        assert not __import__('re').search(r'href="https?://[a-z.]*seele\.app\.br', texto), f'{pagina} LIGA o domínio aposentado'
        for alvo in re.findall(r'(?:href|src)="([^"#?]+)(?:[?#][^"]*)?"', texto):
            if alvo.startswith(('https://', 'http://', 'mailto:')) or alvo in ('', './'):
                continue
            caminho = (pagina.parent / alvo).resolve()
            assert caminho.exists(), f'{pagina.relative_to(destino)}: o link local «{alvo}» não existe no site de docs'


def test_os_links_do_catalogo_no_guia_apontam_o_indexador():
    pagina = '<a href="../#/publicar">x</a><a href="../catalogo.json">c</a><a href="../chave.pub">k</a><a href="../">h</a>'
    feito = gerar_docs.para_o_indexador(pagina)
    assert 'href="https://mods.seele.sh/#/publicar"' in feito
    assert 'href="https://mods.seele.sh/catalogo.json"' in feito and 'href="https://mods.seele.sh/chave.pub"' in feito
    assert 'href="../"' in feito, 'o link para o início do site de docs mudou'


@precisa_do_seele
def test_toda_pagina_diz_de_onde_veio_e_se_e_atual_ou_historica(tmp_path):
    destino = gerar_docs.gerar(tmp_path / 'site-docs', SEELE)
    fontes = json.loads((destino / 'fontes.json').read_text(encoding='utf-8'))
    assert {f['slug'] for f in fontes} == {p['slug'] for p in gerar_docs.paginas()}
    for p in gerar_docs.paginas():
        texto = (destino / p['slug'] / 'index.html').read_text(encoding='utf-8')
        assert gerar_docs.ESTADOS[p['estado']][0] in texto and p['fonte'] in texto, p['slug']
    # nada de planejamento privado, evidência, quarentena ou log como fonte
    for f in fontes:
        assert not f['fonte'].startswith(('docs/superpowers', 'docs/evidencias', 'spikes/')) and 'incidente' not in f['fonte']
    # as seções pedidas: começar/instalar, conexão/voz/vídeo, identidade/permissões, MODs, arquitetura
    assert {s['titulo'] for s in gerar_docs.manifesto()['secoes']} >= {'Começar', 'Conexão, voz e vídeo', 'Identidade e permissões', 'MODs', 'Arquitetura'}
    # Começar tem só o que vale para a versão atual (o guia e as notas dela); guias anteriores ficam em Referências.
    comecar = next(s for s in gerar_docs.manifesto()['secoes'] if s['titulo'] == 'Começar')
    assert comecar['paginas'] and all(p['estado'] in ('atual', 'novidades', 'versao_019') for p in comecar['paginas']), comecar
    for s in gerar_docs.manifesto()['secoes']:
        if not s['titulo'].startswith('Referências'):
            assert all(p['estado'] != 'historico' for p in s['paginas']), f"página histórica fora de Referências: {s['titulo']}"
    novo = next(p for p in gerar_docs.paginas() if p['slug'] == 'usar-a-0-19')
    antigos = [p for p in gerar_docs.paginas() if p['slug'] in ('usar-a-0-18', 'usar-a-0-17')]
    assert novo['estado'] == 'versao_019' and len(antigos) == 2 and all(p['estado'] == 'historico' for p in antigos)
    assert gerar_docs.manifesto()['guia_de_tarefas'] == novo['slug']
    pagina = (destino / novo['slug'] / 'index.html').read_text(encoding='utf-8')
    assert 'SEELE 0.19' in pagina
    # o caminho rápido aponta âncoras que o guia tem de fato
    for ancora in re.findall(r'href="\.\./usar-a-0-19/#([a-z0-9-]+)"', pagina):
        assert f'id="{ancora}"' in pagina, ancora
    # a proveniência: uma fonte alterada ou nova não é atribuída a um commit como se estivesse nele
    for f in fontes:
        assert f['situacao'] in ('igual', 'alterado', 'novo') and len(f['sha256']) == 64
        if f['situacao'] == 'novo':
            assert f['commit_base'] == ''


def test_um_link_entre_documentos_vira_a_pagina_daqui_ou_so_o_texto():
    slugs = {'docs/adr/0063-a-linha-2-fala-webrtc.md': 'webrtc'}
    feito = gerar_docs.preparar('## Título\n> citado\nVeja [o 0063](adr/0063-a-linha-2-fala-webrtc.md) e [outro](plano.md) e [fora](https://exemplo.br).', 'docs/x.md', slugs)
    assert '### Título' in feito and 'citado' in feito and '> ' not in feito
    assert '[o 0063](../webrtc/)' in feito and 'e outro e' in feito and '[fora](https://exemplo.br)' in feito


def test_a_condicao_vira_aviso_visivel_e_nao_some_com_os_comentarios():
    texto = '> <!-- CONDIÇÃO: medir no Windows -->\n> Isso foi medido no Mac e no Windows.\n\n<!-- um comentário qualquer -->Fim.'
    lista = gerar_docs.condicoes(texto)
    assert lista == ['medir no Windows']
    feito = gerar_docs.avisos_das_condicoes(gerar_docs.gerar_guia.render(gerar_docs.preparar(texto, 'docs/x.md', {})), lista)
    assert 'AINDA NÃO COMPROVADO' in feito and 'medir no Windows' in feito
    assert feito.index('AINDA NÃO COMPROVADO') < feito.index('Isso foi medido'), 'o aviso tem de vir antes da afirmação'
    assert 'um comentário qualquer' not in feito and '@@SEELE-CONDICAO' not in feito
    # uma marca que some no caminho é erro, e não um apagamento silencioso
    with pytest.raises(SystemExit):
        gerar_docs.avisos_das_condicoes('<p>nada</p>', lista)


@precisa_do_seele
def test_pagina_com_condicao_aberta_sai_rascunho_e_a_producao_recusa(tmp_path):
    abertas = {slug: c for slug, c in gerar_docs.abertas(Path(SEELE)).items() if c}
    if not abertas:
        pytest.skip('nenhuma condição aberta nas fontes agora')
    destino = gerar_docs.gerar(tmp_path / 'previa', SEELE)
    fontes = {f['slug']: f for f in json.loads((destino / 'fontes.json').read_text(encoding='utf-8'))}
    for slug, lista in abertas.items():
        pagina = (destino / slug / 'index.html').read_text(encoding='utf-8')
        assert gerar_docs.RASCUNHO[0] in pagina and gerar_docs.ESTADOS['atual'][0] + '.' not in pagina, slug
        assert pagina.count('AINDA NÃO COMPROVADO') == len(lista), slug
        assert fontes[slug]['condicoes_abertas'] == lista
    assert 'PRÉVIA' in (destino / 'index.html').read_text(encoding='utf-8')
    with pytest.raises(SystemExit, match='PRODUÇÃO recusa'):
        gerar_docs.gerar(tmp_path / 'producao', SEELE, producao=True)


def test_marcacao_em_listas_tabelas_e_links_tambem_vale_para_a_busca():
    fonte = """- **Primeira
  linha** e [o `arquivo`](x.md).
  - *Veja* ~~antes~~.

  | assunto | onde mora |
  |---|---|
  | a | `b` |

1. Um `trecho de
   código`.
2. Outro.
---
Fim."""
    corpo = gerar_docs.gerar_guia.render(gerar_docs.preparar(fonte, 'docs/y.md', {'docs/x.md': 'x'}))
    assert '<strong>Primeira linha</strong>' in corpo
    assert '<a href="../x/">o <code>arquivo</code></a>' in corpo
    assert '<ul><li><em>Veja</em> <del>antes</del>.' in corpo
    assert '<th scope="col">assunto</th>' in corpo and '<td><code>b</code></td>' in corpo
    assert '<ol><li>Um <code>trecho de código</code>.</li><li>Outro.</li></ol>' in corpo
    assert '<hr>' in corpo
    texto = gerar_docs.entrada_busca('x', 'Título', 'atual', corpo)['texto']
    assert texto == 'Primeira linha e o arquivo . Veja antes . assunto onde mora a b Um trecho de código . Outro. Fim.'


def test_exemplo_recuado_na_lista_conserva_markdown_e_html_literal():
    fonte = """1. Exemplo:

   ```md
   ---
   **forte** `a` [exemplo](x.md)
   | texto |
   <b>
   ```
2. Fim."""
    corpo = gerar_docs.gerar_guia.render(gerar_docs.preparar(fonte, 'docs/y.md', {}))
    assert '<pre tabindex="0"><code>---\n**forte** `a` [exemplo](x.md)\n| texto |\n&lt;b&gt;</code></pre>' in corpo
    assert '<hr>' not in corpo and '<table>' not in corpo
    assert '<li>Fim.</li></ol>' in corpo


def test_rotulo_da_tabela_e_endereco_em_texto_sem_marcacao():
    feito = gerar_docs.gerar_guia.render('| **antes** | `agora` |\n|---|---|\n\n<https://exemplo.br> e <img>')
    assert 'aria-label="Tabela 1 · antes / agora"' in feito
    assert '<p>https://exemplo.br e &lt;img&gt;</p>' in feito


@precisa_do_seele
def test_docs_sem_marcadores_fora_do_codigo(tmp_path):
    destino = gerar_docs.gerar(tmp_path / 'docs', SEELE)
    bruto = (destino / 'busca-indice.js').read_text(encoding='utf-8')
    indice = json.loads(bruto.removeprefix('export default ').removesuffix(';\n'))
    for entrada in indice:
        rota = entrada['url']
        pagina = (destino / rota / 'index.html').read_text(encoding='utf-8')
        texto = entrada['texto']
        for exemplo in re.findall(r'<code>(.*?)</code>', pagina, re.S):
            literal = gerar_docs.entrada_busca('', '', '', exemplo)['texto']
            if re.search(r'---|\*\*|`|~~', literal):
                texto = texto.replace(literal, '', 1)
        prosa = re.sub(r'<code>.*?</code>', '', pagina, flags=re.S)
        for trecho in (prosa, texto):
            assert not re.search(r'---|\*\*|`|~~|\|\s*:?--|\]\(', trecho), rota
        if rota == 'versoes-lado-a-lado/':
            assert pagina.count('<table>') == 3
            assert '<th scope="col">onde mora</th>' in pagina
        if rota == 'inicio/':
            assert pagina.count('<hr>') == 8


def test_tabela_recuada_fora_de_lista():
    corpo = gerar_docs.gerar_guia.render('Antes\n  | a | b |\n  |---|---|\n  | 1 | 2 |')
    assert '<p>Antes</p>' in corpo
    assert '<td>1</td><td>2</td>' in corpo


def test_comentarios_do_shell_ficam_no_exemplo_e_na_busca():
    exemplo = '# usar o seu\n## Opções\n> arquivo\n# Linux com ufw\nsudo ufw status'
    fonte = f'# Título\n\n```sh\n{exemplo}\n```\n\n## Próximos passos'
    corpo = gerar_docs.gerar_guia.render(gerar_docs.preparar(fonte, 'docs/x.md', {}))
    assert f'<code>{exemplo.replace(">", "&gt;")}</code>' in corpo
    assert 'Título' not in corpo and corpo.endswith('<h3>Próximos passos</h3>')
    assert exemplo.replace('\n', ' ') in gerar_docs.entrada_busca('x', '', '', corpo)['texto']


@pytest.mark.parametrize('numero, frase', [('443', 'A página chama'), ('0031', 'O 0031 continua')])
def test_numero_no_meio_do_paragrafo_nao_abre_lista(numero, frase):
    fonte = f'Antes do\n{numero}. {frase}\naqui.'
    corpo = gerar_docs.gerar_guia.render(gerar_docs.preparar(fonte, 'docs/x.md', {}))
    assert corpo == f'<p>Antes do {numero}. {frase} aqui.</p>'
    assert gerar_docs.entrada_busca('x', '', '', corpo)['texto'] == fonte.replace('\n', ' ')


def test_lista_numerada_pode_interromper_com_um_ou_comecar_em_outro_numero_apos_linha_vazia():
    fonte = 'Passos\n1. Um\n2. Dois\n\nRetome\n\n3. Três\n4. Quatro'
    assert gerar_docs.gerar_guia.render(fonte) == (
        '<p>Passos</p>\n<ol><li>Um</li><li>Dois</li></ol>\n'
        '<p>Retome</p>\n<ol start="3"><li>Três</li><li>Quatro</li></ol>')
