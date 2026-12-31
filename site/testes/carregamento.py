"""Regressão de navegador, separada do gerador e da assinatura.

Execute python3 site/testes/carregamento.py com Playwright, Chromium e WebKit.
"""
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parents[2]
TELA = {"width": 390, "height": 844}


def abrir(navegador, site, caminho, javascript=True):
    pagina = navegador.new_page(viewport=TELA, java_script_enabled=javascript)
    pagina.set_default_timeout(5000)
    pendente = []

    def servir(rota):
        nome = urlsplit(rota.request.url).path.lstrip("/")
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


if __name__ == "__main__":
    with sync_playwright() as pw:
        for motor in (pw.chromium, pw.webkit):
            browser = motor.launch()
            try:
                for pasta, url in (("publicado", "guia/"), ("site-docs", "mods/"),
                                   ("site-docs", "como-se-faz-um-mod/"), ("publicado", "")):
                    conferir(browser, RAIZ / pasta, url)
            finally:
                browser.close()
            print(motor.name, "OK")
