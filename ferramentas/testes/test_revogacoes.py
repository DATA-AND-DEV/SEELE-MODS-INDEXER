import json
import sys
import tomllib
from pathlib import Path

import pytest

from ferramentas.recusa import Recusado
from ferramentas.revogacoes import carregar_listas, conferir_os_do_catalogo, ler_arquivo, montar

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
# A mesma, sem versão para onde mandar quem lê.
SEM_CONSERTO = UM_MOD.replace('corrigido_em = "1.2.1"\n', "")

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
    retirada = SEM_CONSERTO.replace("alguem/ruim", "seele/mesa").replace("1.2.0", "5.1.0")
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
        return montar(TABELAS[tabela].replace(_DESDE[tabela], valor), LISTAS, 4102444800)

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
    # O formato da versão de um MOD é de quem o publica: aqui só não entra espaço.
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
    uma = SEM_CONSERTO.replace("alguem/ruim", "seele/mesa").replace("1.2.0", "5.1.0")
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
    certa = SEM_CONSERTO.replace("alguem/ruim", "seele/mesa").replace("1.2.0", "5.1.0")
    errada = SEM_CONSERTO.replace("alguem/ruim", nome).replace("1.2.0", versao)
    conferir_os_do_catalogo(montar(certa, LISTAS, 1798100000), CATALOGO)
    with pytest.raises(Recusado) as erro:
        conferir_os_do_catalogo(montar(certa + errada, LISTAS, 1798100000), CATALOGO)
    assert erro.value.codigo == "revogacao-fora-do-catalogo"
    assert "[[mods]] nº 2" in erro.value.detalhe
    assert f"{nome} {versao}" in erro.value.detalhe


def test_a_versao_do_produto_nao_se_procura_no_catalogo_de_mods():
    conferir_os_do_catalogo(montar(UM_PRODUTO, LISTAS, 1798100000), CATALOGO)


# ---- o que ainda passava depois da primeira correção

AGORA = 1798761600  # 01/01/2027
UM_DIA = 86400


@pytest.mark.parametrize("tabela", TABELAS)
@pytest.mark.parametrize("valor", [AGORA + UM_DIA + 1, 2026123122])
def test_desde_no_futuro_e_recusado(tabela, valor):
    # `2026123122` é a data com hora escrita como número: sairia como 2034-03-16.
    errada = TABELAS[tabela].replace(_DESDE[tabela], str(valor))
    with pytest.raises(Recusado) as erro:
        montar(errada, LISTAS, AGORA)
    assert erro.value.codigo == "desde-no-futuro"
    assert f"[[{tabela}]] nº 1" in erro.value.detalhe
    assert f"desde = {valor}" in erro.value.detalhe


@pytest.mark.parametrize("tabela", TABELAS)
def test_desde_tem_um_dia_de_folga(tabela):
    limite = TABELAS[tabela].replace(_DESDE[tabela], str(AGORA + UM_DIA))
    assert montar(limite, LISTAS, AGORA)[tabela][0]["desde"] == AGORA + UM_DIA


@pytest.mark.parametrize("campo", ["versao", "corrigido_em"])
@pytest.mark.parametrize(
    "valor",
    [
        "v2.0.7", "2,0,7", "2,0.7", "2.0,7", "2.0", "2.0.7.1", "2.0.07", "2.0.7-", "2.0.7-0", "2.0.7-beta",
        "2.0.7+mac", "2.O.7", "２.0.7", "2.0.7\\u200b", "2.0.7\\n",
    ],
)
def test_versao_do_produto_fora_do_formato_e_recusada(campo, valor):
    certo = {"versao": '"2.1.0"', "corrigido_em": '"2.1.1"'}[campo]
    with pytest.raises(Recusado) as erro:
        montar(UM_PRODUTO + PRODUTO_2_1.replace(certo, f'"{valor}"'), LISTAS, AGORA)
    # Com espaço ou quebra de linha, a recusa é a que já havia.
    assert erro.value.codigo == ("texto-invalido" if "\\n" in valor else "versao-invalida")
    assert "[[versoes_do_produto]] nº 2" in erro.value.detalhe
    assert f"{campo} = " in erro.value.detalhe


@pytest.mark.parametrize("versao", ["0.7.7", "0.9.17", "0.10.4-4", "0.10.5-1", "1.0.0", "2.0.9", "2.0.9-1"])
def test_versao_do_produto_no_formato_das_releases_passa(versao):
    r = montar(PRODUTO_2_1.replace("2.1.0", versao), LISTAS, AGORA)
    assert r["versoes_do_produto"][0]["versao"] == versao
    conserto = PRODUTO_2_1.replace("2.1.0", "0.1.0").replace("2.1.1", versao)
    r = montar(conserto, LISTAS, AGORA)
    assert r["versoes_do_produto"][0]["corrigido_em"] == versao


def _da_mesa(versao, corrigido_em):
    return (
        UM_MOD.replace("alguem/ruim", "seele/mesa")
        .replace("1.2.0", versao)
        .replace("1.2.1", corrigido_em)
    )


@pytest.mark.parametrize(
    ("trecho", "numero"),
    [
        (_da_mesa("5.0.0", "9.9.9"), 1),
        (_da_mesa("5.0.0", "v5.1.0"), 1),
        # Existe, mas é de outro MOD.
        (_da_mesa("5.0.0", "7.0.0"), 1),
        (_da_mesa("5.0.0", "5.0.0"), 1),
        # Revogada também, antes ou depois na lista.
        (_da_mesa("5.0.0", "5.1.0") + SEM_CONSERTO.replace("alguem/ruim", "seele/mesa").replace("1.2.0", "5.1.0"), 1),
        (SEM_CONSERTO.replace("alguem/ruim", "seele/mesa").replace("1.2.0", "5.1.0") + _da_mesa("5.0.0", "5.1.0"), 2),
    ],
    ids=["inexistente", "com-v", "de-outro-mod", "a-propria", "revogada-depois", "revogada-antes"],
)
def test_conserto_de_mod_que_nao_serve_e_recusado(trecho, numero):
    catalogo = {"mods": CATALOGO["mods"] + [
        {"id": "outro/mod", "versoes": [{"versao": "7.0.0", "hash": "ef" * 32}]},
    ]}
    with pytest.raises(Recusado) as erro:
        conferir_os_do_catalogo(montar(trecho, LISTAS, AGORA), catalogo)
    assert erro.value.codigo == "conserto-invalido"
    assert f"[[mods]] nº {numero}, seele/mesa 5.0.0: corrigido_em = " in erro.value.detalhe


def test_conserto_de_mod_publicado_e_nao_revogado_passa():
    conferir_os_do_catalogo(montar(_da_mesa("5.0.0", "5.1.0"), LISTAS, AGORA), CATALOGO)


@pytest.mark.parametrize(
    ("trecho", "numero"),
    [
        (PRODUTO_2_1.replace("2.1.1", "2.1.0"), 1),
        (PRODUTO_2_1.replace("2.1.1", "0.11.2") + UM_PRODUTO, 1),
        (UM_PRODUTO + PRODUTO_2_1.replace("2.1.1", "0.11.2"), 2),
    ],
    ids=["a-propria", "revogada-depois", "revogada-antes"],
)
def test_conserto_do_produto_tambem_revogado_e_recusado(trecho, numero):
    with pytest.raises(Recusado) as erro:
        montar(trecho, LISTAS, AGORA)
    assert erro.value.codigo == "conserto-invalido"
    assert f"[[versoes_do_produto]] nº {numero}, 2.1.0: corrigido_em = " in erro.value.detalhe


_GIGANTE = "9" * 5000


@pytest.mark.parametrize(
    "antes",
    [
        f"# {_GIGANTE}\n",
        f'[[mods]]\nid = "{_GIGANTE}"\n',
        f"[[mods]]\nid = \'\'\'\n{_GIGANTE}\n\'\'\'\n",
        # Estes o Python lê: hexadecimal, e com ponto (sai infinito).
        f"[[mods]]\ndesde = 0x{_GIGANTE}\n",
        f"[[mods]]\ndesde = {_GIGANTE}.5\n",
    ],
    ids=["comentario", "texto", "texto-de-varias-linhas", "hexadecimal", "com-ponto"],
)
@pytest.mark.parametrize("numero", [_GIGANTE, "9_" * 4999 + "9"], ids=["direto", "com-sublinhado"])
def test_a_linha_do_numero_gigante_e_a_dele(antes, numero):
    texto = antes + UM_MOD.replace("1757050000", numero) + f"# {_GIGANTE}\n"
    linha = next(n for n, l in enumerate(texto.split("\n"), 1) if l == f"desde = {numero}")
    with pytest.raises(Recusado) as erro:
        montar(texto, LISTAS, AGORA)
    assert erro.value.codigo == "numero-grande-demais"
    assert erro.value.detalhe.startswith(f"linha {linha}: ")


def test_a_linha_e_certa_tambem_com_um_limite_menor_no_python():
    antes = sys.get_int_max_str_digits()
    sys.set_int_max_str_digits(1000)
    try:
        with pytest.raises(Recusado) as erro:
            montar(f"# {_GIGANTE}\n" + UM_MOD.replace("1757050000", "9" * 2000), LISTAS, AGORA)
    finally:
        sys.set_int_max_str_digits(antes)
    assert erro.value.codigo == "numero-grande-demais"
    # O comentário, a linha em branco que abre o `UM_MOD`, e a quinta linha da entrada.
    assert erro.value.detalhe.startswith("linha 7: ")


def test_a_linha_e_certa_com_chaves_que_sao_numeros_gigantes():
    texto = f"{_GIGANTE} = 1\n{_GIGANTE}1 = 2\nx = [\n  1,\n  {_GIGANTE},\n  {_GIGANTE},\n]\n"
    with pytest.raises(Recusado) as erro:
        montar(texto, LISTAS, AGORA)
    assert erro.value.detalhe.startswith("linha 5: ")


@pytest.mark.parametrize(
    "texto",
    [
        f"# {_GIGANTE}\n" * 100 + f"x = {_GIGANTE}\n",
        f"x = {_GIGANTE}\n" + f"# {_GIGANTE}\n" * 100,
        "x = [\n" + f"{_GIGANTE},\n" * 100 + "]\n",
    ],
    ids=["no-fim", "no-comeco", "todos-numeros"],
)
def test_achar_a_linha_custa_poucas_leituras(monkeypatch, texto):
    # Conta leituras, e não segundos: o relógio varia com a máquina.
    leituras = []
    ler = tomllib.loads
    monkeypatch.setattr(tomllib, "loads", lambda t: leituras.append(1) or ler(t))
    with pytest.raises(Recusado) as erro:
        montar(texto, LISTAS, AGORA)
    linha = next(
        n for n, l in enumerate(texto.split("\n"), 1)
        if l in (f"x = {_GIGANTE}", f"{_GIGANTE},")
    )
    assert erro.value.detalhe.startswith(f"linha {linha}: ")
    # A primeira, e uma a cada vez que as 101 a 103 linhas caem pela metade.
    assert len(leituras) <= 8


@pytest.mark.parametrize("codificacao", ["cp1252", "utf-16", "utf-16-le", "utf-16-be", "utf-8-sig"])
@pytest.mark.parametrize("comentario", ["# só isto\n", "# nada\n"], ids=["com-acento", "sem-acento"])
def test_arquivo_em_outra_codificacao_e_recusa_clara(tmp_path, codificacao, comentario):
    arquivo = tmp_path / "revogacoes.toml"
    arquivo.write_bytes((comentario + UM_MOD).encode(codificacao))
    if codificacao == "cp1252" and comentario.isascii():
        # Sem acento, os bytes em ANSI são os mesmos do UTF-8.
        assert ler_arquivo(arquivo) == comentario + UM_MOD
        return
    with pytest.raises(Recusado) as erro:
        ler_arquivo(arquivo)
    assert erro.value.codigo == "codificacao-invalida"
    assert "revogacoes.toml" in erro.value.detalhe and "UTF-8" in erro.value.detalhe


def test_a_recusa_da_codificacao_diz_a_linha_do_primeiro_acento(tmp_path):
    arquivo = tmp_path / "revogacoes.toml"
    arquivo.write_bytes("# nada\r\n# só isto\r\n".encode("cp1252"))
    with pytest.raises(Recusado) as erro:
        ler_arquivo(arquivo)
    assert "linha 2" in erro.value.detalhe


def test_arquivo_em_utf8_e_lido_com_qualquer_fim_de_linha(tmp_path):
    arquivo = tmp_path / "revogacoes.toml"
    arquivo.write_bytes("# só isto\r\n# e isto\n".encode("utf-8"))
    assert ler_arquivo(arquivo) == "# só isto\n# e isto\n"


# ---- regras que já valiam, e que nenhum teste segurava


def test_hash_em_versao_do_produto_e_campo_desconhecido():
    with pytest.raises(Recusado) as erro:
        montar(UM_PRODUTO + f'hash = "{RESUMO}"\n', LISTAS, AGORA)
    assert erro.value.codigo == "campo-desconhecido"


def test_a_recusa_em_versao_do_produto_conta_a_partir_de_um():
    with pytest.raises(Recusado) as erro:
        montar(UM_PRODUTO + PRODUTO_2_1.replace("1757050000", "20261231"), LISTAS, AGORA)
    assert "[[versoes_do_produto]] nº 2, 2.1.0" in erro.value.detalhe


def test_o_valor_longo_sai_cortado_na_recusa():
    with pytest.raises(Recusado) as erro:
        montar(UM_MOD.replace("credencial-vazada", "x" * 5000), LISTAS, AGORA)
    assert erro.value.codigo == "motivo-desconhecido"
    assert "xxx…" in erro.value.detalhe and len(erro.value.detalhe) < 200


@pytest.mark.parametrize("campo", ["alguem/ruim", "1.2.0"], ids=["id", "versao"])
def test_o_nome_e_a_versao_longos_saem_cortados_na_recusa(campo):
    longa = UM_MOD.replace(campo, campo + "x" * 5000).replace("1757050000", "20261231")
    with pytest.raises(Recusado) as erro:
        montar(longa, LISTAS, AGORA)
    assert erro.value.codigo == "desde-invalido"
    assert "xxx…" in erro.value.detalhe and len(erro.value.detalhe) < 300


# ---- o conserto mais antigo, e a data com hora escrita como número

# As versões publicadas até 01/01/2027, na ordem em que saíram.
PUBLICADAS = {
    "seele/estilo": "1.0.0 1.0.1 2.0.0 3.0.0 3.1.0 3.1.1 4.0.0 5.0.0 5.0.1",
    "seele/mesa": "1.2.0 1.2.1 2.0.0 3.0.0 3.1.0 3.1.1 4.0.0 4.0.1 5.0.0 5.0.1 5.1.0",
    "seele/multiplayer": "1.0.0 1.0.1 1.0.2 1.1.0",
    "seele/perfis": "1.0.0 1.2.1 1.2.2 2.0.0 3.0.0 3.1.0 3.1.1 3.2.0 3.3.0 3.3.1 4.0.0 5.0.0",
}


def _conferir_par(versao, conserto, nome="seele/mesa", publicadas=None):
    catalogo = {"mods": [{"id": nome, "versoes": [
        {"versao": v, "hash": RESUMO} for v in publicadas or (versao, conserto)
    ]}]}
    # O conserto primeiro: a `versao` nova pode ser igual ao `1.2.1` do modelo.
    trecho = UM_MOD.replace('"1.2.1"', f'"{conserto}"').replace(
        'versao = "1.2.0"', f'versao = "{versao}"'
    ).replace("alguem/ruim", nome)
    conferir_os_do_catalogo(montar(trecho, LISTAS, AGORA), catalogo)


@pytest.mark.parametrize("nome", PUBLICADAS)
def test_entre_as_publicadas_so_o_conserto_mais_novo_passa(nome):
    versoes = PUBLICADAS[nome].split()
    for i, versao in enumerate(versoes):
        for conserto in versoes[i + 1:]:
            _conferir_par(versao, conserto, nome, versoes)
        for conserto in versoes[:i]:
            with pytest.raises(Recusado) as erro:
                _conferir_par(versao, conserto, nome, versoes)
            assert erro.value.codigo == "conserto-invalido"


@pytest.mark.parametrize(
    ("antiga", "nova"),
    [
        ("5.9.0", "5.10.0"), ("9.0.0", "10.0.0"), ("5.0.9", "5.0.10"), ("1.2", "1.2.1"),
        ("1.2.0-beta", "1.2.1"), ("1." + "9" * 5000, "2.0"),
    ],
    ids=["meio", "primeira", "ultima", "partes-a-menos", "com-sufixo", "numero-gigante"],
)
def test_as_partes_da_versao_do_mod_sao_numeros(antiga, nova):
    _conferir_par(antiga, nova)
    with pytest.raises(Recusado) as erro:
        _conferir_par(nova, antiga)
    assert erro.value.codigo == "conserto-invalido"
    assert f"[[mods]] nº 1, seele/mesa {nova}: corrigido_em = " in erro.value.detalhe
    assert "é mais antiga que a versão revogada" in erro.value.detalhe


@pytest.mark.parametrize(
    ("uma", "outra"),
    [("1.2", "1.2.0"), ("1.2.0", "1.2.0-beta"), ("1.2.0", "1.2.0-1"), ("final", "1.2.0")],
)
def test_sem_saber_qual_mod_e_mais_novo_o_conserto_passa(uma, outra):
    # A versão é do autor, e o SEELE não a interpreta: só se recusa o que é certo.
    _conferir_par(uma, outra)
    _conferir_par(outra, uma)


@pytest.mark.parametrize(
    ("antiga", "nova"),
    [
        ("2.0.5", "2.0.7"), ("2.0.9", "2.0.10"), ("0.9.17", "0.10.0"), ("1.2.0", "2.0.0"),
        # O contrário do SemVer: o sufixo é a mesma versão refeita, e saiu depois.
        ("0.10.5", "0.10.5-1"), ("0.10.4-1", "0.10.4-4"), ("0.10.4-9", "0.10.4-10"),
        ("0.10.4-4", "0.10.5"),
        pytest.param("2.0." + "9" * 5000, "2.1.0", id="numero-gigante"),
    ],
)
def test_conserto_do_produto_mais_antigo_e_recusado(antiga, nova):
    def com(versao, conserto):
        trecho = PRODUTO_2_1.replace("2.1.1", "CONSERTO").replace("2.1.0", versao)
        return montar(UM_PRODUTO + trecho.replace("CONSERTO", conserto), LISTAS, AGORA)

    assert com(antiga, nova)["versoes_do_produto"][1]["corrigido_em"] == nova
    with pytest.raises(Recusado) as erro:
        com(nova, antiga)
    assert erro.value.codigo == "conserto-invalido"
    assert f"[[versoes_do_produto]] nº 2, {nova}: corrigido_em = " in erro.value.detalhe
    assert "é mais antiga que a versão revogada" in erro.value.detalhe


def test_a_versao_revogada_de_outro_mod_nao_invalida_o_conserto():
    catalogo = {"mods": CATALOGO["mods"] + [
        {"id": "outro/mod", "versoes": [{"versao": "5.1.0", "hash": "ef" * 32}]},
    ]}
    do_outro = SEM_CONSERTO.replace("alguem/ruim", "outro/mod").replace("1.2.0", "5.1.0")
    conferir_os_do_catalogo(montar(_da_mesa("5.0.0", "5.1.0") + do_outro, LISTAS, AGORA), catalogo)


@pytest.mark.parametrize("tabela", TABELAS)
@pytest.mark.parametrize(
    ("valor", "data", "segundos"),
    [
        (1612202622, "16/12/2026, 22h", 1612202599),
        (1801202622, "18/01/2026, 22h", 1801202599),
        (1801202700, "18/01/2027, 0h", 1801202699),
        (1612202023, "16/12/2020, 23h", 1612201999),
        (3112209923, "31/12/2099, 23h", 3112209899),
    ],
)
def test_data_com_hora_escrita_como_numero_e_recusada(tabela, valor, data, segundos):
    def com(desde):
        return montar(TABELAS[tabela].replace(_DESDE[tabela], str(desde)), LISTAS, 4102444800)

    with pytest.raises(Recusado) as erro:
        com(valor)
    assert erro.value.codigo == "desde-escrito-como-data"
    for parte in (f"[[{tabela}]] nº 1", f"desde = {valor}", data, str(segundos)):
        assert parte in erro.value.detalhe
    # O número que a mensagem oferece passa.
    assert com(segundos)[tabela][0]["desde"] == segundos


@pytest.mark.parametrize(
    "valor",
    [
        1612202624,  # 24h
        1613202622,  # mês 13
        1600202622,  # mês 0
        3102202622,  # 31 de fevereiro
        1612201922,  # antes de 2020
        1612210022,  # depois de 2099
    ],
)
def test_segundos_que_nao_formam_data_com_hora_continuam_aceitos(valor):
    r = montar(UM_MOD.replace("1757050000", str(valor)), LISTAS, 4102444800)
    assert r["mods"][0]["desde"] == valor
