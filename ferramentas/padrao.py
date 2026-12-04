"""O cabeçalho e o rodapé comuns de get.seele.sh, docs.seele.sh e mods.seele.sh (direção Frequência).

Fonte: SEELE-SITE, `src/componentes/Cabecalho.tsx` e `Rodape.tsx` (o padrão dos três sites). Os links para o get são
absolutos, e o do próprio site leva `aria-current="page"`. A Chama é SVG embutido e parado: 36 px com olhos em ponto no
cabeçalho, 44 px com o rosto completo no rodapé. O menu do celular é `menu.js` (a CSP daqui não aceita script embutido).
O mesmo `menu.js` lê o cookie `seele_logado=1` que o get escreve com `Domain=.seele.sh` ao entrar no painel, e troca o
«Abrir no navegador» por «Meu painel» (o HTML daqui fica o de quem não entrou: a troca é do navegador).

`site/index.html` traz este mesmo HTML escrito à mão (é uma página estática); `test_padrao.py` reprova se divergirem.
O CSS é `site/frequencia.css`.
"""

_CORPO = ('<g transform="translate(32 32) scale(1.148) translate(-32 -33)"><path fill="#E0560F" d="M13.5 36C13 28 17.5 22 22 '
          '17c2.5-3 3.5-6 3-10 4.5 3 7 7.5 7.5 12C34 14 38 9.5 44 6c-1 5 0 9 2.5 13 3 4.5 5 10 4 17Z"/><ellipse fill="#E0560F" '
          'cx="32" cy="42" rx="20" ry="18"/>')
_PONTOS = '<circle fill="#1C1410" cx="25.8" cy="42.1" r="4.1"/><circle fill="#1C1410" cx="38.8" cy="42.1" r="4.1"/>'
_ROSTO = ('<ellipse fill="#FFF8EF" cx="25.5" cy="43" rx="4.4" ry="5.2"/><circle fill="#1C1410" cx="25.8" cy="42.1" r="2.3"/>'
          '<circle fill="#FFF8EF" cx="24.926" cy="41.134" r=".782"/><ellipse fill="#FFF8EF" cx="38.5" cy="43" rx="4.4" ry="5.2"/>'
          '<circle fill="#1C1410" cx="38.8" cy="42.1" r="2.3"/><circle fill="#FFF8EF" cx="37.926" cy="41.134" r=".782"/>')
CHAMA_CABECALHO = f'<svg class="marca-chama" viewBox="0 0 64 64" width="36" height="36" aria-hidden="true" focusable="false">{_CORPO}{_PONTOS}</g></svg>'
CHAMA_RODAPE = f'<svg class="marca-chama" viewBox="0 0 64 64" width="44" height="44" aria-hidden="true" focusable="false">{_CORPO}{_ROSTO}</g></svg>'
NOME = '<span class="dupla-nome">SEE<span>LE</span></span>'

LINKS = [
    ('Recursos', 'https://get.seele.sh/#recursos', None),
    ('Planos', 'https://get.seele.sh/planos/', None),
    ('Docs', 'https://docs.seele.sh/', 'docs'),
    ('Mods', 'https://mods.seele.sh/', 'mods'),
    ('Dúvidas', 'https://get.seele.sh/duvidas/', None),
]

RODAPE = [
    ('Produto', [('Downloads', 'https://get.seele.sh/downloads/'), ('SEELE no navegador', 'https://seele.sh/'),
                 ('Planos', 'https://get.seele.sh/planos/'), ('Servidor na VPS', 'https://get.seele.sh/servidor-na-vps/'),
                 ('Empresas', 'https://get.seele.sh/empresas/')]),
    ('Projeto', [('Documentação', 'https://docs.seele.sh/'), ('Catálogo de Mods', 'https://mods.seele.sh/'),
                 ('Premium (em breve)', 'https://get.seele.sh/premium/'), ('Apoie o SEELE', 'https://get.seele.sh/#apoie'),
                 ('Vídeo da versão anterior', 'https://get.seele.sh/video/seele-em-2min.mp4')]),
    ('Ajuda', [('Dúvidas', 'https://get.seele.sh/duvidas/'), ('Conta', 'https://get.seele.sh/conta/'),
               ('Privacidade', 'https://get.seele.sh/privacidade/'), ('Escreva para o SEELE', 'mailto:contact@seele.sh')]),
]


def cabecalho(site: str, alvo_pular: str, texto_pular: str = 'Pular para o conteúdo') -> str:
    """O cabeçalho comum. `site` é 'docs' ou 'mods' (o link que leva aria-current)."""
    links = ''.join(f'<a href="{url}"' + (' aria-current="page"' if dono == site else '') + f'>{nome}</a>' for nome, url, dono in LINKS)
    return (f'<a class="proto-pular pular" href="#{alvo_pular}">{texto_pular}</a>\n'
            '<header class="proto-header" id="topo">\n<div class="proto-nav">\n'
            f'<a class="proto-marca" href="https://get.seele.sh/" aria-label="SEELE, início">{CHAMA_CABECALHO}{NOME}</a>\n'
            '<button type="button" class="proto-menu" aria-expanded="false" aria-controls="links-principais">Menu</button>\n'
            f'<nav id="links-principais" aria-label="Navegação principal">{links}</nav>\n'
            '<a class="proto-conta" href="https://seele.sh/">Abrir no navegador</a>\n'
            '<a class="proto-download" href="https://get.seele.sh/downloads/">Baixar <span aria-hidden="true">↓</span></a>\n'
            '</div>\n</header>')


def rodape(creditos_extra: str = '') -> str:
    """O rodapé comum. `creditos_extra` entra à direita da linha de créditos (os arquivos do catálogo, no mods)."""
    grupos = ''.join(f'<div><h2>{titulo}</h2>' + ''.join(f'<a href="{url}">{nome}</a>' for nome, url in links) + '</div>'
                     for titulo, links in RODAPE)
    return ('<footer class="proto-footer">\n<div class="proto-footgrid">\n'
            f'<div><a class="proto-marca" href="https://get.seele.sh/" aria-label="SEELE, início">{CHAMA_RODAPE}{NOME}</a>'
            '<p>Voz, tela e mensagens em grupo.</p></div>\n'
            f'{grupos}\n</div>\n'
            f'<div class="proto-creditos"><span>SEELE 2.0 · AGPL-3.0-only</span>{creditos_extra}</div>\n'
            '</footer>')


# Os arquivos que quem desconfia pode conferir à mão: ficam no rodapé do catálogo, como antes.
CREDITOS_MODS = ('<nav aria-label="Arquivos do catálogo"><a href="chave.pub">Chave pública</a><a href="catalogo.json">catalogo.json</a>'
                 '<a href="revogacoes.json">revogacoes.json</a></nav>')
