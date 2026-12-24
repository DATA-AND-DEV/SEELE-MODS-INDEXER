"""Componentes da documentação e do catálogo, independentes da página de downloads."""
from ferramentas import padrao

DOCS = 'https://docs.seele.sh/'
MODS = 'https://mods.seele.sh/'
VINLAND = DOCS + 'vinland/'
CHAMA = padrao.CHAMA_CABECALHO.replace('width="36" height="36"', 'width="32" height="32"')


# A indicação de idade do catálogo: as palavras são as do get.seele.sh. A documentação
# diz isso no texto da página inicial dela, e fica como está.
FAIXA_18 = ('<aside class="faixa-18" aria-label="Indicação de idade"><p><b>18+</b><span><strong>Feito para adultos e grupos '
            'privados.</strong> Não recomendado para menores de 18 anos.</span></p></aside>\n')
IDADE_NO_RODAPE = ' · Não recomendado para menores de 18 anos'


def cabecalho(secao: str, alvo: str) -> str:
    catalogo = '#/catalogo' if alvo == 'corpo' else MODS + '#/catalogo'
    links = (('docs', DOCS, 'Documentação'), ('mods', catalogo, 'MODs'), ('vinland', VINLAND, 'Vinland'))
    itens = ''.join(f'<a href="{url}"' + (' aria-current="page"' if nome == secao else '') + f'>{texto}</a>'
                    for nome, url, texto in links)
    return f'''<a class="pular" href="#{alvo}">Pular para o conteúdo</a>
{FAIXA_18 if secao == 'mods' else ''}<header id="topo">
  <a class="marca" href="https://get.seele.sh/" aria-label="SEELE, início">{CHAMA}{padrao.NOME}</a>
  <nav id="links-principais" aria-label="Navegação principal">{itens}</nav>
  <button type="button" id="tema" hidden>☼ Claro</button>
</header>'''


def rodape(creditos_extra: str = '') -> str:
    # Só o catálogo traz os arquivos dele no rodapé, e só ele leva a indicação de idade.
    idade = IDADE_NO_RODAPE if creditos_extra else ''
    if creditos_extra:
        creditos_extra = '    ' + creditos_extra
    grupos = ''.join(f'<div><h2>{titulo}</h2>' + ''.join(f'<a href="{url}">{nome}</a>' for nome, url in links) + '</div>'
                     for titulo, links in padrao.RODAPE)
    return f'''<footer class="rodape">
  <div class="distribuir">
    <span>SEELE 2.0 · AGPL-3.0-only{idade}</span>
    <nav class="linha" aria-label="Acessar o SEELE">
      <a class="proto-conta" href="https://seele.sh/">Abrir no navegador</a>
      <a href="https://get.seele.sh/downloads/">Baixar <span aria-hidden="true">↓</span></a>
    </nav>
  </div>
  <div class="distribuir">
    <details><summary>Mais sobre o SEELE</summary>
      <nav class="institucional" aria-label="Links institucionais">{grupos}</nav>
      <a href="https://get.seele.sh/#recursos">Recursos do SEELE</a>
    </details>
{creditos_extra}
  </div>
</footer>'''


def chamada_vinland() -> str:
    return f'''<section class="chamada distribuir">
  <div><small>VINLAND / CRIAÇÃO</small>
    <h2>Crie seu primeiro livro de regras</h2>
    <p>Baixe um exemplo, mude uma origem e teste o resultado no Vinland.</p>
  </div>
  <a class="acao" href="{VINLAND}">Abrir guia do Vinland <span aria-hidden="true">→</span></a>
</section>'''
