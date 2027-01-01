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

# O Python não converte texto decimal com mais dígitos do que isto.
_DIGITOS_DEMAIS = re.compile(r"\d(?:_?\d){4300,}")


def carregar_listas(raiz: Path) -> dict:
    """As listas fechadas de `motivo` e `nota`, da fonte única."""
    return json.loads((raiz / "listas.json").read_text(encoding="utf-8"))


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


def _ler_toml(texto: str) -> dict:
    try:
        return tomllib.loads(texto)
    except tomllib.TOMLDecodeError as erro:
        raise Recusado("toml-malformado", str(erro)) from erro
    except ValueError as erro:
        # O `tomllib` deixa passar o erro do `int`, que não diz a linha.
        achado = _DIGITOS_DEMAIS.search(texto)
        linha = f"linha {texto.count(chr(10), 0, achado.start()) + 1}: " if achado else ""
        raise Recusado(
            "numero-grande-demais", f"{linha}número com mais de 4300 dígitos"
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


def _exigir_nome(nome: object, onde: str) -> None:
    if not (isinstance(nome, str) and _NOME.fullmatch(nome)):
        raise Recusado("nome-invalido", f"{onde}: {_mostrar(nome)}")


def _entrada(bruta: dict, listas: dict, onde: str) -> dict:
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
    return {
        "motivo": motivo,
        "desde": desde,
        # Nem toda revogação tem conserto: um MOD retirado a pedido do autor
        # não tem versão para onde mandar quem lê.
        "corrigido_em": bruta.get("corrigido_em"),
    }


def _perigoso(bruta: dict, listas: dict, numero: int) -> dict:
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
    lida = _entrada(bruta, listas, onde)
    return {"hash": resumo, "id": nome, "motivo": lida["motivo"], "desde": lida["desde"]}


def _perigosos(brutos: list, listas: dict) -> list:
    """Os avisos, sem repetição e em ordem fixa.

    Os dos bytes antes dos do nome: o app mostra o motivo da primeira linha que
    serve, e o dos bytes é o mais exato."""
    lidos = [_perigoso(bruta, listas, n) for n, bruta in enumerate(brutos, 1)]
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
        mods.append({"id": bruta["id"], "versao": bruta["versao"], **_entrada(bruta, listas, onde)})

    produto = []
    for numero, bruta in enumerate(cru.get("versoes_do_produto", []), 1):
        onde = _onde("versoes_do_produto", numero, bruta.get("versao"))
        _recusar_desconhecidos(bruta, "versoes_do_produto", onde)
        _exigir(bruta, ("versao", "desde"), onde)
        _exigir_versoes(bruta, onde)
        if any(p["versao"] == bruta["versao"] for p in produto):
            raise Recusado("revogacao-repetida", onde)
        produto.append({"versao": bruta["versao"], **_entrada(bruta, listas, onde)})

    return {
        "esquema": ESQUEMA,
        "gerado_em": gerado_em,
        "mods": mods,
        "versoes_do_produto": produto,
        # Só acréscimo: um app anterior ao SEELE 2.1.0 ignora este campo e
        # continua lendo as duas listas de cima.
        "perigosos": _perigosos(cru.get("perigosos", []), listas),
    }
