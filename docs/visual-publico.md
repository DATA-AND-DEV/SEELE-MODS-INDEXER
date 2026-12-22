# Documentação e catálogo de MODs

A documentação e o catálogo compartilham a navegação, as fontes locais e a paleta. O site de downloads continua independente. A aparência inicial é escura. O arquivo `site/tema.js` lê a escolha de tema por domínio antes das folhas de estilo. Se o navegador impedir a gravação, a troca ainda funciona na página atual.

## Fontes e saídas

| Fonte | Uso |
| --- | --- |
| `ferramentas/biblioteca.py` | Navegação, rodapé e chamada para o Vinland nos dois sites. Reutiliza a marca e os endereços institucionais de `padrao.py`. |
| `site/tokens.css` e `site/visual.css` | Cores, medidas, fontes e controles compartilhados. As licenças estão em `site/fontes/`. |
| `site/index.html` e `site/catalogo-visual.css` | Catálogo, busca, fichas, revogações e publicação. Os testes comparam a marcação estática com os componentes comuns. |
| `site/guia/guia.js` e `site/guia/guia.css` | Capítulos de `docs/guia-criacao-mods.md`, disponíveis em `/guia/` no catálogo e `/mods/` na documentação. |
| `ferramentas/docs_site.json` e `ferramentas/gerar_docs.py` | Índice por tarefa, páginas por assunto, arquivos históricos e busca integral. A montagem registra a proveniência das fontes em `site-docs/fontes.json`. |
| `site/docs.js` e `site/docs-visual.css` | Navegação, busca e apresentação dos guias. As folhas antigas continuam disponíveis nos endereços originais. |
| `docs/entrar-por-convite.html` | Leitura breve baseada em “Entrar num servidor”, de `docs/primeiros-passos.md`. Revise as duas juntas se o fluxo mudar. |
| `docs/vinland/guia.html` e `docs/vinland/exemplos/` | Guia de criação em `/vinland/`. Só os quatro JSON da lista `EXEMPLOS_VINLAND` são copiados. |

O catálogo usa os dados efetivos de cada versão para os cartões e as fichas. `site/previa.js` associa pictogramas locais a Estilo, Mesa e Multiplayer. Outros MODs recebem a inicial do título. Os textos entram no documento por `textContent`. Nenhum pacote fornece HTML, código executável ou imagens para a apresentação do site.

A assinatura do catálogo e a das revogações são conferidas separadamente. Um item com `fora_da_lista` continua acessível pelo endereço da ficha. A lista de revogações continua sendo a referência para retiradas. A busca e os filtros rodam no navegador.

## Validação local

Defina `SEELE_RAIZ` com a cópia das fontes da documentação na revisão aprovada. Para reproduzir o conteúdo atual da série 2.0, use as fontes da 2.0.3 com o histórico das referências antigas. Confira a lista de origens em `fontes.json` depois de gerar.

```sh
python3 -m ferramentas.gerar_guia
python3 -m ferramentas.gerar_docs --producao
python3 -m pytest -q -rs
node --test site/testes/*.test.js
```

A opção `--producao` recusa fontes com condições em aberto. Sem essa opção, o gerador marca a prévia e os documentos que têm ressalvas. O destino padrão é `site-docs/`. Para uma segunda geração, passe um diretório descartável como último argumento. O gerador substitui o diretório indicado.

Para uma prova visual, copie `site/` sem `testes/` para um diretório temporário. Complete essa cópia com os dados existentes de `publicado/`, inclusive os arquivos de assinatura, a chave pública, as listas e os pacotes. Sirva a cópia local em um contexto seguro para que o navegador confira as assinaturas. A publicação e a geração de novas assinaturas são etapas separadas.

A navegação deve continuar funcionando em `#/catalogo`, `#/mod/seele/mesa`, `#/revogacoes`, `#/publicar` e nos dois endereços do guia de MODs. Confira os links das versões antigas e as âncoras internas, o teclado e os dois temas antes de publicar.
