"""O que foi retirado, numa lista só.

O ADR 0044 pede remoção de MOD que alcance quem já baixou; o ADR 0045 pede
revogação de versão do produto. São a mesma peça, e duas listas seriam duas
chances de esquecer uma.

O TOML é o que uma pessoa escreve; o JSON é o que é assinado. Editar o JSON
direto produz um arquivo cuja assinatura não confere, e a descoberta vem
tarde — na forma de um cliente recusando."""

import json
import re
import tomllib
from datetime import datetime
from pathlib import Path

from ferramentas.recusa import Recusado

ESQUEMA = 1

# O resumo do conteúdo, como o app o escreve, e o nome `autor/nome`, com a mesma
# regra do `seele_proto::mods`: um nome que o app aceita tem de caber aqui.
_RESUMO = re.compile(r"[0-9a-f]{64}")
_NOME = re.compile(r"[a-z0-9-]+/[a-z0-9-]+")

# As tabelas que existem, e os campos de cada uma.
_CAMPOS = {
    "mods": {"id", "versao", "motivo", "desde", "corrigido_em"},
    "versoes_do_produto": {"versao", "motivo", "desde", "corrigido_em"},
    "perigosos": {"hash", "id", "motivo", "desde"},
}

# 01/01/2020 e 01/01/2100, em segundos. Abaixo é engano, e quase sempre a data
# escrita como número (`20261231` sairia na página como 1970-08-23); acima
# também, e quase sempre milissegundos.
_DESDE_MINIMO = 1577836800
_DESDE_MAXIMO = 4102444800

# Dia, mês, ano e hora escritos como número: `1612202622` é 16/12/2026, 22h, e em
# segundos seria 2021-02-01. O ano vai até onde o `desde` vai, e não depende da
# geração: uma linha aceita hoje não pode passar a ser recusada no ano que vem.
_DATA_COM_HORA = re.compile(r"([0-9]{2})([0-9]{2})(20[2-9][0-9])([0-9]{2})")

# Um dia de folga para o relógio e o fuso de quem escreve. Não há agendamento: a
# linha sai na hora, e a página mostraria uma data que ainda não chegou.
_FOLGA_DO_DESDE = 86400

# A versão do SEELE como as releases a escrevem, sem o `v` da tag: `2.0.9`, e
# `0.10.5-1` quando o mesmo número foi refeito.
_VERSAO_DO_PRODUTO = re.compile(
    r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-([1-9][0-9]*))?"
)

# Os números do começo da versão de um MOD. O resto é do autor, e não se interpreta.
_NUMEROS_DO_MOD = re.compile(r"[0-9]+(?:\.[0-9]+)*")


def carregar_listas(raiz: Path) -> dict:
    """As listas fechadas de `motivo` e `nota`, da fonte única."""
    return json.loads((raiz / "listas.json").read_text(encoding="utf-8"))


def ler_arquivo(caminho: Path) -> str:
    """O texto do `revogacoes.toml`, que tem de estar em UTF-8 e sem marca no início.

    Um editor do Windows pode salvá-lo em ANSI ou UTF-16. Em UTF-16 sem acento, os
    bytes ainda são UTF-8 válido, com um caractere nulo entre as letras."""
    cru = caminho.read_bytes()
    conserto = "salve o arquivo em UTF-8, sem BOM"
    if cru.startswith((b"\xff\xfe", b"\xfe\xff")) or b"\0" in cru:
        raise Recusado("codificacao-invalida", f"{caminho.name}: parece UTF-16; {conserto}")
    if cru.startswith(b"\xef\xbb\xbf"):
        raise Recusado("codificacao-invalida", f"{caminho.name}: começa com BOM; {conserto}")
    try:
        texto = cru.decode("utf-8")
    except UnicodeDecodeError as erro:
        linha = cru.count(b"\n", 0, erro.start) + 1
        raise Recusado(
            "codificacao-invalida", f"{caminho.name}, linha {linha}: não está em UTF-8; {conserto}"
        ) from erro
    return texto.replace("\r\n", "\n").replace("\r", "\n")


def _mostrar(valor: object) -> str:
    """O valor errado, como cabe numa mensagem.

    Um número gigante em hexadecimal é lido, mas o Python não o escreve em
    decimal: sem isto, o erro seria o de montar a própria recusa."""
    try:
        escrito = repr(valor)
    except ValueError:
        return "número grande demais"
    return escrito if len(escrito) <= 80 else escrito[:80] + "…"


def _onde(tabela: str, numero: int, *partes: object) -> str:
    """Qual entrada do TOML: a posição na tabela dela, e o alvo.

    Só o alvo não basta: dois perigosos podem ter o mesmo `id`."""
    alvo = " ".join(p if isinstance(p, str) and len(p) <= 80 else _mostrar(p) for p in partes)
    return f"[[{tabela}]] nº {numero}, {alvo}"


def _linha_do_numero_gigante(texto: str) -> int:
    """A linha do número que o Python recusou, num texto que ele já recusou.

    O `tomllib` lê em ordem e para no primeiro erro, e um número não passa de uma
    linha para outra. Por isso as primeiras N linhas, sozinhas, dão o mesmo erro se,
    e só se, o número está nelas: o menor N é a linha dele. Procurar pela metade
    custa poucas leituras, por mais números que o arquivo tenha."""
    linhas = texto.split("\n")

    def esta_nas_primeiras(quantas: int) -> bool:
        try:
            tomllib.loads("\n".join(linhas[:quantas]))
        except tomllib.TOMLDecodeError:
            # O corte pode deixar uma lista ou um texto aberto: não é o número.
            return False
        except ValueError:
            return True
        return False

    antes, ate = 0, len(linhas)
    while ate - antes > 1:
        meio = (antes + ate) // 2
        if esta_nas_primeiras(meio):
            ate = meio
        else:
            antes = meio
    return ate


def _ler_toml(texto: str) -> dict:
    try:
        return tomllib.loads(texto)
    except tomllib.TOMLDecodeError as erro:
        raise Recusado("toml-malformado", str(erro)) from erro
    except ValueError as erro:
        # O `tomllib` deixa passar o erro do `int`, que não diz a linha.
        linha = _linha_do_numero_gigante(texto)
        raise Recusado(
            "numero-grande-demais", f"linha {linha}: número com mais de 4300 dígitos"
        ) from erro


def _exigir(bruta: dict, campos: tuple[str, ...], onde: str) -> None:
    """Campo obrigatório ausente é recusa, e nunca valor-padrão.

    `revogacoes.json` é o que impede um MOD furado de ser instalado. Uma
    entrada que perde o `id` em silêncio vira uma revogação que não revoga
    nada — e quem a escreveu acha que funcionou. De todos os arquivos deste
    desenho, este é o pior para falhar calado."""
    faltando = [campo for campo in campos if not bruta.get(campo)]
    if faltando:
        raise Recusado("revogacao-incompleta", f"{onde}: falta " + ", ".join(faltando))


def _recusar_desconhecidos(bruta: dict, tabela: str, onde: str) -> None:
    """Campo ignorado é engano calado: sem o `corrigdo_em`, a página diria que não
    há versão corrigida; sem o `hsah`, o aviso daqueles bytes viraria um aviso
    sobre o MOD inteiro."""
    estranhos = sorted(set(bruta) - _CAMPOS[tabela])
    if estranhos:
        raise Recusado("campo-desconhecido", f"{onde}: " + ", ".join(estranhos))


def _exigir_versoes(bruta: dict, onde: str) -> None:
    """`versao` e `corrigido_em` são texto, sem espaço e sem ficar vazios.

    O app os lê como texto, e um `versao = 1.2` sem aspas sairia como número: ele
    recusaria a lista inteira, já assinada. E `"1.2.0 "` não é a versão `1.2.0`:
    a revogação não retiraria nada."""
    for campo in ("versao", "corrigido_em"):
        if campo not in bruta:
            continue
        valor = bruta[campo]
        if not isinstance(valor, str) or not valor or any(c.isspace() for c in valor):
            raise Recusado("texto-invalido", f"{onde}: {campo} = {_mostrar(valor)}")


def _exigir_versoes_do_produto(bruta: dict, onde: str) -> None:
    """`v2.0.7` ou `2,0,7` não são a versão que o app diz ter: não retirariam nada.

    Se a versão existe, não dá para saber aqui: este repositório não tem a lista."""
    for campo in ("versao", "corrigido_em"):
        if campo in bruta and not _VERSAO_DO_PRODUTO.fullmatch(bruta[campo]):
            raise Recusado(
                "versao-invalida",
                f"{onde}: {campo} = {_mostrar(bruta[campo])} não é uma versão do SEELE, como 2.0.9",
            )


def _recusar_conserto(onde: str, versao: str, motivo: str) -> None:
    raise Recusado("conserto-invalido", f"{onde}: corrigido_em = {_mostrar(versao)} {motivo}")


def _numero(parte: str | None) -> tuple[int, str]:
    """Uma parte da versão, para comparar como número: `10` é mais que `9`.

    Sem `int`, que recusa texto com dígitos demais: o mais comprido é o maior."""
    digitos = (parte or "").lstrip("0")
    return len(digitos), digitos


def _produto_mais_antigo(uma: str, outra: str) -> bool:
    """Se `uma` versão do SEELE saiu antes da `outra`. As duas já no formato.

    **Não é a ordem do SemVer.** Lá, `0.10.5-1` viria antes de `0.10.5`. Nas releases
    do SEELE, saiu depois, com mais commits: o sufixo é a mesma versão refeita."""
    de_uma, da_outra = (
        [_numero(parte) for parte in _VERSAO_DO_PRODUTO.fullmatch(versao).groups()]
        for versao in (uma, outra)
    )
    return de_uma < da_outra


def _mod_mais_antigo(uma: str, outra: str) -> bool:
    """Se `uma` versão de um MOD é, com certeza, anterior à `outra`.

    O formato é de quem publica. Só os números do começo dizem a ordem; se empatam ou
    faltam (`1.2.0` e `1.2.0-beta`), não há certeza, e a resposta é não."""
    achadas = [_NUMEROS_DO_MOD.match(versao) for versao in (uma, outra)]
    if None in achadas:
        return False
    de_uma, da_outra = ([_numero(p) for p in a.group().split(".")] for a in achadas)
    # `1.2` e `1.2.0` são o mesmo número.
    tamanho = max(len(de_uma), len(da_outra))
    for partes in (de_uma, da_outra):
        partes += [_numero(None)] * (tamanho - len(partes))
    return de_uma < da_outra


def _recusar_data_com_hora(desde: int, onde: str) -> None:
    """`1612202622` cabe entre 2020 e 2100, mas quem o escreveu quis dizer 16/12/2026.

    Alguns segundos de verdade também têm essa forma: menos de 2 em cada mil, e só nos
    dias em que os quatro primeiros dígitos formam dia e mês. A mensagem oferece um
    número poucos segundos antes que não a tem."""
    achada = _DATA_COM_HORA.fullmatch(str(desde))
    if not achada:
        return
    dia, mes, ano, hora = map(int, achada.groups())
    try:
        datetime(ano, mes, dia, hora)
    except ValueError:
        return
    raise Recusado(
        "desde-escrito-como-data",
        f"{onde}: desde = {desde} parece {dia:02}/{mes:02}/{ano}, {hora}h, escrito como "
        f"número; escreva em segundos desde 1970. Se já são segundos, use {desde - hora - 1}",
    )


def _exigir_nome(nome: object, onde: str) -> None:
    if not (isinstance(nome, str) and _NOME.fullmatch(nome)):
        raise Recusado("nome-invalido", f"{onde}: {_mostrar(nome)}")


def _entrada(bruta: dict, listas: dict, onde: str, gerado_em: int) -> dict:
    motivo = bruta.get("motivo", "")
    if motivo not in listas["motivos"]:
        # Um motivo livre é uma frase, e o núcleo nunca formata mensagem
        # (ADR 0012). Quem escreve a frase é o `site/frases.js`.
        raise Recusado("motivo-desconhecido", f"{onde}: {_mostrar(motivo)}")
    desde = bruta["desde"]
    if type(desde) is not int or not _DESDE_MINIMO <= desde <= _DESDE_MAXIMO:
        # `type` e não `isinstance`: para o Python, `true` é um inteiro. E `nan`
        # sairia escrito num arquivo que não seria mais JSON.
        raise Recusado(
            "desde-invalido",
            f"{onde}: desde = {_mostrar(desde)} não é uma data em segundos, "
            "de 01/01/2020 a 01/01/2100",
        )
    _recusar_data_com_hora(desde, onde)
    if desde > gerado_em + _FOLGA_DO_DESDE:
        raise Recusado(
            "desde-no-futuro",
            f"{onde}: desde = {desde} é mais de um dia depois da geração, {gerado_em}",
        )
    return {
        "motivo": motivo,
        "desde": desde,
        # Nem toda revogação tem conserto: um MOD retirado a pedido do autor
        # não tem versão para onde mandar quem lê.
        "corrigido_em": bruta.get("corrigido_em"),
    }


def _perigoso(bruta: dict, listas: dict, numero: int, gerado_em: int) -> dict:
    """Um MOD que o app não liga, **venha ele de onde vier**.

    Diferente da revogação, que retira uma versão do catálogo e só alcança
    quem ia baixá-la: esta alcança também o MOD instalado de uma pasta
    (emenda de 23/12/2026 ao ADR 0045 do SEELE).

    Com `hash`, o aviso é daqueles bytes, em qualquer nome. Sem ele, é do
    MOD inteiro, em qualquer versão. Os dois juntos valem pelo `hash`, e o
    nome fica só para quem lê o arquivo."""
    resumo, nome = bruta.get("hash", ""), bruta.get("id", "")
    onde = _onde("perigosos", numero, nome or resumo or "?")
    _recusar_desconhecidos(bruta, "perigosos", onde)
    if "hash" not in bruta and "id" not in bruta:
        # Uma linha sem alvo não avisa de nada, e quem a escreveu acha que sim.
        raise Recusado("perigoso-sem-alvo", f"{onde}: falta hash ou id")
    if "hash" in bruta and not (isinstance(resumo, str) and _RESUMO.fullmatch(resumo)):
        raise Recusado("resumo-invalido", f"{onde}: {_mostrar(resumo)}")
    if "id" in bruta:
        _exigir_nome(nome, onde)
    _exigir(bruta, ("desde",), onde)
    lida = _entrada(bruta, listas, onde, gerado_em)
    return {"hash": resumo, "id": nome, "motivo": lida["motivo"], "desde": lida["desde"]}


def _perigosos(brutos: list, listas: dict, gerado_em: int) -> list:
    """Os avisos, sem repetição e em ordem fixa.

    Os dos bytes antes dos do nome: o app mostra o motivo da primeira linha que
    serve, e o dos bytes é o mais exato."""
    lidos = [_perigoso(bruta, listas, n, gerado_em) for n, bruta in enumerate(brutos, 1)]
    alvos = set()
    for lido in lidos:
        alvo = lido["hash"] or lido["id"]
        if alvo in alvos:
            # Dois motivos para o mesmo alvo, e o app só mostraria um deles.
            raise Recusado("perigoso-repetido", alvo)
        alvos.add(alvo)
    return sorted(lidos, key=lambda p: (not p["hash"], p["hash"], p["id"]))


def conferir_os_do_catalogo(revogacoes: dict, catalogo: dict) -> None:
    """O que se retira existe, e um MOD perigoso não pode continuar oferecido.

    Uma revogação de `v1.0.0`, quando o publicado é `1.0.0`, não retira nada, e
    quem a escreveu acha que sim. O catálogo é append-only: uma versão já
    publicada está sempre nele, e pode sempre ser revogada.

    O app o recusaria depois de baixado, e a pessoa leria que o SEELE oferece
    um MOD que o próprio SEELE manda desligar. E pega o engano caro: um aviso
    escrito só com o nome alcança **todas** as versões, e desligaria um MOD
    oficial em todo servidor. Quem quer isso revoga as versões junto."""
    publicadas = {(m["id"], v["versao"]) for m in catalogo["mods"] for v in m["versoes"]}
    for numero, mod in enumerate(revogacoes["mods"], 1):
        if (mod["id"], mod["versao"]) not in publicadas:
            raise Recusado(
                "revogacao-fora-do-catalogo",
                _onde("mods", numero, mod["id"], mod["versao"])
                + ": não é uma versão publicada no catálogo",
            )
    retiradas = {(m["id"], m["versao"]) for m in revogacoes["mods"]}
    for numero, mod in enumerate(revogacoes["mods"], 1):
        # A página escreve «Consertado na versão X»: X tem de existir e servir.
        conserto = mod["corrigido_em"]
        if conserto is None:
            continue
        onde = _onde("mods", numero, mod["id"], mod["versao"])
        if (mod["id"], conserto) not in publicadas:
            _recusar_conserto(onde, conserto, "não é uma versão deste MOD no catálogo")
        if (mod["id"], conserto) in retiradas:
            _recusar_conserto(onde, conserto, "também está revogada")
        if _mod_mais_antigo(conserto, mod["versao"]):
            _recusar_conserto(onde, conserto, "é mais antiga que a versão revogada")
    for perigoso in revogacoes["perigosos"]:
        for publicado in catalogo["mods"]:
            for versao in publicado["versoes"]:
                e_este = (
                    versao["hash"] == perigoso["hash"]
                    if perigoso["hash"]
                    else publicado["id"] == perigoso["id"]
                )
                if e_este and (publicado["id"], versao["versao"]) not in retiradas:
                    raise Recusado(
                        "perigoso-ainda-no-catalogo", f'{publicado["id"]} {versao["versao"]}'
                    )


def montar(texto_toml: str, listas: dict, gerado_em: int) -> dict:
    """`revogacoes.toml` → o dicionário que vira `revogacoes.json`."""
    cru = _ler_toml(texto_toml)

    # Um `[[perigoso]]` ignorado sairia como lista vazia, e assinada.
    desconhecidas = sorted(set(cru) - set(_CAMPOS))
    if desconhecidas:
        raise Recusado("tabela-desconhecida", ", ".join(desconhecidas))
    for tabela in _CAMPOS:
        linhas = cru.get(tabela, [])
        if not isinstance(linhas, list) or not all(isinstance(linha, dict) for linha in linhas):
            raise Recusado("tabela-invalida", f"{tabela}: escreva [[{tabela}]]")

    mods = []
    for numero, bruta in enumerate(cru.get("mods", []), 1):
        onde = _onde("mods", numero, bruta.get("id"), bruta.get("versao"))
        _recusar_desconhecidos(bruta, "mods", onde)
        _exigir(bruta, ("id", "versao", "desde"), onde)
        _exigir_nome(bruta["id"], onde)
        _exigir_versoes(bruta, onde)
        if any((m["id"], m["versao"]) == (bruta["id"], bruta["versao"]) for m in mods):
            raise Recusado("revogacao-repetida", onde)
        lida = _entrada(bruta, listas, onde, gerado_em)
        mods.append({"id": bruta["id"], "versao": bruta["versao"], **lida})

    produto = []
    for numero, bruta in enumerate(cru.get("versoes_do_produto", []), 1):
        onde = _onde("versoes_do_produto", numero, bruta.get("versao"))
        _recusar_desconhecidos(bruta, "versoes_do_produto", onde)
        _exigir(bruta, ("versao", "desde"), onde)
        _exigir_versoes(bruta, onde)
        _exigir_versoes_do_produto(bruta, onde)
        if any(p["versao"] == bruta["versao"] for p in produto):
            raise Recusado("revogacao-repetida", onde)
        produto.append({"versao": bruta["versao"], **_entrada(bruta, listas, onde, gerado_em)})
    # Só depois de ler todas: a versão do conserto pode estar retirada mais abaixo.
    retiradas = {p["versao"] for p in produto}
    for numero, lida in enumerate(produto, 1):
        conserto = lida["corrigido_em"]
        if conserto is None:
            continue
        onde = _onde("versoes_do_produto", numero, lida["versao"])
        if conserto in retiradas:
            _recusar_conserto(onde, conserto, "também está revogada")
        if _produto_mais_antigo(conserto, lida["versao"]):
            _recusar_conserto(onde, conserto, "é mais antiga que a versão revogada")

    return {
        "esquema": ESQUEMA,
        "gerado_em": gerado_em,
        "mods": mods,
        "versoes_do_produto": produto,
        # Só acréscimo: um app anterior ao SEELE 2.1.0 ignora este campo e
        # continua lendo as duas listas de cima.
        "perigosos": _perigosos(cru.get("perigosos", []), listas, gerado_em),
    }
