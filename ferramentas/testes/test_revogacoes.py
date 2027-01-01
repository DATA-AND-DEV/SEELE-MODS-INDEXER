import json
from pathlib import Path

import pytest

from ferramentas.recusa import Recusado
from ferramentas.revogacoes import carregar_listas, conferir_os_do_catalogo, montar

RAIZ = Path(__file__).resolve().parents[2]
LISTAS = json.loads((RAIZ / "listas.json").read_text(encoding="utf-8"))

UM_MOD = """
[[mods]]
id = "alguem/ruim"
versao = "1.2.0"
motivo = "credencial-vazada"
desde = 1757050000
corrigido_em = "1.2.1"
"""

UM_PRODUTO = """
[[versoes_do_produto]]
versao = "0.11.2"
motivo = "leitura-de-disco-fora-da-pasta"
desde = 1757050000
corrigido_em = "0.11.3"
"""


def test_vazio_produz_as_duas_listas_vazias():
    r = montar("", LISTAS, 1757100000)
    # As três chaves sempre, mesmo vazias: é por `versoes_do_produto` que o app
    # sabe que este arquivo não é o catálogo, assinado pela mesma chave.
    assert r == {
        "esquema": 1, "gerado_em": 1757100000, "mods": [], "versoes_do_produto": [],
        "perigosos": [],
    }


def test_uma_revogacao_de_mod():
    r = montar(UM_MOD, LISTAS, 1757100000)
    assert r["mods"] == [
        {
            "id": "alguem/ruim", "versao": "1.2.0", "motivo": "credencial-vazada",
            "desde": 1757050000, "corrigido_em": "1.2.1",
        }
    ]


def test_uma_revogacao_de_versao_do_produto():
    r = montar(UM_PRODUTO, LISTAS, 1757100000)
    assert r["versoes_do_produto"][0]["versao"] == "0.11.2"


def test_as_duas_convivem_no_mesmo_arquivo():
    r = montar(UM_MOD + UM_PRODUTO, LISTAS, 1757100000)
    assert len(r["mods"]) == 1
    assert len(r["versoes_do_produto"]) == 1


def test_motivo_fora_da_lista_e_recusado():
    with pytest.raises(Recusado) as erro:
        montar(UM_MOD.replace("credencial-vazada", "porque-sim"), LISTAS, 1757100000)
    assert erro.value.codigo == "motivo-desconhecido"
    assert "porque-sim" in erro.value.detalhe


def test_motivo_como_frase_e_recusado():
    # «`motivo` é um identificador de uma lista fechada, e não uma frase.»
    with pytest.raises(Recusado) as erro:
        montar(UM_MOD.replace("credencial-vazada", "vazou a senha do autor"), LISTAS, 1757100000)
    assert erro.value.codigo == "motivo-desconhecido"


def test_corrigido_em_ausente_e_aceito_como_nulo():
    # Nem toda revogação tem conserto: um MOD retirado a pedido do autor não
    # tem versão para onde mandar quem lê.
    sem = UM_MOD.replace('corrigido_em = "1.2.1"\n', "")
    assert montar(sem, LISTAS, 1757100000)["mods"][0]["corrigido_em"] is None


def test_carregar_listas_le_do_arquivo():
    listas = carregar_listas(RAIZ)
    assert "credencial-vazada" in listas["motivos"]
    assert "fala-com-terceiro" in listas["notas"]


def test_mod_sem_id_e_recusado():
    # Campo obrigatório ausente é recusa, nunca valor-padrão. Um MOD sem id
    # é uma revogação que não revoga nada.
    sem_id = UM_MOD.replace('id = "alguem/ruim"\n', "")
    with pytest.raises(Recusado) as erro:
        montar(sem_id, LISTAS, 1757100000)
    assert erro.value.codigo == "revogacao-incompleta"
    assert "id" in erro.value.detalhe


def test_mod_sem_versao_e_recusado():
    # Campo obrigatório ausente é recusa, nunca valor-padrão.
    sem_versao = UM_MOD.replace('versao = "1.2.0"\n', "")
    with pytest.raises(Recusado) as erro:
        montar(sem_versao, LISTAS, 1757100000)
    assert erro.value.codigo == "revogacao-incompleta"
    assert "versao" in erro.value.detalhe


def test_mod_sem_desde_e_recusado():
    # Campo obrigatório ausente é recusa, nunca valor-padrão.
    sem_desde = UM_MOD.replace("desde = 1757050000\n", "")
    with pytest.raises(Recusado) as erro:
        montar(sem_desde, LISTAS, 1757100000)
    assert erro.value.codigo == "revogacao-incompleta"
    assert "desde" in erro.value.detalhe


def test_produto_sem_versao_e_recusado():
    # Campo obrigatório ausente é recusa, nunca valor-padrão.
    sem_versao = UM_PRODUTO.replace('versao = "0.11.2"\n', "")
    with pytest.raises(Recusado) as erro:
        montar(sem_versao, LISTAS, 1757100000)
    assert erro.value.codigo == "revogacao-incompleta"
    assert "versao" in erro.value.detalhe


def test_produto_sem_desde_e_recusado():
    # Campo obrigatório ausente é recusa, nunca valor-padrão.
    sem_desde = UM_PRODUTO.replace("desde = 1757050000\n", "")
    with pytest.raises(Recusado) as erro:
        montar(sem_desde, LISTAS, 1757100000)
    assert erro.value.codigo == "revogacao-incompleta"
    assert "desde" in erro.value.detalhe


def test_corrigido_em_realmente_nao_apertar_demais():
    # Nem toda revogação tem conserto, então `corrigido_em` ausente é aceito
    # como None, não recusado. Um MOD retirado a pedido do autor não tem
    # versão para onde mandar quem lê.
    sem_corrigido = UM_MOD.replace('corrigido_em = "1.2.1"\n', "")
    r = montar(sem_corrigido, LISTAS, 1757100000)
    assert r["mods"][0]["corrigido_em"] is None


# ---- os MODs perigosos (SEELE 2.1.0)

RESUMO = "ab" * 32
PELOS_BYTES = f"""
[[perigosos]]
hash = "{RESUMO}"
id = "alguem/ruim"
motivo = "rouba-dados-da-pessoa"
desde = 1798000000
"""
PELO_NOME = """
[[perigosos]]
id = "seele/mesa"
motivo = "ataca-outras-maquinas"
desde = 1798000000
"""
CATALOGO = {
    "mods": [
        {"id": "seele/mesa", "versoes": [
            {"versao": "5.0.0", "hash": "cd" * 32}, {"versao": "5.1.0", "hash": RESUMO},
        ]},
    ]
}


def test_um_perigoso_pelos_bytes_e_um_pelo_nome():
    r = montar(PELOS_BYTES + PELO_NOME, LISTAS, 1798100000)
    assert r["perigosos"] == [
        {"hash": RESUMO, "id": "alguem/ruim", "motivo": "rouba-dados-da-pessoa", "desde": 1798000000},
        {"hash": "", "id": "seele/mesa", "motivo": "ataca-outras-maquinas", "desde": 1798000000},
    ]
    # As duas listas de antes não mudaram de forma.
    assert r["mods"] == [] and r["versoes_do_produto"] == []


@pytest.mark.parametrize(
    ("trecho", "codigo"),
    [
        (PELOS_BYTES.replace(f'hash = "{RESUMO}"\nid = "alguem/ruim"\n', ""), "perigoso-sem-alvo"),
        (PELOS_BYTES.replace(RESUMO, RESUMO[:-1]), "resumo-invalido"),
        (PELOS_BYTES.replace(RESUMO, RESUMO.upper()), "resumo-invalido"),
        (PELO_NOME.replace("seele/mesa", "seele"), "nome-invalido"),
        (PELO_NOME.replace("ataca-outras-maquinas", "é ruim"), "motivo-desconhecido"),
        (PELO_NOME.replace("desde = 1798000000\n", ""), "revogacao-incompleta"),
        # `hsah` calado viraria um aviso sobre o MOD inteiro, e não sobre os bytes.
        (PELOS_BYTES.replace("hash =", "hsah ="), "campo-desconhecido"),
        (PELO_NOME + 'versao = "5.0.0"\n', "campo-desconhecido"),
        # E `[[perigoso]]` calado viraria uma lista vazia, assinada.
        (PELO_NOME.replace("perigosos", "perigoso"), "tabela-desconhecida"),
        (PELO_NOME.replace("[[perigosos]]", "[perigosos]"), "tabela-invalida"),
        ("perigosos = 3\n", "tabela-invalida"),
        (PELO_NOME.replace('"seele/mesa"', "3"), "nome-invalido"),
        (PELOS_BYTES.replace(f'"{RESUMO}"', "3"), "resumo-invalido"),
        (PELO_NOME.replace("1798000000", '"ontem"'), "desde-invalido"),
        (PELO_NOME.replace("1798000000", "true"), "desde-invalido"),
        (PELO_NOME.replace("1798000000", "-5"), "desde-invalido"),
        (PELO_NOME.replace("1798000000", "2026-12-23"), "desde-invalido"),
        (PELO_NOME * 2, "perigoso-repetido"),
        # Os mesmos bytes com outro nome são o mesmo aviso: vale o `hash`.
        (PELOS_BYTES + PELOS_BYTES.replace("alguem/ruim", "outro/nome"), "perigoso-repetido"),
    ],
)
def test_um_perigoso_torto_e_recusado(trecho, codigo):
    with pytest.raises(Recusado) as erro:
        montar(trecho, LISTAS, 1798100000)
    assert erro.value.codigo == codigo


PRODUTO_2_1 = """
[[versoes_do_produto]]
versao = "2.1.0"
motivo = "credencial-vazada"
desde = 1757050000
corrigido_em = "2.1.1"
"""


# O app lê estes campos como texto: um número assinado derruba a lista inteira.
@pytest.mark.parametrize(
    ("trecho", "codigo"),
    [
        (PELO_NOME + "hash = false\n", "resumo-invalido"),
        (PELO_NOME + "hash = 0\n", "resumo-invalido"),
        (PELO_NOME + "hash = []\n", "resumo-invalido"),
        # Um `hash` vazio calado viraria um aviso sobre o MOD inteiro.
        (PELO_NOME + 'hash = ""\n', "resumo-invalido"),
        (PELOS_BYTES.replace('"alguem/ruim"', "0"), "nome-invalido"),
        (PELOS_BYTES.replace('"alguem/ruim"', '""'), "nome-invalido"),
        (UM_MOD.replace('versao = "1.2.0"', "versao = 1.2"), "texto-invalido"),
        (UM_MOD.replace('id = "alguem/ruim"', "id = 5"), "nome-invalido"),
        (UM_MOD.replace('"1.2.1"', "1.3"), "texto-invalido"),
        (UM_MOD.replace('"1.2.1"', "false"), "texto-invalido"),
        (PRODUTO_2_1.replace('"2.1.0"', "2.1"), "texto-invalido"),
        (PRODUTO_2_1.replace('"2.1.1"', "2.2"), "texto-invalido"),
    ],
)
def test_o_que_o_app_le_como_texto_sai_como_texto(trecho, codigo):
    with pytest.raises(Recusado) as erro:
        montar(trecho, LISTAS, 1798100000)
    assert erro.value.codigo == codigo


def test_a_ordem_de_quem_escreve_nao_muda_o_que_se_assina():
    # E o aviso dos bytes vem antes do aviso do nome: o app mostra o motivo da
    # primeira linha que serve, e o dos bytes é o mais exato.
    do_mesmo = PELOS_BYTES.replace("alguem/ruim", "seele/mesa")
    um = montar(PELO_NOME + do_mesmo, LISTAS, 1798100000)
    outro = montar(do_mesmo + PELO_NOME, LISTAS, 1798100000)
    assert json.dumps(um) == json.dumps(outro)
    assert [p["hash"] for p in um["perigosos"]] == [RESUMO, ""]


def test_um_perigoso_que_o_catalogo_ainda_oferece_e_recusado():
    # O engano caro: um aviso só com o nome desligaria um MOD oficial inteiro.
    for trecho, versao in ((PELO_NOME, "5.0.0"), (PELOS_BYTES, "5.1.0")):
        with pytest.raises(Recusado) as erro:
            conferir_os_do_catalogo(montar(trecho, LISTAS, 1798100000), CATALOGO)
        assert erro.value.codigo == "perigoso-ainda-no-catalogo"
        assert versao in erro.value.detalhe
    # Com a versão retirada junto, passa; e o que não está no catálogo, sempre.
    retirada = UM_MOD.replace("alguem/ruim", "seele/mesa").replace("1.2.0", "5.1.0")
    conferir_os_do_catalogo(montar(PELOS_BYTES + retirada, LISTAS, 1798100000), CATALOGO)
    de_fora = PELOS_BYTES.replace(RESUMO, "ef" * 32)
    conferir_os_do_catalogo(montar(de_fora, LISTAS, 1798100000), CATALOGO)


# ---- as três tabelas com o mesmo rigor

TABELAS = {"mods": UM_MOD, "versoes_do_produto": UM_PRODUTO, "perigosos": PELO_NOME}
_DESDE = {"mods": "1757050000", "versoes_do_produto": "1757050000", "perigosos": "1798000000"}


@pytest.mark.parametrize("tabela", TABELAS)
@pytest.mark.parametrize(
    "valor",
    [
        # `nan` e `inf` não existem em JSON: o app recusaria a lista inteira.
        "nan", "inf", "-inf",
        '"ontem"', "true", "[1]", "1.5", "-5", "2026-12-23",
        # Em milissegundos, e o primeiro segundo depois do teto.
        "1757050000000", "4102444801",
        # A data escrita como número sairia na página como 1970-08-23.
        "20261231", "1577836799",
    ],
)
def test_desde_que_nao_e_uma_data_em_segundos_e_recusado(tabela, valor):
    with pytest.raises(Recusado) as erro:
        montar(TABELAS[tabela].replace(_DESDE[tabela], valor), LISTAS, 1798100000)
    assert erro.value.codigo == "desde-invalido"


@pytest.mark.parametrize("tabela", TABELAS)
def test_desde_aceita_de_2020_ate_2100_e_nao_aceita_zero(tabela):
    def com(valor):
        return montar(TABELAS[tabela].replace(_DESDE[tabela], valor), LISTAS, 1798100000)

    assert com("1577836800")[tabela][0]["desde"] == 1577836800
    assert com("4102444800")[tabela][0]["desde"] == 4102444800
    with pytest.raises(Recusado):
        com("0")


@pytest.mark.parametrize(
    ("trecho", "codigo"),
    [
        # Calado, a página diria que não há versão corrigida.
        (UM_MOD.replace("corrigido_em", "corrigdo_em"), "campo-desconhecido"),
        (UM_PRODUTO.replace("corrigido_em", "corrigdo_em"), "campo-desconhecido"),
        (UM_PRODUTO + 'id = "alguem/ruim"\n', "campo-desconhecido"),
        # `hash` é de `[[perigosos]]`: aqui a revogação é por versão.
        (UM_MOD + f'hash = "{RESUMO}"\n', "campo-desconhecido"),
        (UM_MOD * 2, "revogacao-repetida"),
        (UM_MOD + UM_MOD.replace("credencial-vazada", "pedido-do-autor"), "revogacao-repetida"),
        (UM_PRODUTO * 2, "revogacao-repetida"),
        (UM_MOD.replace("alguem/ruim", "Alguem/Ruim"), "nome-invalido"),
        (UM_MOD.replace("alguem/ruim", "alguem/ruim "), "nome-invalido"),
        (UM_MOD.replace("alguem/ruim", "alguem/ruim\\n"), "nome-invalido"),
        (UM_MOD.replace("alguem/ruim", "ruim"), "nome-invalido"),
        (UM_MOD.replace('"1.2.0"', '"1.2.0 "'), "texto-invalido"),
        (UM_MOD.replace('"1.2.0"', '" 1.2.0"'), "texto-invalido"),
        (UM_MOD.replace('"1.2.0"', '"1.2 .0"'), "texto-invalido"),
        (UM_MOD.replace('"1.2.0"', '"1.2.0\\n"'), "texto-invalido"),
        (UM_MOD.replace('"1.2.1"', '"1.2.1 "'), "texto-invalido"),
        (UM_MOD.replace('"1.2.1"', '""'), "texto-invalido"),
        (UM_PRODUTO.replace('"0.11.2"', '"0.11.2 "'), "texto-invalido"),
        (UM_PRODUTO.replace('"0.11.3"', '"0.11 .3"'), "texto-invalido"),
        (UM_PRODUTO.replace('"0.11.3"', '""'), "texto-invalido"),
    ],
)
def test_uma_revogacao_torta_e_recusada(trecho, codigo):
    with pytest.raises(Recusado) as erro:
        montar(trecho, LISTAS, 1798100000)
    assert erro.value.codigo == codigo


def test_o_que_so_parece_repetido_continua_aceito():
    outra_versao = UM_MOD.replace("1.2.0", "1.1.0")
    outro_mod = UM_MOD.replace("alguem/ruim", "outro/mod-2")
    r = montar(UM_MOD + outra_versao + outro_mod, LISTAS, 1798100000)
    assert [(m["id"], m["versao"]) for m in r["mods"]] == [
        ("alguem/ruim", "1.2.0"), ("alguem/ruim", "1.1.0"), ("outro/mod-2", "1.2.0"),
    ]
    r = montar(UM_PRODUTO + PRODUTO_2_1, LISTAS, 1798100000)
    assert [p["versao"] for p in r["versoes_do_produto"]] == ["0.11.2", "2.1.0"]
    # O formato da versão é de quem publica: aqui só não entra espaço.
    r = montar(UM_MOD.replace("1.2.0", "2.0.0-beta.1+mac"), LISTAS, 1798100000)
    assert r["mods"][0]["versao"] == "2.0.0-beta.1+mac"


@pytest.mark.parametrize(
    ("trecho", "codigo"),
    [
        (PELOS_BYTES.replace(RESUMO, RESUMO + "\\n"), "resumo-invalido"),
        (PELO_NOME.replace("seele/mesa", "seele/mesa\\n"), "nome-invalido"),
    ],
)
def test_um_valor_certo_com_quebra_de_linha_no_fim_e_recusado(trecho, codigo):
    with pytest.raises(Recusado) as erro:
        montar(trecho, LISTAS, 1798100000)
    assert erro.value.codigo == codigo


def test_uma_versao_retirada_nao_libera_as_outras():
    uma = UM_MOD.replace("alguem/ruim", "seele/mesa").replace("1.2.0", "5.1.0")
    with pytest.raises(Recusado) as erro:
        conferir_os_do_catalogo(montar(PELO_NOME + uma, LISTAS, 1798100000), CATALOGO)
    assert erro.value.codigo == "perigoso-ainda-no-catalogo" and "5.0.0" in erro.value.detalhe
    as_duas = uma + uma.replace("5.1.0", "5.0.0")
    conferir_os_do_catalogo(montar(PELO_NOME + as_duas, LISTAS, 1798100000), CATALOGO)


def test_com_hash_o_nome_nao_entra_na_comparacao():
    # Uma cópia ruim com o nome de um MOD oficial: o oficial continua oferecido.
    copia = PELOS_BYTES.replace(RESUMO, "ef" * 32).replace("alguem/ruim", "seele/mesa")
    conferir_os_do_catalogo(montar(copia, LISTAS, 1798100000), CATALOGO)


# ---- enganos de digitação que passavam, ou que derrubavam o gerador


def test_a_recusa_da_data_diz_qual_linha_e_por_que():
    errada = UM_MOD.replace("alguem/ruim", "outro/mod").replace("1757050000", "20261231")
    with pytest.raises(Recusado) as erro:
        montar(UM_MOD + errada, LISTAS, 1798100000)
    assert erro.value.codigo == "desde-invalido"
    for parte in ("[[mods]] nº 2", "outro/mod 1.2.0", "20261231", "01/01/2020"):
        assert parte in erro.value.detalhe


def test_dois_perigosos_com_o_mesmo_nome_se_distinguem_na_recusa():
    outro = PELOS_BYTES.replace(RESUMO, "ef" * 32).replace("1798000000", "20261231")
    with pytest.raises(Recusado) as erro:
        montar(PELOS_BYTES + outro, LISTAS, 1798100000)
    assert "[[perigosos]] nº 2" in erro.value.detalhe


@pytest.mark.parametrize("tabela", TABELAS)
@pytest.mark.parametrize("sinal", ["", "-"])
def test_numero_gigante_e_recusa_e_nao_erro_de_python(tabela, sinal):
    # O Python não converte texto decimal com mais de 4.300 dígitos.
    texto = "# comentário\n" + TABELAS[tabela].replace(_DESDE[tabela], sinal + "9" * 4301)
    linha = next(n for n, l in enumerate(texto.split("\n"), 1) if l.startswith("desde"))
    with pytest.raises(Recusado) as erro:
        montar(texto, LISTAS, 1798100000)
    assert erro.value.codigo == "numero-grande-demais"
    assert f"linha {linha}:" in erro.value.detalhe
    assert len(erro.value.detalhe) < 300


@pytest.mark.parametrize(
    ("trecho", "codigo"),
    [
        # Em hexadecimal o TOML é lido, e o erro vinha ao escrever a mensagem.
        (UM_MOD.replace("1757050000", "0x" + "f" * 4000), "desde-invalido"),
        (UM_MOD.replace('"1.2.0"', "0x" + "f" * 4000), "texto-invalido"),
        (UM_MOD.replace('"alguem/ruim"', "0x" + "f" * 4000), "nome-invalido"),
        (PELOS_BYTES.replace(f'"{RESUMO}"', "0x" + "f" * 4000), "resumo-invalido"),
        (UM_MOD.replace('"credencial-vazada"', "0x" + "f" * 4000), "motivo-desconhecido"),
    ],
    ids=["desde", "versao", "id", "hash", "motivo"],
)
def test_numero_gigante_em_hexadecimal_tambem_e_recusa(trecho, codigo):
    with pytest.raises(Recusado) as erro:
        montar(trecho, LISTAS, 1798100000)
    assert erro.value.codigo == codigo
    assert len(erro.value.detalhe) < 300


@pytest.mark.parametrize(
    ("nome", "versao"),
    [("seele/mesa", "v5.0.0"), ("seele/mesa", "9.9.9"), ("seele/meza", "5.0.0")],
)
def test_revogar_o_que_nao_foi_publicado_e_recusado(nome, versao):
    # A revogação não retiraria nada, e quem a escreveu acharia que sim.
    certa = UM_MOD.replace("alguem/ruim", "seele/mesa").replace("1.2.0", "5.1.0")
    errada = UM_MOD.replace("alguem/ruim", nome).replace("1.2.0", versao)
    conferir_os_do_catalogo(montar(certa, LISTAS, 1798100000), CATALOGO)
    with pytest.raises(Recusado) as erro:
        conferir_os_do_catalogo(montar(certa + errada, LISTAS, 1798100000), CATALOGO)
    assert erro.value.codigo == "revogacao-fora-do-catalogo"
    assert "[[mods]] nº 2" in erro.value.detalhe
    assert f"{nome} {versao}" in erro.value.detalhe


def test_a_versao_do_produto_nao_se_procura_no_catalogo_de_mods():
    conferir_os_do_catalogo(montar(UM_PRODUTO, LISTAS, 1798100000), CATALOGO)
