"""Regressão de navegador, separada do gerador e da assinatura.

Execute python3 site/testes/carregamento.py com Playwright, Chromium e WebKit.
"""
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parents[2]
TELA = {"width": 390, "height": 844}


def abrir(navegador, site, caminho, javascript=True, sem_revogacoes=False):
    pagina = navegador.new_page(viewport=TELA, java_script_enabled=javascript)
    pagina.set_default_timeout(5000)
    pendente = []

    def servir(rota):
        nome = urlsplit(rota.request.url).path.lstrip("/")
        if sem_revogacoes and nome == "revogacoes.json":
            rota.abort()
            return
        if nome == "menu.js":
            # Segura só este módulo para observar o primeiro layout sem depender do relógio.
            pendente.append(rota)
            return
        arquivo = site / nome
        rota.fulfill(path=arquivo / "index.html" if arquivo.is_dir() else arquivo)

    pagina.route("http://localhost/**", servir)
    url = "http://localhost/" + caminho
    if javascript:
        with pagina.expect_request("http://localhost/menu.js"):
            pagina.goto(url, wait_until="commit")
    else:
        pagina.goto(url)
    pagina.locator("main").wait_for()
    return pagina, pendente


def conferir(navegador, site, caminho):
    pagina, pendente = abrir(navegador, site, caminho)
    menu = pagina.locator("#abrir-menu")
    links = pagina.locator("#links-principais")
    aberto = links.is_visible()
    antes = pagina.locator("main").bounding_box()["y"]
    x = menu.evaluate("el => el.getBoundingClientRect().x")
    pendente.pop().fulfill(path=site / "menu.js")
    pagina.wait_for_load_state()
    assert not aberto, f"/{caminho}: o menu apareceu aberto durante a carga"
    assert menu.is_visible() and not links.is_visible()
    assert pagina.locator("main").bounding_box()["y"] == antes, caminho
    assert menu.bounding_box()["x"] == x, caminho
    menu.click()
    assert links.is_visible()
    pagina.keyboard.press("Escape")
    assert not links.is_visible()
    pagina.close()

    pagina, _ = abrir(navegador, site, caminho, javascript=False)
    assert pagina.locator("#links-principais a").first.is_visible()
    assert not pagina.locator("#abrir-menu").is_visible()
    pagina.close()


def conferir_tabelas(navegador):
    pagina, _ = abrir(navegador, RAIZ / "site-docs", "como-se-faz-um-mod/", javascript=False)
    campo = pagina.locator("td:first-child code").get_by_text("client", exact=True)
    for largura in (390, 1440):
        pagina.set_viewport_size({"width": largura, "height": 900})
        pagina.evaluate("document.fonts.ready")
        assert campo.evaluate("el => el.getClientRects().length === 1"), largura
        assert pagina.evaluate("document.documentElement.scrollWidth <= innerWidth"), largura
        assert pagina.locator(".tabela").evaluate_all("""tabelas => tabelas.every(el =>
            el.scrollWidth <= el.clientWidth || (innerWidth === 390 && getComputedStyle(el).overflowX === 'auto')
        )"""), largura
    pagina.close()


def conferir_impressao(navegador):
    pagina, pendente = abrir(navegador, RAIZ / "publicado", "", sem_revogacoes=True)
    pendente.pop().fulfill(path=RAIZ / "publicado/menu.js")
    acao = pagina.locator("#consulta .acao")
    alerta = pagina.locator('.alerta[data-estado="indisponivel"]')
    selo = pagina.locator('.selo[data-nivel="oficial"]').first
    for tema in ("claro", "escuro"):
        if tema == "escuro":
            pagina.emulate_media(media="screen")
            pagina.locator("#tema").click()
        pagina.emulate_media(media="print")
        assert pagina.locator("html").get_attribute("data-tema") == tema
        # O texto precisa continuar legível mesmo se a impressão omitir o fundo.
        assert acao.evaluate("el => getComputedStyle(el).color") == "rgb(41, 61, 161)"
        assert acao.evaluate("el => getComputedStyle(el).backgroundColor") == "rgb(255, 255, 255)"
        assert alerta.evaluate("el => getComputedStyle(el).color") == "rgb(131, 55, 30)"
        assert selo.evaluate("el => getComputedStyle(el).color") == "rgb(36, 86, 62)"
    pagina.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        for motor in (pw.chromium, pw.webkit):
            browser = motor.launch()
            try:
                for pasta, url in (("publicado", "guia/"), ("site-docs", "mods/"),
                                   ("site-docs", "como-se-faz-um-mod/"), ("publicado", "")):
                    conferir(browser, RAIZ / pasta, url)
                conferir_tabelas(browser)
                conferir_impressao(browser)
            finally:
                browser.close()
            print(motor.name, "OK")
