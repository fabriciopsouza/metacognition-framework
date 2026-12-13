#!/usr/bin/env python3
"""pacote.py — kit da skill pacote-publicacao: gera, mede, verifica e compara o pacote de um objeto da camada final
(Refined) que um terceiro publica. Agnóstico: tudo o que é do objeto vem do manifesto; tudo o que é do publicador vem do
perfil. Nenhuma regra de negócio, nome de empresa, pessoa ou tabela neste arquivo.

Plataforma: BigQuery (único uso real; outra plataforma é limite declarado). Só biblioteca padrão.

Uso:
    python pacote.py iniciar <projeto-alvo> <objeto> --biblioteca <raiz> --publicador <slug>     (entrada da skill)
    python pacote.py resolver-perfil --biblioteca <raiz> --publicador <slug>
    python pacote.py gerar <manifesto.json> <saida> (--perfil <perfil.json> | --biblioteca <raiz> --publicador <slug>)
    python pacote.py medir-sql <manifesto.json> [--ambiente prd]
    python pacote.py verificar <pacote> (--perfil <perfil.json> | --biblioteca <raiz> --publicador <slug>) [--gravar-et]
    python pacote.py hash <script.sql>        (sha256 do SQL executado, para a prova; gravar no momento da execução)
    python pacote.py comparar --gerado <pasta> --git <repo> --ref <commit> --politica <politica.json> [--mutacao <lista>]
rc: 0 passa; 1 reprova (verificar com FALHA, comparar com diferença fora da política); 2 erro de uso ou entrada.
"""
import argparse
import csv
import io
import json
import os
import re
import subprocess
import sys

KIT = "kit pacote-publicacao"
FORMAS = ("A", "B")


class ErroUso(Exception):
    pass


# ---------------------------------------------------------------- leitura

def ler_json(caminho, oque):
    try:
        with open(caminho, encoding="utf-8-sig") as fh:
            dado = json.load(fh)
    except (OSError, ValueError) as e:
        raise ErroUso(f"{oque} ilegível ({caminho}): {e}")
    if not isinstance(dado, dict):
        raise ErroUso(f"{oque}: o JSON tem de ser um objeto ({caminho})")
    return dado


def rel_seguro(rel):
    """Caminho relativo ao pacote: sem absoluto, sem unidade (em nenhum componente), sem `..`."""
    if not isinstance(rel, str) or not rel or rel.startswith(("/", "\\")) or ":" in rel \
            or any(p in ("", ".", "..") for p in re.split(r"[\\/]", rel)):
        raise ErroUso(f"caminho fora do pacote ou inválido: {rel!r}")
    return rel


def dentro(raiz, rel):
    """Caminho do arquivo, conferido pelo caminho resolvido (link e junção inclusos) contra a raiz resolvida."""
    cam = os.path.join(raiz, *rel_seguro(rel).replace("\\", "/").split("/"))
    r, c = os.path.realpath(raiz), os.path.realpath(cam)
    if os.path.commonpath([os.path.normcase(r), os.path.normcase(c)]) != os.path.normcase(r):
        raise ErroUso(f"caminho resolve fora do pacote: {rel!r}")
    return cam


IDENT_SQL = re.compile(r"^[a-z][a-z0-9_]{0,127}$")
PROJETO = re.compile(r"^[a-z][a-z0-9-]{4,61}[a-z0-9]$")


TIPOS_COLUNA = {"STRING", "INT64", "NUMERIC", "BIGNUMERIC", "FLOAT64", "BOOL", "DATE", "DATETIME", "TIMESTAMP", "TIME", "BYTES",
                "JSON", "GEOGRAPHY"}
TIPOS_VERIF = {"chave_unica", "grao_nao_nulo", "cobertura", "descricao", "rotulos", "linha_a_linha", "chave_declarada",
               "origens_da_view", "sql"}
CAMPOS_LINHA = [("pacote", "versao"), ("pacote", "codigo_projeto"), ("pacote", "nome_projeto"), ("carga", "nota"),
                ("carga", "acao_se_falha"), ("prerequisito", "acao_se_diferente")]


def sem_ponto_e_virgula(x):
    return ";" not in re.sub(r"'(?:[^'\\]|\\.)*'", "", str(x))


def validar_manifesto(m):
    """Tudo o que entra cru no SQL ou no caminho de arquivo, conferido antes de gerar, medir ou verificar."""
    validar_identificadores(m)
    ruins = []
    for sec, campo in CAMPOS_LINHA:
        v = (m.get(sec) or {}).get(campo)
        if v is not None and re.search(r"[\r\n]", str(v)):
            ruins.append(f"{sec}.{campo} com quebra de linha (entra em comentário SQL)")
    for amb, a in m["ambientes"].items():
        if re.search(r"[\r\n]", str(a.get("nota_origem", ""))):
            ruins.append(f"ambientes.{amb}.nota_origem com quebra de linha")
    for k in m["colunas"]:
        if str(k.get("tipo", "")).upper() not in TIPOS_COLUNA:
            ruins.append(f"coluna {k.get('nome')}: tipo {k.get('tipo')!r}")
        if not sem_ponto_e_virgula(k.get("expr", "")):
            ruins.append(f"coluna {k.get('nome')}: expressão com ';'")
    conf = m["conferencia"]
    for v in conf["verificacoes"]:
        if not re.fullmatch(r"[A-Z][A-Za-z0-9]{0,9}", str(v.get("codigo", ""))) or v.get("codigo") in ("F1", "COB"):
            ruins.append(f"código de verificação {v.get('codigo')!r}")
        if v.get("tipo") not in TIPOS_VERIF:
            ruins.append(f"verificação {v.get('codigo')}: tipo {v.get('tipo')!r}")
        if v.get("modo") not in ("bloqueia", "informa"):
            ruins.append(f"verificação {v.get('codigo')}: modo tem de ser 'bloqueia' ou 'informa'")
        for campo in ("obtido", "condicao", "ref_chaves", "ref_tabela"):
            if campo in v and not sem_ponto_e_virgula(v[campo]):
                ruins.append(f"verificação {v.get('codigo')}: {campo} com ';'")
        if "ref_tabela" in v and not IDENT_SQL.match(str(v["ref_tabela"])):
            ruins.append(f"verificação {v.get('codigo')}: ref_tabela")
    for campo in ("regra_sql", "chaves_origem_sql", "impressao_sql"):
        if not sem_ponto_e_virgula(m.get(campo, "")):
            ruins.append(f"{campo} com ';' (uma instrução só)")
    if not sem_ponto_e_virgula(conf.get("ctes", "")):
        ruins.append("conferencia.ctes com ';'")
    reservados = {"manifesto.json", "checklist-envio.json", "checklist-envio.xlsx", "DE-PARA-TD-RF.md", "DE-PARA-TD-RF.csv"}
    for rel in m.get("documentos", {}):
        try:
            rel_seguro(rel)
        except ErroUso as e:
            ruins.append(str(e))
            continue
        if not rel.lower().endswith(".md") or rel in reservados or rel.lower().startswith(("sql/", "carga/", "evidencias/")):
            ruins.append(f"documento {rel!r}: tem de ser .md fora de sql/, carga/ e evidencias/ e sem nome reservado")
    if ruins:
        raise ErroUso("manifesto inválido: " + "; ".join(ruins[:5]))


def validar_identificadores(m):
    """Nomes que entram crus no SQL: validados antes (o texto livre entra por lit())."""
    o, c = m["objeto"], m["conferencia"]
    nomes = [m["dataset"]["nome"], o["prefixo"], o["chave"], c["tabela"], c["prefixo"]] + [k["nome"] for k in m["colunas"]] \
        + list(m.get("colunas_grao", [])) + list(o.get("cluster") or []) + [x["tabela"] for x in m["origens"]] \
        + [x for x in (o.get("view"), o.get("tabela")) if x]
    nomes += [x.get("carimbo") for x in m["origens"] if x.get("carimbo")]
    nomes += [k for x in m["origens"] for k in (x.get("chave_natural") or [])]
    ruins = [x for x in nomes if not IDENT_SQL.match(str(x))]
    for amb, a in m["ambientes"].items():
        partes = str(a["origem"]).split(".")
        if not PROJETO.match(str(a["projeto"])) or len(partes) != 2 or not PROJETO.match(partes[0]) or not IDENT_SQL.match(partes[1]):
            ruins.append(f"{amb}: projeto ou origem")
    if not re.fullmatch(r"\[[a-z0-9_]{1,40}\]", str(m["pacote"]["marca"])):
        ruins.append("marca (formato [minusculas_e_digitos])")
    if not re.fullmatch(r"[A-Z0-9]{2,8}-(SR|PED|DEC|INF|FB)-\d{8}-\d{2}", str(m["pacote"]["codigo"])):
        ruins.append("código do pacote")
    if ruins:
        raise ErroUso("identificador inválido no manifesto: " + ", ".join(map(str, ruins[:5])))


def resolver_perfil(biblioteca, publicador):
    """Acha o perfil do publicador na biblioteca da empresa já resolvida (regra de isolamento: uma biblioteca por empresa)."""
    if not biblioteca or not os.path.isdir(biblioteca):
        raise ErroUso(f"biblioteca da empresa não encontrada ({biblioteca}): resolva a empresa antes; sem resolução, "
                      "perguntar ao dono")
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,40}", publicador or ""):
        raise ErroUso(f"publicador inválido ({publicador!r}): use o slug do perfil (minúsculas, dígitos e hífen)")
    caminho = os.path.join(biblioteca, "governanca", f"perfil-publicador-{publicador}.json")
    if not os.path.isfile(caminho):
        raise ErroUso(f"perfil ausente: {caminho}. Sem perfil do publicador, perguntar ao dono os critérios e registrar o "
                      "perfil na biblioteca antes de desenhar")
    perfil = ler_json(caminho, "perfil")
    if perfil.get("publicador", {}).get("slug") != publicador:
        raise ErroUso(f"perfil {caminho} declara outro publicador ({perfil.get('publicador', {}).get('slug')!r})")
    return caminho, perfil


def carregar_perfil(args):
    if getattr(args, "perfil", None):
        return args.perfil, ler_json(args.perfil, "perfil")
    if getattr(args, "biblioteca", None) and getattr(args, "publicador", None):
        return resolver_perfil(args.biblioteca, args.publicador)
    raise ErroUso("informe --perfil, ou --biblioteca e --publicador")


# ---------------------------------------------------------------- texto e SQL

MARCADOR = re.compile(r"\{(origem|colunas|X|projeto|dataset|chave|conferencia|regiao)\}")


def sub(texto, **valores):
    """Troca só os marcadores conhecidos que vierem nos valores; o resto do texto (inclusive chaves) fica como está."""
    return MARCADOR.sub(lambda m: str(valores[m.group(1)]) if m.group(1) in valores else m.group(0), texto)


def lit(s):
    return "'" + s.replace("\\", "\\\\").replace("'", "\\'") + "'"


class Ctx:
    """Manifesto + perfil + ambiente: tudo o que os geradores leem."""

    def __init__(self, m, perfil, amb):
        self.m, self.perfil, self.amb = m, perfil, amb
        a = m["ambientes"][amb]
        self.proj, self.src, self.nota_origem = a["projeto"], a["origem"], a["nota_origem"]
        self.regiao = perfil["plataforma"]["regiao"]
        self.publicador = perfil["publicador"]["nome"]
        p = m["pacote"]
        self.codigo, self.versao, self.marca = p["codigo"], p["versao"], p["marca"]
        # no LIKE o `_` é curinga: escapado, a guarda reconhece só a marca exata
        self.marca_like = self.marca.replace("_", "\\\\_")
        self.ds = m["dataset"]["nome"]
        o = m["objeto"]
        self.view, self.tab, self.chave, self.pfx = o.get("view"), o.get("tabela"), o["chave"], o["prefixo"]
        c = m["conferencia"]
        self.cnf, self.cp = c["tabela"], c["prefixo"]
        self.formas = [f for f in FORMAS if f in m["formas"]]
        self.colunas = m["colunas"]
        self.ncol = len(self.colunas)

    def rotulos(self):
        return [(k, v.replace("{ambiente}", self.amb)) for k, v in self.m["rotulos"]["pares"]]

    def rot_sql(self):
        return "[" + ", ".join(f"({lit(k)}, {lit(v)})" for k, v in self.rotulos()) + "]"

    def regra(self):
        exprs = ",\n  ".join(f"{c['expr']} AS {c['nome']}" for c in self.colunas)
        return sub(self.m["regra_sql"], origem=self.src, colunas=exprs)

    def cab(self, titulo):
        return (f"-- {titulo}\n-- Gerado por {KIT} ({self.amb}). Nao editar a mao. Pacote {self.codigo} {self.versao}.\n"
                f"-- Executar com a localizacao de processamento {self.regiao} (console: Mais > Configuracoes da consulta > Local).\n"
                f"-- Projeto {self.proj}, dataset {self.ds}, origem {self.src}{self.nota_origem}\n")

    def esquema_regiao(self):
        return f"`{self.proj}`.`region-{self.regiao}`.INFORMATION_SCHEMA"

    def trava(self, nome):
        return f"""IF EXISTS (SELECT 1 FROM `{self.proj}.{self.ds}.INFORMATION_SCHEMA.TABLES` WHERE table_name = '{nome}')
   AND NOT EXISTS (SELECT 1 FROM `{self.proj}.{self.ds}.INFORMATION_SCHEMA.TABLE_OPTIONS`
                   WHERE table_name = '{nome}' AND option_name = 'description' AND option_value LIKE '%{self.marca_like}%') THEN
  RAISE USING MESSAGE = 'ABORTA: {nome} existe sem a marca {self.marca}; objeto alheio, nada foi alterado';
END IF;
"""

    def trava_dataset(self):
        sch = self.esquema_regiao()
        return f"""IF EXISTS (SELECT 1 FROM {sch}.SCHEMATA WHERE schema_name = '{self.ds}')
   AND NOT EXISTS (SELECT 1 FROM {sch}.SCHEMATA_OPTIONS
                   WHERE schema_name = '{self.ds}' AND option_name = 'description' AND option_value LIKE '%{self.marca_like}%') THEN
  RAISE USING MESSAGE = 'ABORTA: dataset {self.ds} existe sem a marca {self.marca}; dataset alheio, nada foi alterado';
END IF;
"""

    def impressao(self):
        return sub(self.m["impressao_sql"], origem=self.src)


def sql_dataset(c):
    desc = lit(c.m["dataset"]["descricao"] + " " + c.marca)
    return (c.cab(f"00 dataset {c.ds} (cria se nao existe; ajusta descricao e rotulos so se o dataset for do pacote)")
            + f"-- Limite: o ALTER SCHEMA regrava TODOS os rotulos do dataset; rotulo acrescentado depois pela {c.publicador} "
              "se perde se o script for reexecutado.\n"
            + c.trava_dataset() + f"""CREATE SCHEMA IF NOT EXISTS `{c.proj}.{c.ds}`
OPTIONS(location = '{c.regiao}', description = {desc});
ALTER SCHEMA `{c.proj}.{c.ds}` SET OPTIONS(
  description = {desc},
  labels = {c.rot_sql()});
""")


def sql_view(c):
    cols = ",\n  ".join(f"{k['nome']} OPTIONS(description = {lit(k['descricao'])})" for k in c.colunas)
    return (c.cab(f"01A forma A: view {c.view} (sem copia; frescor = o da Trusted; sem DAG para o dado)")
            + c.trava(c.view) + f"""CREATE OR REPLACE VIEW `{c.proj}.{c.ds}.{c.view}`
(
  {cols}
)
OPTIONS(description = {lit(c.m['objeto']['descricao'] + ' Forma A (view).')}, labels = {c.rot_sql()})
AS
{c.regra()};
""")


def sql_tabela(c):
    cols = ",\n  ".join(f"{k['nome']} {k['tipo']}{' NOT NULL' if k['nome'] == c.chave else ''} "
                        f"OPTIONS(description = {lit(k['descricao'])})" for k in c.colunas)
    g = c.m["objeto"].get("guarda_esquema_anterior")
    guarda = ""
    if g:
        guarda = f"""IF EXISTS (SELECT 1 FROM `{c.proj}.{c.ds}.INFORMATION_SCHEMA.TABLES` WHERE table_name = '{c.tab}')
   AND NOT EXISTS (SELECT 1 FROM `{c.proj}.{c.ds}.INFORMATION_SCHEMA.COLUMNS` WHERE table_name = '{c.tab}' AND column_name = '{c.chave}') THEN
  RAISE USING MESSAGE = {lit(g['mensagem'])};
END IF;
"""
    cluster = c.m["objeto"].get("cluster") or []
    return (c.cab(f"01B forma B: tabela {c.tab} (carga por DAG: carga/{c.amb}_forma_B/)") + c.trava(c.tab) + guarda
            + f"""CREATE TABLE IF NOT EXISTS `{c.proj}.{c.ds}.{c.tab}`
(
  {cols},
  PRIMARY KEY ({c.chave}) NOT ENFORCED
)
""" + (f"CLUSTER BY {', '.join(cluster)}\n" if cluster else "")
            + f"OPTIONS(description = {lit(c.m['objeto']['descricao'] + ' Forma B (tabela, carga por DAG).')}, "
              f"labels = {c.rot_sql()});\n")


def chaves_origem(c):
    return sub(c.m["chaves_origem_sql"], origem=c.src)


def sql_carga(c):
    nomes = ", ".join(k["nome"] for k in c.colunas)
    tabela = f"`{c.proj}.{c.ds}.{c.tab}`"
    k_tab = f"SELECT {', '.join(c.m['colunas_grao'])} FROM {tabela}"
    n = len(c.m["origens"])
    carga = c.m["carga"]
    return (c.cab(f"01 carga da forma B: substitui o conteudo de {c.tab} numa transacao (leitura consistente das {n} origens)")
            + c.trava(c.tab)
            + f"""-- Os ASSERT dentro da transacao desfazem a carga se a origem vier vazia, se a chave repetir ou vier nula, ou se o CONJUNTO
-- de chaves diferir do da origem (nos dois sentidos): a tabela fica com a ultima carga confirmada ({carga['nota']}).
BEGIN TRANSACTION;
DELETE FROM {tabela} WHERE TRUE;
INSERT INTO {tabela} ({nomes})
{c.regra()};
ASSERT (SELECT COUNT(*) FROM {tabela}) > 0
  AS 'ABORTA: origem vazia; carga desfeita, a tabela segue com a carga anterior';
ASSERT (SELECT COUNT(*) = COUNT(DISTINCT {c.chave}) AND COUNTIF({c.chave} IS NULL) = 0 FROM {tabela})
  AS 'ABORTA: chave repetida ou nula; carga desfeita, a tabela segue com a carga anterior';
ASSERT NOT EXISTS ({k_tab} EXCEPT DISTINCT {chaves_origem(c)})
   AND NOT EXISTS ({chaves_origem(c)} EXCEPT DISTINCT {k_tab})
  AS 'ABORTA: chaves diferentes das da origem; carga desfeita, a tabela segue com a carga anterior';
COMMIT TRANSACTION;
-- Em seguida: sql/{c.amb}/03B_conferencia_tabela.{c.amb}.sql. FALHA na conferencia: {carga['acao_se_falha']}.
""")


def sql_decide(c, forma):
    obj = c.tab if forma == "B" else c.view
    agir = "CARREGAR" if forma == "B" else "CONFERIR"
    p = c.cp
    if forma == "B":
        titulo = "00 disparo da DAG da forma B: CARREGAR ou AGUARDAR (rodar de hora em hora)"
        regra = """-- Regra: CARREGAR quando (1) nao ha conferencia aprovada; (2) a ULTIMA conferencia (qualquer) nao foi aprovada; (3) a impressao
-- atual da origem e nula; (4) a tabela mudou depois da ultima conferencia aprovada (carga sem conferencia aprovada); (5) a ultima
-- CARGA (hora de modificacao da tabela) tem 24 h ou mais; (6) a impressao atual difere da gravada na ultima aprovada. Senao AGUARDAR.
-- Carga aprovada = conferencia com COB = PASSA e nenhuma FALHA. A DAG suspende e alerta depois de duas falhas seguidas (README)."""
        idade = "TIMESTAMP_DIFF(CURRENT_TIMESTAMP(), (SELECT t FROM obj), HOUR) >= 24"
    else:
        titulo = "00 disparo da conferencia da forma A: CONFERIR ou AGUARDAR (rodar de hora em hora)"
        regra = """-- Regra: CONFERIR quando (1) nao ha conferencia aprovada; (2) a ULTIMA conferencia nao foi aprovada; (3) a impressao atual da
-- origem e nula; (4) a view mudou depois da ultima aprovada; (5) a ultima aprovada tem 24 h ou mais; (6) a impressao atual difere da
-- gravada na ultima aprovada (a Trusted recebeu carga: o dado da view mudou). Senao AGUARDAR. A aprovacao vale para a impressao F1."""
        idade = "TIMESTAMP_DIFF(CURRENT_TIMESTAMP(), (SELECT quando FROM aprov), HOUR) >= 24"
    return (c.cab(titulo) + regra + f"""
WITH execs AS (
  SELECT {p}_cod_execucao, MAX({p}_dat_execucao) AS quando,
    COUNTIF({p}_cod_verificacao = 'COB' AND {p}_cod_resultado = 'PASSA') = 1 AND COUNTIF({p}_cod_resultado = 'FALHA') = 0 AS aprovada,
    MAX(IF({p}_cod_verificacao = 'F1', {p}_txt_obtido, NULL)) AS impressao
  FROM `{c.proj}.{c.ds}.{c.cnf}`
  WHERE {p}_nom_objeto = '{obj}'
  GROUP BY {p}_cod_execucao
),
ultima AS (SELECT * FROM execs ORDER BY quando DESC LIMIT 1),
aprov AS (SELECT * FROM execs WHERE aprovada ORDER BY quando DESC LIMIT 1),
obj AS (SELECT TIMESTAMP_MILLIS(last_modified_time) AS t FROM `{c.proj}.{c.ds}.__TABLES__` WHERE table_id = '{obj}'),
atual AS (SELECT {c.impressao()} AS impressao)
SELECT
  CASE
    WHEN (SELECT COUNT(*) FROM aprov) = 0 THEN '{agir}'
    WHEN NOT (SELECT aprovada FROM ultima) THEN '{agir}'
    WHEN (SELECT impressao FROM atual) IS NULL THEN '{agir}'
    WHEN (SELECT t FROM obj) > (SELECT quando FROM aprov) THEN '{agir}'
    WHEN {idade} THEN '{agir}'
    WHEN (SELECT impressao FROM aprov) IS DISTINCT FROM (SELECT impressao FROM atual) THEN '{agir}'
    ELSE 'AGUARDAR'
  END AS acao,
  (SELECT impressao FROM aprov) AS impressao_ultima_aprovada,
  (SELECT impressao FROM atual) AS impressao_atual,
  (SELECT aprovada FROM ultima) AS ultima_execucao_aprovada;
""")


def sql_cnf(c):
    p, conf = c.cp, c.m["conferencia"]
    objetos = " ou ".join(x for x in ([c.view] if "A" in c.formas else []) + ([c.tab] if "B" in c.formas else []))
    return (c.cab(f"02 tabela de conferencia {c.cnf} (uma linha por verificacao e execucao; preserva o historico)") + c.trava(c.cnf)
            + f"""CREATE TABLE IF NOT EXISTS `{c.proj}.{c.ds}.{c.cnf}`
(
  {p}_chv_ide STRING NOT NULL OPTIONS(description = 'Chave primaria: id da execucao + codigo da verificacao.'),
  {p}_cod_verificacao STRING OPTIONS(description = {lit(conf['desc_codigo'])}),
  {p}_nom_objeto STRING OPTIONS(description = 'Objeto conferido ({objetos}).'),
  {p}_dsc_verificacao STRING OPTIONS(description = 'O que a verificacao confere.'),
  {p}_txt_esperado STRING OPTIONS(description = 'Resultado esperado.'),
  {p}_txt_obtido STRING OPTIONS(description = 'Resultado obtido (numero, contagem ou impressao da origem).'),
  {p}_cod_resultado STRING OPTIONS(description = 'PASSA, FALHA ou INFORMA. Verificacao ausente ou sem resultado conta como FALHA pela linha COB.'),
  {p}_txt_detalhe STRING OPTIONS(description = 'Detalhe para quem investiga a FALHA ou a informacao.'),
  {p}_dat_execucao TIMESTAMP OPTIONS(description = 'Momento da execucao da conferencia, em UTC.'),
  {p}_cod_execucao STRING OPTIONS(description = 'Identificador da execucao (UUID): agrupa as linhas de uma conferencia.'),
  PRIMARY KEY ({p}_chv_ide) NOT ENFORCED
)
OPTIONS(description = {lit(conf['descricao'] + ' Pacote ' + c.codigo + '. ' + c.marca)},
        labels = {c.rot_sql()});
""")


def pares_rotulo(c):
    return "[" + ", ".join(lit(f'STRUCT("{k}", "{v}")') for k, v in c.rotulos()) + "]"


def verificacao_padrao(c, v, alvo):
    """Verificações de forma fixa (o texto de descrição e de esperado pode ser trocado pelo manifesto)."""
    X = f"`{c.proj}.{c.ds}.{alvo}`"
    tipo, ch = v["tipo"], c.chave
    grao = c.m["colunas_grao"]
    nrot = len(c.rotulos())
    if tipo == "chave_unica":
        return "chave unica", "0 repetidas", f"(SELECT COUNT(*) - COUNT(DISTINCT {ch}) FROM {X})", "obt = 0"
    if tipo == "grao_nao_nulo":
        cond = " OR ".join(f"{x} IS NULL" for x in [ch] + grao)
        return "chave e campos do grao nao nulos", "0 linhas", f"(SELECT COUNTIF({cond}) FROM {X})", "obt = 0"
    if tipo == "cobertura":
        k_x = f"SELECT {', '.join(grao)} FROM {X}"
        k_r, ref = v["ref_chaves"], v["ref_tabela"]
        return (None, "diferenca 0",
                f"""(SELECT (SELECT COUNT(*) FROM ({k_x} EXCEPT DISTINCT {k_r})) + (SELECT COUNT(*) FROM ({k_r} EXCEPT DISTINCT {k_x}))
           + ABS((SELECT COUNT(*) FROM {X}) - (SELECT COUNT(*) FROM {ref})))""", "obt = 0")
    if tipo == "descricao":
        return (f"descricao em todas as {c.ncol} colunas", f"{c.ncol} colunas, 0 sem descricao",
                f"""(SELECT COUNT(*) * 1000 + COUNTIF(description IS NULL OR TRIM(description) = '')
      FROM `{c.proj}.{c.ds}.INFORMATION_SCHEMA.COLUMN_FIELD_PATHS` WHERE table_name = '{alvo}')""", f"obt = {c.ncol * 1000}")
    if tipo == "rotulos":
        pares, sch = pares_rotulo(c), c.esquema_regiao()
        traco = "; " + ", ".join(f"{k} com hifen" for k in c.perfil["rotulos"]["com_traco"]) if c.perfil["rotulos"]["com_traco"] else ""
        return (f"rotulos com os valores exatos do pacote ({nrot} pares) no objeto, na tabela de conferencia e no dataset{traco}",
                f"{nrot * 3} pares encontrados",
                f"""(SELECT (SELECT COUNT(*) FROM UNNEST({pares}) pr, `{c.proj}.{c.ds}.INFORMATION_SCHEMA.TABLE_OPTIONS` o
                WHERE o.table_name = '{alvo}' AND o.option_name = 'labels' AND STRPOS(o.option_value, pr) > 0)
           + (SELECT COUNT(*) FROM UNNEST({pares}) pr, `{c.proj}.{c.ds}.INFORMATION_SCHEMA.TABLE_OPTIONS` o
                WHERE o.table_name = '{c.cnf}' AND o.option_name = 'labels' AND STRPOS(o.option_value, pr) > 0)
           + (SELECT COUNT(*) FROM UNNEST({pares}) pr, {sch}.SCHEMATA_OPTIONS o
                WHERE o.schema_name = '{c.ds}' AND o.option_name = 'labels' AND STRPOS(o.option_value, pr) > 0))""",
                f"obt = {nrot * 3}")
    if tipo == "linha_a_linha":
        return ("objeto = consulta da regra sobre a origem, linha a linha em todas as colunas (diferenca nos dois sentidos)", "0 linhas",
                f"""(SELECT (SELECT COUNT(*) FROM (SELECT * FROM {X} EXCEPT DISTINCT SELECT * FROM regra))
             + (SELECT COUNT(*) FROM (SELECT * FROM regra EXCEPT DISTINCT SELECT * FROM {X})))""", "obt = 0")
    if tipo == "chave_declarada":
        return (f"chave primaria declarada em {ch}", "1",
                f"""(SELECT COUNT(*) FROM `{c.proj}.{c.ds}.INFORMATION_SCHEMA.KEY_COLUMN_USAGE`
      WHERE table_name = '{alvo}' AND column_name = '{ch}' AND constraint_name LIKE '%pk%')""", "obt = 1")
    if tipo == "origens_da_view":
        esperado = ",".join(sorted(f"{c.src}.{o['tabela']}" for o in c.m["origens"]))
        n = len(c.m["origens"])
        return (f"a view referencia exatamente as {n} origens declaradas ({v['nota'][c.amb]})", "1",
                f"""(SELECT COUNTIF(ARRAY_TO_STRING(ARRAY(SELECT DISTINCT x FROM UNNEST(REGEXP_EXTRACT_ALL(view_definition, r'`([^`]+)`')) AS x ORDER BY x), ',')
                   = '{esperado}')
      FROM `{c.proj}.{c.ds}.INFORMATION_SCHEMA.VIEWS` WHERE table_name = '{alvo}')""", "obt = 1")
    if tipo == "sql":
        return (None, None, sub(v["obtido"], X=X, origem=c.src, projeto=c.proj, dataset=c.ds, chave=ch), v["condicao"])
    raise ErroUso(f"verificação {v.get('codigo')}: tipo desconhecido {tipo!r}")


def verificacoes_da_forma(c, forma):
    alvo = c.tab if forma == "B" else c.view
    saida = []
    for v in c.m["conferencia"]["verificacoes"]:
        if forma not in v["formas"]:
            continue
        dsc, esp, obt, cond = verificacao_padrao(c, v, alvo)
        dsc = v.get("descricao", dsc)
        if isinstance(dsc, dict):
            dsc = dsc[c.amb]
        esp = v.get("esperado", esp)
        if dsc is None or esp is None:
            raise ErroUso(f"verificação {v['codigo']}: descrição e esperado obrigatórios para o tipo {v['tipo']}")
        saida.append((v["codigo"], dsc, esp, obt, cond, v["modo"]))
    return saida


def sql_conferencia(c, forma):
    alvo = c.tab if forma == "B" else c.view
    p, conf = c.cp, c.m["conferencia"]
    v = verificacoes_da_forma(c, forma)
    contrato = conf["contrato"][forma]
    codigos = [x[0] for x in v] + ["F1"]
    if sorted(codigos) != sorted(contrato) or len(set(contrato)) != len(contrato):
        raise ErroUso(f"contrato da conferencia {forma} divergente: {codigos} x {contrato}")
    esperados = "[" + ", ".join(lit(x) for x in contrato) + "]"
    n = len(contrato)
    linhas = []
    for cod, dsc, esp, expr, cond, modo in v:
        senao = "'FALHA'" if modo == "bloqueia" else "'INFORMA'"
        linhas.append(f"""  SELECT '{cod}' AS cod, {lit(dsc)} AS dsc, {lit(esp)} AS esp, CAST(obt AS STRING) AS obt,
    IF(obt IS NULL, 'FALHA', IF({cond}, 'PASSA', {senao})) AS res, '' AS det
  FROM (SELECT {expr} AS obt)""")
    linhas.append(f"""  SELECT 'F1', {lit(conf['impressao_descricao'])},
    'informativo (nula: FALHA)', obt, IF(obt IS NULL, 'FALHA', 'INFORMA'), ''
  FROM (SELECT {c.impressao()} AS obt)""")
    corpo = "\n  UNION ALL\n".join(linhas)
    ctes = sub(conf["ctes"], origem=c.src)
    return (c.cab(f"03{forma} conferencia de {alvo}: grava em {c.cnf}; aceite = nenhuma FALHA e COB = PASSA")
            + f"""DECLARE id_execucao STRING DEFAULT GENERATE_UUID();
{c.trava(c.cnf)}{c.trava(alvo)}CREATE TEMP TABLE resultado AS
WITH {ctes},
regra AS (
{c.regra()}
)
{corpo};
-- COB: contrato explicito de {n} codigos; cada um exatamente uma vez, com resultado valido e obtido nao nulo, e nenhum codigo a mais
INSERT INTO `{c.proj}.{c.ds}.{c.cnf}`
  ({p}_chv_ide, {p}_cod_verificacao, {p}_nom_objeto, {p}_dsc_verificacao, {p}_txt_esperado, {p}_txt_obtido,
   {p}_cod_resultado, {p}_txt_detalhe, {p}_dat_execucao, {p}_cod_execucao)
SELECT CONCAT(id_execucao, '-', cod), cod, '{alvo}', dsc, esp, obt, res, det, CURRENT_TIMESTAMP(), id_execucao FROM resultado
UNION ALL
SELECT CONCAT(id_execucao, '-COB'), 'COB', '{alvo}', 'cobertura: os {n} codigos do contrato presentes uma vez, com resultado e obtido, e nenhum a mais',
  '{n} de {n}; {n} linhas', CONCAT(CAST(ok AS STRING), ' de {n}; ', CAST(total AS STRING), ' linhas'),
  IF(ok = {n} AND total = {n}, 'PASSA', 'FALHA'), '', CURRENT_TIMESTAMP(), id_execucao
FROM (SELECT
  (SELECT COUNTIF(IFNULL(r.qt, 0) = 1) FROM UNNEST({esperados}) AS e
     LEFT JOIN (SELECT cod, COUNT(*) AS qt FROM resultado WHERE res IN ('PASSA', 'FALHA', 'INFORMA') AND obt IS NOT NULL GROUP BY cod) r
     ON r.cod = e) AS ok,
  (SELECT COUNT(*) FROM resultado) AS total);
SELECT {p}_cod_verificacao, {p}_cod_resultado, {p}_txt_obtido, {p}_txt_esperado, {p}_dsc_verificacao
FROM `{c.proj}.{c.ds}.{c.cnf}` WHERE {p}_cod_execucao = id_execucao ORDER BY {p}_cod_verificacao;
""")


def sql_prereq(m, perfil):
    a = m["ambientes"]["prd"]
    src, n = a["origem"], len(m["origens"])
    tabs = [o["tabela"] for o in m["origens"]]
    casos = "\n".join(f"    WHEN '{t}' THEN (SELECT COUNT(*) FROM `{src}.{t}`)" for t in tabs)
    return f"""-- 00 pre-requisitos (prd): a conta que publica le as {n} origens e elas sao tabelas fisicas. So leitura.
-- Gerado por {KIT}. Pacote {m['pacote']['codigo']} {m['pacote']['versao']}.
-- Esperado: {n} linhas com table_type = BASE TABLE e contagem > 0. Diferente: {m['prerequisito']['acao_se_diferente']}.
SELECT t.table_name, t.table_type,
  CASE t.table_name
{casos}
  END AS linhas
FROM `{src}.INFORMATION_SCHEMA.TABLES` t
WHERE t.table_name IN ({', '.join(lit(t) for t in tabs)})
ORDER BY 1;
"""


def de_para(m):
    o, cols = m["objeto"], m["colunas"]
    ncol, versao, codigo = len(cols), m["pacote"]["versao"], m["pacote"]["codigo"]
    formas = [f for f in FORMAS if f in m["formas"]]
    if formas == ["A", "B"]:
        objeto = f"Objeto: `{o['view']}` (forma A) ou `{o['tabela']}` (forma B), mesmas {ncol} colunas."
    elif formas == ["B"]:
        objeto = f"Objeto: `{o['tabela']}` (forma B), {ncol} colunas."
    else:
        objeto = f"Objeto: `{o['view']}` (forma A), {ncol} colunas."
    md = [f"# De-para: Trusted → Refined (pacote {versao})", "",
          f"Pacote {codigo} {versao} · gerado pelo {KIT}. {objeto} Origem: {m['de_para']['texto_origem']}.", "",
          "| # | Coluna Refined | Tipo | Origem | Descrição |", "|---|---|---|---|---|"]
    rows = []
    for i, k in enumerate(cols, 1):
        md.append(f"| {i} | `{k['nome']}` | {k['tipo']} | `{k['origem']}` | {k['descricao']} |")
        rows.append([i, k["nome"], k["tipo"], k["origem"], k["expr"], k["descricao"]])
    md += ["", "## Colunas da origem que ficam fora", "", "| Coluna | Motivo |", "|---|---|"]
    md += [f"| `{x}` | {mot} |" for x, mot in m["fora"]]
    buf = io.StringIO(newline="")
    w = csv.writer(buf, delimiter=";", lineterminator="\n")  # LF: é o que o git guarda (blob), qualquer que seja o checkout
    w.writerow(["ordem", "coluna_rf", "tipo", "origem", "expressao", "descricao"])
    w.writerows(rows)
    return "\n".join(md) + "\n", "﻿" + buf.getvalue()


# ---------------------------------------------------------------- documentos (blocos)

def formas_txt(formas):
    return " e ".join(f for f in FORMAS if f in formas)


def bloco_verificacoes(m):
    conf = m["conferencia"]
    linhas = ["| Código | O que confere | Forma | Esperado |", "|---|---|---|---|"]
    vistos = set()
    for v in conf["verificacoes"]:
        d = v["doc"]
        grupo = d.get("grupo")
        if grupo:
            if grupo in vistos:
                continue
            vistos.add(grupo)
        linhas.append(f"| {d.get('rotulo', v['codigo'])} | {d['o_que']} | {formas_txt(v['formas'])} | {d['esperado']} |")
    f1 = conf["f1_doc"]
    linhas.append(f"| F1 | {f1['o_que']} | {formas_txt(m['formas'])} | {f1['esperado']} |")
    ns = sorted({len(conf["contrato"][f]) for f in m["formas"]})
    n = str(ns[0]) if len(ns) == 1 else " ou ".join(map(str, ns))
    esperado = f"{n} de {n}" if len(ns) == 1 else "todos os do contrato"
    linhas.append(f"| COB | contrato explícito dos {n} códigos da forma: cada um uma vez, com resultado válido e obtido não nulo, "
                  f"e nenhum a mais | {formas_txt(m['formas'])} | {esperado} |")
    return "\n".join(linhas) + "\n"


def rotulo_sabotagem(s):
    cods = s["verificacoes"]
    return f"{cods[0]} a {cods[-1]}" if s.get("faixa") and len(cods) > 1 else ", ".join(cods)


def bloco_sabotagens(m):
    linhas = ["| Verificação | Sabotagem | Resultado | Arquivo, teste |", "|---|---|---|---|"]
    for s in m["sabotagens"]:
        linhas.append(f"| {rotulo_sabotagem(s)} | {s['mutacao']} | {s['resultado']} | {s['referencia']} |")
    return "\n".join(linhas) + "\n"


def bloco_rotulos(m):
    conf = {c["chave"]: c for c in m["rotulos"].get("conferencia", [])}
    linhas = ["| Rótulo | Valor | Fonte | Data | Evidência |", "|---|---|---|---|---|"]
    for k, v in m["rotulos"]["pares"]:
        c = conf.get(k, {})
        valor = " ou ".join(f"`{v.replace('{ambiente}', a)}`" for a in m["ambientes"]) if "{ambiente}" in v else f"`{v}`"
        linhas.append(f"| `{k}` | {valor} | {c.get('fonte', '—')} | {c.get('data', '—')} | {c.get('evidencia', '—')} |")
    return "\n".join(linhas) + "\n"


def bloco_colunas(m):
    linhas = ["| Coluna | Tipo | Descrição |", "|---|---|---|"]
    linhas += [f"| `{k['nome']}` | {k['tipo']} | {k['descricao']} |" for k in m["colunas"]]
    return "\n".join(linhas) + "\n"


CONF_INI, CONF_FIM = "<!-- conformidade:inicio -->", "<!-- conformidade:fim -->"


def bloco_conformidade(m):
    """Na geração, só o marcador: o conteúdo é gravado por `verificar --gravar-et`, depois das evidências."""
    return f"{CONF_INI}\nPendente: rodar `pacote.py verificar --gravar-et`.\n{CONF_FIM}\n"


GERADOS = {"verificacoes": bloco_verificacoes, "sabotagens": bloco_sabotagens, "rotulos": bloco_rotulos,
           "colunas": bloco_colunas, "conformidade": bloco_conformidade}
OBRIGATORIOS = {"README": ["verificacoes"], "EF": ["verificacoes"], "ACEITE": ["sabotagens"], "ET": ["rotulos", "conformidade"],
                "AVISO": ["colunas"]}


def documento(m, blocos):
    partes = []
    for b in blocos:
        if "texto" in b:
            partes.append(b["texto"])
        elif b.get("gerado") in GERADOS:
            partes.append(GERADOS[b["gerado"]](m))
        else:
            raise ErroUso(f"bloco de documento desconhecido: {b}")
    return "".join(partes)


# ---------------------------------------------------------------- checklist de envio (conteúdo do gerador de runbook)

def checklist_envio(m, perfil):
    """Conteúdo do gerador de runbook do framework (molde da Parte C), fase 6 Implantação: o envio do pacote."""
    pub = perfil["publicador"]["nome"]
    codigo = m["pacote"]["codigo"]
    passos = [
        (PASSOS_ENVIO[0], "1) Rode `pacote.py verificar` com o perfil do publicador. 2) Abra o JSON da saída.",
         "rc 0 (falhas e historicas vazias)"),
        (PASSOS_ENVIO[1], "1) Abra a seção de pendências do README. 2) Confira o dono e o prazo de cada uma.",
         "nenhuma pendência sem dono ou prazo"),
        (PASSOS_ENVIO[2], "1) Rode as consultas de medição na data do envio. 2) Atualize os números do README e da ET.",
         "números com a data de hoje"),
        (PASSOS_ENVIO[3], f"1) Abra o rascunho do e-mail. 2) Confira o código [{codigo}] no assunto e no rodapé. "
                          f"3) Confira que a pergunta a {pub} é só de fato.", "código igual nos dois lugares"),
        (PASSOS_ENVIO[4], "1) Peça ao dono a frase literal de envio. 2) Registre a frase com a data no histórico do pacote.",
         "frase registrada"),
        (PASSOS_ENVIO[5], "1) O dono anexa o pacote. 2) O dono envia o e-mail.", "e-mail nos enviados com o código no assunto"),
        (PASSOS_ENVIO[6], "1) Abra o registro de envio do projeto. 2) Acrescente a linha com a coluna Código.", "linha gravada"),
    ]
    erro = "Pare. Não repita. Copie o texto exato da mensagem e avise o solicitante."
    roteiro = [["6 Implantação", f"1.{i}", f"{a} {b} Deu certo: {c}.", f"Runbook Envio, passo {i}", erro]
               for i, (a, b, c) in enumerate(passos, 1)]
    return {
        "titulo": f"Checklist de envio do pacote {codigo} a {pub}",
        "leia_antes": {"passos": ["Siga o Roteiro de cima para baixo, uma linha por vez.",
                                  "Marque o Status e a Data/hora de cada linha ao terminar.",
                                  "No passo 1.5, pare e espere a frase literal do dono antes de seguir."],
                       "regras": [f"{pub} publica e informa impedimento normativo; quem decide o desenho é o solicitante.",
                                  "Nada é enviado sem a frase literal do dono."],
                       "palavras": {"Pacote": "conjunto de SQL, documentos e evidências gerado pelo kit a partir do manifesto"}},
        "roteiro": roteiro,
        "como_colar": "Não se aplica a este roteiro.",
        "listas": {},
        "referencia": [["Verificação do pacote", "rc 0, nenhuma FALHA"]],
        "links": [["Pasta do pacote", ""], ["Registro de envio", ""]],
        "runbooks": {"Runbook Envio": [[f"{a} {b}", c] for a, b, c in passos]},
        "pendencias": [],
        "decisoes": [],
        "historico": [[f"v1 — pacote {codigo} {m['pacote']['versao']}", "Gerado pelo kit a partir do manifesto.", "Não se aplica."]],
    }


# ---------------------------------------------------------------- gerar

def arquivos_do_pacote(m, perfil):
    arqs = {}
    if "prerequisito" in m:
        arqs["sql/00_pre_requisitos_acesso.sql"] = sql_prereq(m, perfil)
    for amb in m["ambientes"]:
        c = Ctx(m, perfil, amb)
        arqs[f"sql/{amb}/00_dataset_{c.ds}.{amb}.sql"] = sql_dataset(c)
        if "A" in c.formas:
            arqs[f"sql/{amb}/01A_{c.view}.{amb}.sql"] = sql_view(c)
        if "B" in c.formas:
            arqs[f"sql/{amb}/01B_{c.tab}.{amb}.sql"] = sql_tabela(c)
        arqs[f"sql/{amb}/02_{c.cnf}.{amb}.sql"] = sql_cnf(c)
        if "A" in c.formas:
            arqs[f"sql/{amb}/03A_conferencia_view.{amb}.sql"] = sql_conferencia(c, "A")
            arqs[f"carga/{amb}_forma_A/00_decide_conferencia.{amb}.sql"] = sql_decide(c, "A")
        if "B" in c.formas:
            arqs[f"sql/{amb}/03B_conferencia_tabela.{amb}.sql"] = sql_conferencia(c, "B")
            arqs[f"carga/{amb}_forma_B/00_decide_carga.{amb}.sql"] = sql_decide(c, "B")
            arqs[f"carga/{amb}_forma_B/01_carga.{amb}.sql"] = sql_carga(c)
    md, csv_txt = de_para(m)
    arqs["DE-PARA-TD-RF.md"] = md
    arqs["DE-PARA-TD-RF.csv"] = csv_txt
    for rel, blocos in m.get("documentos", {}).items():
        arqs[rel] = documento(m, blocos)
    arqs["checklist-envio.json"] = json.dumps(checklist_envio(m, perfil), ensure_ascii=False, indent=1) + "\n"
    return arqs


def gerar(manifesto, saida, perfil):
    validar_perfil(perfil)
    m = ler_json(manifesto, "manifesto")
    conferir_perfil_em_uso(m, perfil)
    if os.path.isdir(saida) and os.listdir(saida):
        raise ErroUso(f"saída não vazia: {saida} (o kit não sobrescreve)")
    try:
        validar_manifesto(m)
        arqs = arquivos_do_pacote(m, perfil)
    except KeyError as e:
        raise ErroUso(f"manifesto ou perfil sem o campo {e}")
    os.makedirs(saida, exist_ok=True)
    for rel, txt in arqs.items():
        cam = os.path.join(saida, *rel_seguro(rel).split("/"))
        os.makedirs(os.path.dirname(cam), exist_ok=True)
        cam = dentro(saida, rel)
        with open(cam, "w", encoding="utf-8", newline="") as fh:
            fh.write(txt)
    with open(os.path.join(saida, "manifesto.json"), "w", encoding="utf-8", newline="") as fh:
        json.dump(m, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    xlsx = os.path.join(saida, "checklist-envio.xlsx")
    rb = runbook_mod()
    try:
        achados = rb.gerar(os.path.join(saida, "checklist-envio.json"), xlsx) or runbook_conferir(xlsx)
    except rb.ErroUso as e:
        raise ErroUso(f"checklist em xlsx: {e}")
    if achados:
        raise ErroUso("checklist em xlsx reprovada pelo gerador de runbook: " + "; ".join(achados[:3]))
    return sorted(arqs) + ["manifesto.json", "checklist-envio.xlsx"]


# ---------------------------------------------------------------- medir

def medir_sql(m, amb="prd"):
    try:
        validar_manifesto(m)
    except KeyError as e:
        raise ErroUso(f"manifesto sem o campo {e}")
    a = m["ambientes"][amb]
    src = a["origem"]
    proj_ds = src
    tabs = ", ".join(lit(o["tabela"]) for o in m["origens"])
    partes = [f"-- Medicao das origens ({amb}), {KIT}. So leitura. Registrar o resultado em `medicoes` do manifesto,",
              "-- com a conta que rodou (papel: construcao ou publicadora), o ambiente, a data e a consulta.",
              f"SELECT table_name, table_type FROM `{proj_ds}.INFORMATION_SCHEMA.TABLES` WHERE table_name IN ({tabs}) ORDER BY 1;"]
    for o in m["origens"]:
        t = f"`{src}.{o['tabela']}`"
        if o.get("carimbo"):
            partes.append(f"SELECT DATE({o['carimbo']}) AS dia, COUNT(*) AS linhas, MAX({o['carimbo']}) AS maior_carimbo "
                          f"FROM {t} GROUP BY 1 ORDER BY 1 DESC LIMIT 30;")
        chave = o.get("chave_natural") or []
        if chave:
            nulos = ", ".join(f"COUNTIF({k} IS NULL) AS nulos_{k}" for k in chave)
            partes.append(f"SELECT COUNT(*) AS linhas, {nulos} FROM {t};")
            partes.append(f"SELECT COUNT(*) AS chaves_repetidas FROM (SELECT {', '.join(chave)} FROM {t} "
                          f"GROUP BY {', '.join(chave)} HAVING COUNT(*) > 1);")
    return "\n".join(partes) + "\n"


# ---------------------------------------------------------------- comparar

def git_blobs(repo, ref):
    r = subprocess.run(["git", "-C", repo, "ls-tree", "-r", "-z", "--name-only", ref], capture_output=True)
    if r.returncode != 0:
        raise ErroUso(f"git ls-tree falhou em {repo} {ref}: {r.stderr.decode(errors='replace').strip()}")
    nomes = [x for x in r.stdout.decode("utf-8").split("\0") if x]
    def blob(nome):
        b = subprocess.run(["git", "-C", repo, "cat-file", "blob", f"{ref}:{nome}"], capture_output=True)
        if b.returncode != 0:
            raise ErroUso(f"git cat-file falhou: {nome}")
        return b.stdout
    return nomes, blob


def comparar(gerado, repo, ref, politica):
    pol = ler_json(politica, "política")
    classes = pol.get("arquivos")
    if not isinstance(classes, dict):
        raise ErroUso("política sem o mapa 'arquivos'")
    if not os.path.isdir(gerado):
        raise ErroUso(f"pasta gerada não encontrada: {gerado}")
    nomes, blob = git_blobs(repo, ref)
    gerados = []
    for raiz, _d, fs in os.walk(gerado):
        for f in fs:
            gerados.append(os.path.relpath(os.path.join(raiz, f), gerado).replace(os.sep, "/"))
    universo = sorted(set(nomes) | set(gerados))
    achados = []
    for nome in universo:
        regra = classes.get(nome)
        if regra is None:
            achados.append(f"{nome}: sem classe na política")
            continue
        classe = regra.get("classe")
        no_git, no_gerado = nome in nomes, nome in gerados
        if classe == "nao_regerado":
            if not no_git or no_gerado:
                achados.append(f"{nome}: classe nao_regerado exige estar só no original")
            continue
        if classe == "novo":
            if no_git or not no_gerado:
                achados.append(f"{nome}: classe novo exige estar só no gerado")
            continue
        if not (no_git and no_gerado):
            achados.append(f"{nome}: ausente no {'gerado' if no_git else 'original'}")
            continue
        orig = blob(nome)
        with open(os.path.join(gerado, *nome.split("/")), "rb") as fh:
            novo = fh.read()
        if classe == "identico":
            if orig != novo:
                achados.append(f"{nome}: difere (classe identico)")
        elif classe == "identico_salvo":
            esperado = orig.decode("utf-8")
            for de, para, n in regra["trocas"]:
                if esperado.count(de) != n:
                    achados.append(f"{nome}: troca declarada ocorre {esperado.count(de)} vez(es), não {n} ({de[:60]!r})")
                esperado = esperado.replace(de, para)
            if esperado.encode("utf-8") != novo:
                achados.append(f"{nome}: difere além das trocas declaradas")
        elif classe == "secoes":
            a, b = secoes_md(orig.decode("utf-8")), secoes_md(novo.decode("utf-8"))
            from collections import Counter
            novas, livres = set(regra.get("novas", [])), set(regra.get("livres", []))
            if any(t in novas for t, _ in a):
                achados.append(f"{nome}: seção declarada nova já existe no original")
            b_comuns = [(t, x) for t, x in b if t not in novas]
            if [t for t, _ in a] != [t for t, _ in b_comuns] or \
                    Counter(t for t, _ in b if t in novas) != Counter(regra.get("novas", [])):
                achados.append(f"{nome}: títulos de seção diferentes dos declarados (cada seção nova exatamente uma vez)")
            else:
                for (t, x), (_t, y) in zip(a, b_comuns):
                    if x != y and t not in livres:
                        achados.append(f"{nome}: seção não declarada difere: {t!r}")
        else:
            achados.append(f"{nome}: classe desconhecida {classe!r}")
    return achados


def secoes_md(texto):
    partes, titulo, buf = [], "(início)", []
    for linha in texto.split("\n"):
        if re.match(r"#{1,6} ", linha):
            partes.append((titulo, "\n".join(buf)))
            titulo, buf = linha, []
        else:
            buf.append(linha)
    partes.append((titulo, "\n".join(buf)))
    return partes


# ---------------------------------------------------------------- linha de comando

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    i = sp.add_parser("iniciar")
    i.add_argument("projeto")
    i.add_argument("objeto")
    i.add_argument("--biblioteca", required=True)
    i.add_argument("--publicador", required=True)
    r = sp.add_parser("resolver-perfil")
    r.add_argument("--biblioteca", required=True)
    r.add_argument("--publicador", required=True)
    g = sp.add_parser("gerar")
    g.add_argument("manifesto")
    g.add_argument("saida")
    for x in (g,):
        x.add_argument("--perfil")
        x.add_argument("--biblioteca")
        x.add_argument("--publicador")
    md = sp.add_parser("medir-sql")
    md.add_argument("manifesto")
    md.add_argument("--ambiente", default="prd")
    v = sp.add_parser("verificar")
    v.add_argument("pacote")
    v.add_argument("--perfil")
    v.add_argument("--biblioteca")
    v.add_argument("--publicador")
    v.add_argument("--gravar-et", action="store_true")
    hs = sp.add_parser("hash")
    hs.add_argument("arquivo")
    c = sp.add_parser("comparar")
    c.add_argument("--gerado", required=True)
    c.add_argument("--git", required=True)
    c.add_argument("--ref", required=True)
    c.add_argument("--politica", required=True)
    a = ap.parse_args(argv)
    try:
        if a.cmd == "iniciar":
            print(json.dumps(iniciar(a.projeto, a.objeto, a.biblioteca, a.publicador), ensure_ascii=False, indent=1))
            return 0
        if a.cmd == "resolver-perfil":
            caminho, perfil = resolver_perfil(a.biblioteca, a.publicador)
            validar_perfil(perfil)
            print(json.dumps({"perfil": caminho, "versao": perfil.get("versao")}, ensure_ascii=False))
            return 0
        if a.cmd == "gerar":
            _cam, perfil = carregar_perfil(a)
            feitos = gerar(a.manifesto, a.saida, perfil)
            print(json.dumps({"arquivos": len(feitos), "saida": a.saida}, ensure_ascii=False))
            return 0
        if a.cmd == "medir-sql":
            sys.stdout.write(medir_sql(ler_json(a.manifesto, "manifesto"), a.ambiente))
            return 0
        if a.cmd == "verificar":
            cam, perfil = carregar_perfil(a)
            res = verificar(a.pacote, perfil, a.gravar_et)
            res["perfil"] = cam
            print(json.dumps(res, ensure_ascii=False, indent=1))
            return 1 if res["falhas"] or res["historicas"] else 0
        if a.cmd == "hash":
            print(sha256_arquivo(a.arquivo))
            return 0
        if a.cmd == "comparar":
            achados = comparar(a.gerado, a.git, a.ref, a.politica)
            print(json.dumps({"diferencas_fora_da_politica": achados}, ensure_ascii=False, indent=1))
            return 1 if achados else 0
    except ErroUso as e:
        print(f"ERRO: {e}", file=sys.stderr)
        return 2
    except Exception as e:  # entrada malformada (manifesto, perfil, política): erro de uso, nunca rc de reprovação
        print(f"ERRO: entrada malformada ({type(e).__name__}: {e})", file=sys.stderr)
        return 2
    return 2


# ---------------------------------------------------------------- perfil: validação e piso

PISO = ["produto_declarado", "sem_replica", "origem_tabela_fisica", "descricao_colunas", "rotulos", "carga_assert",
        "contrato_codigos", "guarda_objeto", "sabotagem_por_verificacao", "email_codigo", "checklist_envio", "pk_sufixo",
        "sem_decisao_do_publicador", "sql_regerado"]
EXIGE = {  # seções do perfil que cada verificador lê
    "pk_sufixo": ["nomes"], "indicador_bool": ["nomes"], "nomes_padrao": ["nomes"], "view_prefixo": ["nomes"],
    "descricao_colunas": ["descricao"], "rotulos": ["rotulos"], "origens_permitidas": ["origens"],
    "sem_decisao_do_publicador": ["comunicacao"], "email_codigo": ["comunicacao"], "contrato_codigos": ["conferencia"],
    "frescor": ["frescor"], "molde_secoes": ["molde"],
}


CAMPOS_PERFIL = {
    "pk_sufixo": [("nomes", "sufixo_chave", str)],
    "indicador_bool": [("nomes", "marcador_indicador", str), ("nomes", "tipo_indicador", str)],
    "nomes_padrao": [("nomes", "tipos", list), ("nomes", "qualificadores", list), ("nomes", "prefixo_max", int), ("nomes", "sufixo_chave", str)],
    "view_prefixo": [("nomes", "prefixo_view", str)],
    "descricao_colunas": [("descricao", "min_caracteres", int)],
    "rotulos": [("rotulos", "obrigatorios", list), ("rotulos", "com_traco", list), ("rotulos", "de_cadastro", list), ("rotulos", "fonte", str)],
    "origens_permitidas": [("origens", "proibidos", list)],
    "sem_decisao_do_publicador": [("comunicacao", "frases_proibidas", list)],
    "email_codigo": [("comunicacao", "email", dict)],
    "contrato_codigos": [("conferencia", "categorias_obrigatorias", list)],
    "frescor": [("frescor", "niveis", list)],
    "molde_secoes": [("molde", "et", dict), ("molde", "ef", dict)],
}


def validar_perfil(perfil):
    if not isinstance(perfil, dict) or not isinstance(perfil.get("publicador"), dict) or not isinstance(perfil.get("plataforma"), dict):
        raise ErroUso("perfil inválido: publicador e plataforma têm de ser objetos")
    erros = []
    if not perfil.get("versao"):
        erros.append("sem versao")
    pub = perfil.get("publicador") or {}
    if not pub.get("slug") or not pub.get("nome"):
        erros.append("publicador sem nome ou slug")
    if not (perfil.get("plataforma") or {}).get("regiao"):
        erros.append("plataforma sem regiao")
    regras = perfil.get("regras")
    if not isinstance(regras, list) or not regras:
        erros.append("regras vazia")
        regras = []
    ids = [r.get("id") for r in regras if isinstance(r, dict)]
    if len(ids) != len(regras) or any(not i for i in ids):
        erros.append("regra sem id")
    if len(set(ids)) != len(ids):
        erros.append("id de regra repetido")
    usados = set()
    for r in regras:
        vs = r.get("verificadores") if isinstance(r, dict) else None
        if not isinstance(vs, list) or not vs:
            erros.append(f"regra {r.get('id') if isinstance(r, dict) else r} sem verificador")
            continue
        for v in vs:
            nome = v.get("nome") if isinstance(v, dict) else None
            if nome != "manual" and nome not in VERIFICADORES:
                erros.append(f"regra {r['id']}: verificador desconhecido {nome!r}")
            for sec in EXIGE.get(nome, []):
                if not isinstance(perfil.get(sec), dict):
                    erros.append(f"regra {r['id']}: verificador {nome} exige a seção {sec!r} do perfil")
            for sec, campo, tipo in CAMPOS_PERFIL.get(nome, []):
                if not isinstance((perfil.get(sec) or {}).get(campo) if isinstance(perfil.get(sec), dict) else None, tipo):
                    erros.append(f"regra {r['id']}: verificador {nome} exige {sec}.{campo} ({tipo.__name__})")
            usados.add(nome)
    faltam = [p for p in PISO if p not in usados]
    if faltam:
        erros.append("perfil sem o piso: " + ", ".join(faltam))
    if erros:
        raise ErroUso("perfil inválido: " + "; ".join(erros))
    return perfil


# ---------------------------------------------------------------- verificar: apoio

class Pacote:
    def __init__(self, raiz, perfil):
        self.raiz, self.perfil = raiz, perfil
        if not os.path.isdir(raiz):
            raise ErroUso(f"pacote não encontrado: {raiz}")
        self.m = ler_json(os.path.join(raiz, "manifesto.json"), "manifesto do pacote")
        try:
            validar_manifesto(self.m)
        except KeyError as e:
            raise ErroUso(f"manifesto do pacote sem o campo {e}")
        self.pub = perfil["publicador"]["nome"]
        self.historicas = set()

    def caminho(self, rel):
        return dentro(self.raiz, rel)

    def existe(self, rel):
        return os.path.isfile(self.caminho(rel))

    def ler(self, rel):
        """Texto com fim de linha LF (o que o git guarda), qualquer que seja o checkout."""
        with open(self.caminho(rel), encoding="utf-8", newline="") as fh:
            return fh.read().replace("\r\n", "\n")

    def sqls(self, amb=None):
        saida = {}
        for raiz, _d, fs in os.walk(self.raiz):
            for f in fs:
                rel = os.path.relpath(os.path.join(raiz, f), self.raiz).replace(os.sep, "/")
                if not rel.lower().endswith(".sql") or rel.startswith("evidencias/"):
                    continue
                if amb and not (f".{amb}.sql" in rel or (amb == "prd" and rel == "sql/00_pre_requisitos_acesso.sql")):
                    continue
                saida[rel] = self.ler(rel)
        return saida

    def ctx(self, amb):
        return Ctx(self.m, self.perfil, amb)

    def doc(self, papel):
        return (self.m.get("papeis") or {}).get(papel)


def norm_script(rel):
    """Mesmo script em dev e em prd (o kit gera os dois do mesmo molde): a prova de um vale para o outro (limite declarado)."""
    return re.sub(r"(?<![a-z])(dev|prd)(?![a-z])", "{amb}", rel)


def sha256_arquivo(caminho):
    """sha256 do conteúdo com fim de linha LF: o mesmo SQL dá o mesmo hash em checkout CRLF ou LF."""
    import hashlib
    with open(caminho, "rb") as fh:
        return hashlib.sha256(fh.read().replace(b"\r\n", b"\n")).hexdigest()


def ler_prova(p, prova, leitores):
    """Lê uma evidência do pacote. Devolve (valor, erro). Marca p.historicas quando a prova é histórica (sem hash)."""
    if not isinstance(prova, dict) or not prova.get("arquivo") or not prova.get("chave") or not prova.get("leitor"):
        return None, "prova sem arquivo, chave ou leitor"
    try:
        rel_seguro(prova["arquivo"])
        rel_seguro(prova.get("script") or "x")
    except ErroUso as e:
        return None, str(e)
    if prova["leitor"] not in leitores:
        return None, f"leitor {prova['leitor']!r} fora da matriz da obrigação ({', '.join(sorted(leitores))})"
    scripts = {"": prova.get("script")}
    scripts.update(prova.get("scripts") or {})
    hashes = {"": prova.get("sha256")}
    hashes.update(prova.get("sha256s") or {})
    for chave_s, scr in scripts.items():
        if not scr:
            if chave_s == "":
                return None, "prova sem script"
            continue
        try:
            existe = p.existe(scr)
        except ErroUso as e:
            return None, str(e)
        if not existe:
            return None, f"script da prova ausente: {scr}"
        if prova.get("historica") is not True and hashes.get(chave_s) != sha256_arquivo(p.caminho(scr)):
            return None, f"hash do script diferente do executado (ou ausente): {scr}"
    if prova.get("historica") is True:
        if not str((p.m.get("pacote") or {}).get("historico_de", "")).strip():
            return None, "prova histórica sem pacote.historico_de (só pacote anterior ao kit, regerado para prova)"
        p.historicas.add(prova.get("caso") or prova["chave"])
    if not p.existe(prova["arquivo"]):
        return None, f"arquivo de evidência ausente: {prova['arquivo']}"
    try:
        dado = json.loads(p.ler(prova["arquivo"]))
    except ValueError as e:
        return None, f"evidência ilegível {prova['arquivo']}: {e}"
    if not isinstance(dado, dict) or prova["chave"] not in dado:
        return None, f"chave ausente na evidência: {prova['arquivo']} {prova['chave']}"
    return dado[prova["chave"]], None


def prova_reprova(valor, leitor, codigo):
    if leitor == "lista_codigos":
        return isinstance(valor, list) and codigo in valor
    if leitor == "mapa_status":
        return isinstance(valor, dict) and valor.get(codigo) == "FALHA"
    return False


def prova_aborta(valor, leitor):
    if leitor == "erro_aborta":
        return isinstance(valor, dict) and str(valor.get("erro", "")).startswith("ABORTA") and valor.get("tabela_intacta") is True
    if leitor == "texto_aborta":
        return isinstance(valor, str) and valor.startswith("ABORTA")
    if leitor == "verdadeiro":
        return valor is True
    return False


def prova_acao(valor, leitor, forma, esperada):
    if leitor == "acao_por_forma":
        return isinstance(valor, dict) and valor.get(forma) == esperada
    if leitor == "acao":
        return isinstance(valor, str) and valor == esperada
    return False


def script_admissivel(prova, aceitos):
    """O script da prova tem de ser um dos que a obrigação admite (caminho normalizado entre dev e prd)."""
    return norm_script(prova.get("script", "")) in {norm_script(x) for x in aceitos}


def chave_unica_de_prova(p, grupo):
    """Caso único no pacote inteiro; a mesma chave de arquivo não prova dois casos de carga, disparo ou guarda (uma execução
    de sabotagem pode reprovar vários códigos e por isso pode servir a mais de uma sabotagem). Reporta só o que envolve o
    grupo pedido ('carga', 'disparo', 'guarda' ou 'sabotagens')."""
    entradas = [(g, pr) for g, lst in (p.m.get("provas") or {}).items() for pr in lst if isinstance(pr, dict)]
    entradas += [("sabotagens", pr) for s in p.m.get("sabotagens", []) for pr in s.get("provas", []) if isinstance(pr, dict)]
    rep = []
    nomes = [pr.get("caso") for _g, pr in entradas]
    for g, pr in entradas:
        c = pr.get("caso")
        if g == grupo and (not c or nomes.count(c) > 1):
            rep.append(f"caso repetido ou sem nome: {c}")
    vistos = {}
    for g, pr in entradas:
        if g == "sabotagens":
            continue
        k = (norm_script(str(pr.get("arquivo", "")).replace("\\", "/")), pr.get("chave"))
        if k in vistos and vistos[k][1] != pr.get("caso") and grupo in (g, vistos[k][0]):
            rep.append(f"{k[1]} prova {vistos[k][1]} e {pr.get('caso')}")
        vistos.setdefault(k, (g, pr.get("caso")))
    return rep


def secoes_nivel2(texto):
    return [l[3:].strip() for l in texto.split("\n") if l.startswith("## ")]


def norm_titulo(t):
    t = re.sub(r"^\d+(\.\d+)*\s*(-|\.)?\s*", "", t.strip())
    t = t.casefold()
    t = re.sub(r"\s*/\s*", "/", t)
    t = re.sub(r"(?<=\w)-(?=\w)", "", t)
    return re.sub(r"\s+", " ", t).strip()


# ---------------------------------------------------------------- verificadores (cada um devolve (estado, motivo))
# estado: "PASSA", "FALHA" ou "PENDENTE"

TAUTO = r"(?:TRUE|(\d+|'[^']*')\s*=\s*\1(?![\w']))"
NEUTRO_E = re.compile(r"\bWHERE\s+" + TAUTO + r"\s+AND\b", re.I)          # WHERE 1 = 1 AND x  ->  WHERE x
NEUTRO = [re.compile(r"\bWHERE\s+" + TAUTO + r"(?!\s+(?:AND|OR)\b)", re.I),  # WHERE TRUE (sozinho) some
          re.compile(r"\bCASE\s+WHEN\s+TRUE\s+THEN\b", re.I)]
TRANSFORMA = re.compile(r"\bOVER\s*\(|\bGROUP\s+BY\b|\bJOIN\b|\bWHERE\b|\bUNION\b|\bCASE\b|\bQUALIFY\b|\bDISTINCT\b|"
                        r"\b(?:SUM|COUNT|AVG|MIN|MAX|LOGICAL_OR|LOGICAL_AND|ARRAY_AGG|STRING_AGG)\s*\(", re.I)


def v_produto_declarado(p, r):
    pr = p.m.get("produto") or {}
    falta = [k for k in ("descricao", "grao", "consumo") if not str(pr.get(k, "")).strip()]
    if not str(pr.get("regra", "")).strip() and not pr.get("excecao_replica"):
        falta.append("regra ou exceção")
    if falta:
        return "FALHA", "produto sem " + ", ".join(falta)
    for papel, titulo in (pr.get("onde") or {}).items():
        rel = p.doc(papel)
        if not rel or not p.existe(rel) or titulo not in p.ler(rel).split("\n"):
            return "FALHA", f"seção {titulo!r} ausente em {papel}"
    if set((pr.get("onde") or {})) != {"ET", "README"}:
        return "FALHA", "produto.onde tem de apontar a seção da ET e a do README"
    return "PASSA", ""


def v_sem_replica(p, r):
    pr = p.m.get("produto") or {}
    exc = pr.get("excecao_replica")
    if exc:
        et = p.doc("ET")
        ok = (isinstance(exc, dict) and texto_real(exc.get("motivo")) and texto_real(exc.get("decisao"), 3)
              and data_valida(exc.get("data")) and et and p.existe(et) and exc["motivo"].strip() in sem_conformidade(p.ler(et)))
        return ("PASSA", "exceção decidida pelo solicitante") if ok else ("FALHA", "exceção sem motivo, decisão, data ou registro na ET")
    if not str(pr.get("regra", "")).strip():
        return "FALHA", "produto sem regra"
    sql = re.sub(r"--[^\n]*|/\*.*?\*/", " ", p.m["regra_sql"], flags=re.S)
    sql = re.sub(r"'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\"", "''", sql)
    for _ in range(5):  # (TRUE), ((1 = 1)) ... viram TRUE e 1 = 1
        sql = re.sub(r"\(\s*(TRUE|FALSE|\d+|''|(\d+|'[^']*')\s*=\s*\2)\s*\)", r" \1 ", sql, flags=re.I)
    sql = re.sub(r"\bCASE\s+WHEN\s+(?:TRUE|FALSE|(\d+|'[^']*')\s*=\s*\1)\s+THEN\b", " ", sql, flags=re.I)
    sql = NEUTRO_E.sub("WHERE ", sql)
    for n in NEUTRO:
        sql = n.sub(" ", sql)
    if not TRANSFORMA.search(sql):
        return "FALHA", "o SQL do objeto não transforma a origem (réplica)"
    cod = pr.get("verificacao_regra")
    contrato = {c for f in p.m["formas"] for c in p.m["conferencia"]["contrato"][f]}
    cobertos = {c for s in p.m.get("sabotagens", []) for c in s.get("verificacoes", [])}
    bloqueia = {v["codigo"] for v in p.m["conferencia"]["verificacoes"] if v.get("modo") == "bloqueia"}
    if cod not in contrato or cod not in cobertos or cod not in bloqueia:
        return "FALHA", "verificacao_regra ausente do contrato, sem sabotagem ou que não bloqueia"
    return "PASSA", ""


LEITURA = re.compile(r"\b(?:FROM|JOIN)\s+(`[^`]+`|[A-Za-z_][\w-]*(?:\.[\w-]+){1,3}|\(|UNNEST\b|[A-Za-z_]\w*)", re.I)
IDENT = re.compile(r"^[\w-]+(\.[\w-]+){1,3}$")


NAO_APELIDO = {"where", "on", "using", "join", "left", "right", "inner", "full", "cross", "group", "order", "union", "qualify",
               "window", "limit", "except", "intersect", "having", "select", "from", "as", "and", "or", "lateral", "for", "pivot",
               "unpivot", "tablesample"}


def fecha_parenteses(texto, i):
    """Índice depois do ')' que fecha o '(' da posição i."""
    nivel = 0
    for k in range(i, len(texto)):
        nivel += {"(": 1, ")": -1}.get(texto[k], 0)
        if nivel == 0:
            return k + 1
    return len(texto)


def apelidos_de_tabela(texto):
    """Apelidos declarados para uma fonte de FROM, JOIN ou vírgula (tabela, subconsulta ou UNNEST) e nomes de CTE e de tabela
    temporária. Apelido de coluna (`expr AS nome` no SELECT) não conta."""
    nomes = {a.lower() for a in re.findall(r"\b(\w+)\s+AS\s*\(", texto, re.I)}
    nomes |= {a.lower() for a in re.findall(r"\bTEMP(?:ORARY)?\s+TABLE\s+(\w+)", texto, re.I)}
    for m in re.finditer(r"(?:\b(?:FROM|JOIN)|,)\s*(`[^`]+`|[A-Za-z_][\w-]*(?:\.[\w-]+)*)\s+(?:AS\s+)?([A-Za-z_]\w*)\b", texto, re.I):
        if m.group(2).lower() not in NAO_APELIDO:
            nomes.add(m.group(2).lower())
    for m in re.finditer(r"\b(?:FROM|JOIN)\s*(?:UNNEST\s*)?\(", texto, re.I):
        fim = fecha_parenteses(texto, m.end() - 1)
        q = re.match(r"\s*(?:AS\s+)?([A-Za-z_]\w*)\b", texto[fim:], re.I)
        if q and q.group(1).lower() not in NAO_APELIDO:
            nomes.add(q.group(1).lower())
    return nomes


def referencias_leitura(texto):
    """Referências a tabela: toda referência entre crases com ponto (inclusive por parte e em junção por vírgula) e as
    sem crase depois de FROM, JOIN ou vírgula, salvo as que começam por apelido de fonte ou CTE. FROM ou JOIN seguido de
    algo que não seja crase, identificador, parêntese ou UNNEST é referência não reconhecida."""
    texto = re.sub(r"--[^\n]*|/\*.*?\*/", " ", texto, flags=re.S)
    texto = re.sub(r"\b[rRbB]?'(?:[^'\\\n]|\\.)*'", "''", texto)  # texto entre aspas (inclusive regex com crase) não é referência
    texto = re.sub(r"`\s*\.\s*`", ".", texto)
    apelidos = apelidos_de_tabela(texto)
    refs, ruins = set(), []
    for tok in re.findall(r"`([^`]+)`", texto):
        if "." in tok:
            if not IDENT.match(tok) and "INFORMATION_SCHEMA" not in tok and "region-" not in tok:
                ruins.append(tok)
            else:
                refs.add(tok)
    for m in re.finditer(r"(?:\b(?:FROM|JOIN)|,)\s*([A-Za-z_][\w-]*(?:\.[\w-]+){1,3})\b(?!\s*\()", texto, re.I):
        tok = m.group(1)
        if tok.split(".")[0].lower() in apelidos:
            continue
        refs.add(tok)
    for m in re.finditer(r"\b(?:FROM|JOIN)\s+([A-Za-z_]\w*)\b(?!\s*[.(])", texto, re.I):
        nome = m.group(1).lower()
        if nome not in apelidos and nome != "unnest":
            ruins.append(m.group(1))
    for m in re.finditer(r"\b(?:FROM|JOIN)\b\s*(\S)", texto, re.I):
        if not re.match(r"[`(A-Za-z_]", m.group(1)):
            ruins.append(f"FROM ou JOIN seguido de {m.group(1)!r}")
    return refs, ruins


def v_origem_tabela_fisica(p, r):
    c = p.ctx("prd")
    destino = f"{c.proj}.{c.ds}"
    origens = {f"{c.src}.{o['tabela']}" for o in p.m["origens"]}
    lidas = set()
    proprios = {f"{destino}.INFORMATION_SCHEMA", f"{c.src}.INFORMATION_SCHEMA", f"{destino}.__TABLES__",
                f"{c.proj}.region-{c.regiao}.INFORMATION_SCHEMA"}
    for rel, txt in p.sqls("prd").items():
        if re.search(r"\bEXTERNAL_QUERY\b|\bEXTERNAL_OBJECT_TRANSFORM\b|\bLOAD\s+DATA\b", txt, re.I):
            return "FALHA", f"leitura externa não suportada em {rel}"
        refs, ruins = referencias_leitura(txt)
        if ruins:
            return "FALHA", f"referência não reconhecida em {rel}: {ruins[0]}"
        for x in refs:
            base = ".".join(x.split(".")[:3])
            if x.split(".")[:2] == destino.split(".") or any(x == q or x.startswith(q + ".") for q in proprios) \
                    or base in proprios or x.split(".")[:2] == [c.proj, f"region-{c.regiao}"]:
                continue
            lidas.add(x)
    fora = sorted(lidas - origens)
    if fora:
        return "FALHA", "leitura fora das origens declaradas: " + ", ".join(fora)
    pend = []
    p0 = p.ler("sql/00_pre_requisitos_acesso.sql") if p.existe("sql/00_pre_requisitos_acesso.sql") else ""
    for o in p.m["origens"]:
        meds = [x for x in p.m.get("medicoes", []) if x.get("origem") == o["tabela"] and x.get("conta") == "publicadora"
                and x.get("ambiente") == "prd"]
        tipos = {str((x.get("resultado") or {}).get("tipo_fisico", "")).upper() for x in meds}
        if "VIEW" in tipos:
            return "FALHA", f"origem {o['tabela']} medida como VIEW pela conta publicadora"
        if "BASE TABLE" in tipos:
            continue
        if f"WHEN '{o['tabela']}'" in p0 and "BASE TABLE" in p0 and f"`{c.src}.{o['tabela']}`" in p0:
            pend.append(o["tabela"])
        else:
            return "FALHA", f"origem {o['tabela']} sem medição da conta publicadora nem P0"
    if pend:
        if r.get("prova_no_publicador"):
            return "PENDENTE", "tipo físico provado pelo P0 na conta publicadora: " + ", ".join(pend)
        return "FALHA", "sem medição da conta publicadora (a regra não admite prova no publicador): " + ", ".join(pend)
    return "PASSA", ""


def v_view_prefixo(p, r):
    if "A" not in p.m["formas"]:
        return "PASSA", "sem forma A"
    o = p.m["objeto"]
    if not o.get("view", "").startswith(p.perfil["nomes"]["prefixo_view"]):
        return "FALHA", "view sem o prefixo do perfil"
    if not str(o.get("justificativa_view", "")).strip():
        return "FALHA", "forma A sem justificativa da view"
    return "PASSA", ""


def v_pk_sufixo(p, r):
    o, n = p.m["objeto"], p.perfil["nomes"]
    ch = o["chave"]
    if not ch.endswith(n["sufixo_chave"]) or not ch.startswith(o["prefixo"] + "_"):
        return "FALHA", f"chave {ch} sem o prefixo {o['prefixo']}_ ou o sufixo {n['sufixo_chave']}"
    if ch not in [k["nome"] for k in p.m["colunas"]]:
        return "FALHA", "chave fora das colunas"
    if "B" in p.m["formas"]:
        for amb in p.m["ambientes"]:
            c = p.ctx(amb)
            rel = f"sql/{amb}/01B_{c.tab}.{amb}.sql"
            if not p.existe(rel) or f"PRIMARY KEY ({ch}) NOT ENFORCED" not in p.ler(rel):
                return "FALHA", f"DDL sem PRIMARY KEY ({ch}) NOT ENFORCED: {rel}"
    if not any(v["tipo"] == "chave_unica" for v in p.m["conferencia"]["verificacoes"]):
        return "FALHA", "conferência sem verificação de chave única"
    return "PASSA", ""


def v_indicador_bool(p, r):
    n = p.perfil["nomes"]
    for k in p.m["colunas"]:
        if n["marcador_indicador"] in k["nome"] and k["tipo"].upper() != n["tipo_indicador"].upper():
            return "FALHA", f"{k['nome']} é {k['tipo']}, não {n['tipo_indicador']}"
    if "B" in p.m["formas"]:
        for amb in p.m["ambientes"]:
            c = p.ctx(amb)
            txt = p.ler(f"sql/{amb}/01B_{c.tab}.{amb}.sql")
            for nome, tipo in re.findall(r"^\s+(\w+) (\w+)(?: NOT NULL)? OPTIONS", txt, re.M):
                if n["marcador_indicador"] in nome and tipo.upper() != n["tipo_indicador"].upper():
                    return "FALHA", f"DDL: {nome} {tipo}"
    return "PASSA", ""


CONF_SUFIXOS = ["chv_ide", "cod_verificacao", "nom_objeto", "dsc_verificacao", "txt_esperado", "txt_obtido", "cod_resultado",
                "txt_detalhe", "dat_execucao", "cod_execucao"]


def v_nomes_padrao(p, r):
    n = p.perfil["nomes"]
    tipos = {x.upper() for x in n["tipos"]}
    qual = {x.upper() for x in n["qualificadores"]}
    exc = set(n.get("ultima_excecoes", []))
    sufixo = n["sufixo_chave"]
    cp = p.m["conferencia"]["prefixo"]
    nomes = [k["nome"] for k in p.m["colunas"]] + [f"{cp}_{s}" for s in CONF_SUFIXOS]
    erros = []
    for nome in nomes:
        partes = nome.split("_")
        if len(partes) < 3:
            erros.append(f"{nome}: menos de três partes")
            continue
        pre, tipo, meio, ult = partes[0], partes[1], partes[2:-1], partes[-1]
        if len(pre) > n["prefixo_max"]:
            erros.append(f"{nome}: prefixo longo")
        if pre not in (p.m["objeto"]["prefixo"], cp):
            erros.append(f"{nome}: prefixo diferente do objeto ({p.m['objeto']['prefixo']})")
        if tipo.upper() not in tipos:
            erros.append(f"{nome}: tipo {tipo} fora da lista")
        erros += [f"{nome}: qualificador {x} fora da lista" for x in meio if x.upper() not in qual]
        if not nome.endswith(sufixo) and len(ult) <= 3 and ult.upper() in qual and ult not in exc:
            erros.append(f"{nome}: última palavra abreviada")
    o = p.m["objeto"]
    objetos = [x for x in (o.get("view") if "A" in p.m["formas"] else None,
                           o.get("tabela") if "B" in p.m["formas"] else None, p.m["conferencia"]["tabela"]) if x]
    for t in objetos:
        partes = t.split("_")[2:]
        erros += [f"{t}: qualificador {x} fora da lista" for x in partes[:-1] if x.upper() not in qual]
        if partes and len(partes[-1]) <= 3 and partes[-1].upper() in qual:
            erros.append(f"{t}: última palavra abreviada")
    return ("FALHA", "; ".join(erros[:5])) if erros else ("PASSA", "")


def descricoes_ddl(txt):
    return dict(re.findall(r"^\s+(\w+)(?: \w+)?(?: NOT NULL)? OPTIONS\(description = '((?:[^'\\]|\\.)*)'\)", txt, re.M))


def v_descricao_colunas(p, r):
    d = p.perfil["descricao"]
    genericas = {g.casefold() for g in d.get("genericas", [])}
    for k in p.m["colunas"]:
        txt = str(k.get("descricao", "")).strip()
        if len(txt) < d["min_caracteres"] or txt.casefold() in genericas:
            return "FALHA", f"{k['nome']}: descrição vazia, curta ou genérica"
    for amb in p.m["ambientes"]:
        c = p.ctx(amb)
        rels = ([f"sql/{amb}/01A_{c.view}.{amb}.sql"] if "A" in p.m["formas"] else []) + \
               ([f"sql/{amb}/01B_{c.tab}.{amb}.sql"] if "B" in p.m["formas"] else [])
        for rel in rels:
            ddl = descricoes_ddl(p.ler(rel))
            for k in p.m["colunas"]:
                if not ddl.get(k["nome"], "").strip():
                    return "FALHA", f"{rel}: {k['nome']} sem OPTIONS(description)"
    return "PASSA", ""


ROT_DDL = re.compile(r"labels = (\[\([^\]]*\)\])")


def v_rotulos(p, r):
    pr = p.perfil["rotulos"]
    chaves = [k for k, _v in p.m["rotulos"]["pares"]]
    if len(set(chaves)) != len(chaves):
        return "FALHA", "chave de rótulo repetida"
    pares = dict(p.m["rotulos"]["pares"])
    falta = [k for k in pr["obrigatorios"] if k not in pares]
    if falta:
        return "FALHA", "rótulos obrigatórios ausentes: " + ", ".join(falta)
    for k in pr["com_traco"]:
        v = pares.get(k, "")
        if "_" in v or "-" not in v:
            return "FALHA", f"{k}={v}: separador tem de ser traço"
    conf = {c.get("chave"): c for c in p.m["rotulos"].get("conferencia", [])}
    for k in pr["de_cadastro"]:
        c = conf.get(k)
        if not c or c.get("fonte") != pr["fonte"] or not re.fullmatch(r"\d{2}/\d{2}/\d{4}", str(c.get("data", ""))) \
                or not str(c.get("evidencia", "")).strip():
            return "FALHA", f"{k}: sem conferência no {pr['fonte']} com data e evidência"
        if c.get("valor") != pares.get(k):
            return "FALHA", f"{k}: valor aplicado diferente do conferido"
    for amb in p.m["ambientes"]:
        esperado = p.ctx(amb).rot_sql()
        for rel, txt in p.sqls(amb).items():
            for achado in ROT_DDL.findall(txt):
                if achado != esperado:
                    return "FALHA", f"{rel}: rótulos da DDL diferentes do manifesto"
    return "PASSA", ""


def v_orquestracao(p, r):
    o = p.m.get("orquestracao") or {}
    falta = [k for k in ("dag_responsavel", "dag_local") if not str(o.get(k, "")).strip()]
    if falta:
        return "FALHA", "orquestração sem " + ", ".join(falta)
    ordem = o.get("ordem_sql") or []
    gerados = {k for k in arquivos_do_pacote(p.m, p.perfil) if k.endswith(".sql")}
    if not ordem or any(x not in gerados for x in ordem):
        return "FALHA", "ordem dos SQL vazia ou com arquivo que o pacote não gera"
    c = p.ctx("prd")
    essenciais = [f"sql/prd/00_dataset_{c.ds}.prd.sql", f"sql/prd/02_{c.cnf}.prd.sql"]
    essenciais += [f"sql/prd/01A_{c.view}.prd.sql", "sql/prd/03A_conferencia_view.prd.sql"] if "A" in c.formas else []
    essenciais += [f"sql/prd/01B_{c.tab}.prd.sql", "carga/prd_forma_B/01_carga.prd.sql",
                   "sql/prd/03B_conferencia_tabela.prd.sql"] if "B" in c.formas else []
    falta = [x for x in essenciais if x not in ordem]
    if falta:
        return "FALHA", "ordem dos SQL sem: " + ", ".join(falta)
    temp = {t.get("origem"): t for t in o.get("tempestividade", [])}
    for org in p.m["origens"]:
        t = temp.get(org["tabela"])
        if not t or not str(t.get("cadencia", "")).strip() or not str(t.get("deteccao_fim", "")).strip():
            return "FALHA", f"tempestividade sem cadência ou detecção de fim: {org['tabela']}"
    return "PASSA", ""


def v_frescor(p, r):
    f, pf = p.m.get("frescor") or {}, p.perfil["frescor"]
    if f.get("regime") not in pf["niveis"]:
        return "FALHA", "regime fora dos níveis do perfil"
    cad = f.get("cadencia") or {}
    if cad.get("classificacao") not in ("observada", "confirmada") or not str(cad.get("evidencia", "")).strip():
        return "FALHA", "cadência sem classificação ou evidência"
    if f["regime"] in pf.get("indesejaveis", []) and not str(f.get("justificativa", "")).strip():
        return "FALHA", "nível indesejável sem justificativa"
    if not str(f.get("alerta", "")).strip() or not str(f.get("preservacao", "")).strip():
        return "FALHA", "sem alerta ou preservação declarados"
    return "PASSA", ""


def v_origens_permitidas(p, r):
    src = p.m["ambientes"]["prd"]["origem"] + "."  # o ponto fecha o nome do dataset para o padrão do perfil
    for pad in p.perfil["origens"]["proibidos"]:
        if re.search(pad, src):
            return "FALHA", f"origem de produção casa padrão proibido {pad!r}"
    return "PASSA", ""


def sem_conformidade(txt):
    """O bloco de conformidade cita motivos (inclusive frases reprovadas): fica fora das regras que leem a ET."""
    i0, i1 = txt.find(CONF_INI), txt.find(CONF_FIM)
    return txt[:i0] + txt[i1 + len(CONF_FIM):] if 0 <= i0 < i1 else txt


def textos_md(p):
    rels = list((p.m.get("documentos") or {}).keys()) + ([p.m["email"]] if p.m.get("email") else [])
    return {rel: p.ler(rel) for rel in rels if rel.endswith(".md") and p.existe(rel)}


def v_sem_decisao_do_publicador(p, r):
    norm = lambda s: re.sub(r"\s+", " ", s).casefold()
    frases = [norm(f.replace("{publicador}", p.pub)) for f in p.perfil["comunicacao"]["frases_proibidas"]]
    for rel, txt in textos_md(p).items():
        t = norm(sem_conformidade(txt))
        for f in frases:
            if f in t:
                return "FALHA", f"{rel}: frase proibida {f!r}"
    return "PASSA", ""


CODIGO = re.compile(r"\[([A-Z0-9]{2,8})-(SR|PED|DEC|INF|FB)-(\d{8})-(\d{2})\]")


def v_email_codigo(p, r):
    rel = p.m.get("email")
    if not rel or not p.existe(rel):
        return "FALHA", "e-mail ausente"
    e = p.perfil["comunicacao"]["email"]
    linhas = p.ler(rel).split("\n")
    assunto = [l for l in linhas if l.startswith(e["marcador_assunto"])]
    if len(assunto) != 1:
        return "FALHA", "linha de assunto ausente ou repetida"
    m = CODIGO.match(re.sub(r"^(?:\s*(?:re|res|enc|fw|fwd):)*\s*", "", assunto[0][len(e["marcador_assunto"]):].strip(), flags=re.I))
    cod = p.m["pacote"]["codigo"]
    if not m or m.group(0) != f"[{cod}]" or m.group(1) != p.m["pacote"]["codigo_projeto"]:
        return "FALHA", "assunto sem o código do pacote ou com outro projeto"
    seps = [i for i, l in enumerate(linhas) if l.strip() == e["separador"]]
    if len(seps) < 1:
        return "FALHA", "corpo sem separador"
    fim = seps[1] if len(seps) > 1 else len(linhas)
    corpo = [l for l in linhas[seps[0] + 1:fim] if l.strip()]
    rodape = f"Código: {cod} · Projeto {p.m['pacote']['nome_projeto']}"
    if not corpo or corpo[-1].strip() != rodape:
        return "FALHA", "a última linha do corpo não é o rodapé do código"
    readme = p.doc("README")
    if not readme or not p.existe(readme) or cod not in p.ler(readme):
        return "FALHA", "código do pacote ausente do README"
    return "PASSA", ""


def v_carga_assert(p, r):
    if "B" not in p.m["formas"]:
        return "PASSA", "sem forma B"
    ch = p.m["objeto"]["chave"]
    for amb in p.m["ambientes"]:
        rel = f"carga/{amb}_forma_B/01_carga.{amb}.sql"
        if not p.existe(rel):
            return "FALHA", f"carga ausente: {rel}"
        t = p.ler(rel)
        i_b, i_c = t.find("BEGIN TRANSACTION;"), t.find("COMMIT TRANSACTION;")
        if i_b < 0 or i_c < i_b or not re.search(r"DELETE FROM `[^`]+` WHERE TRUE;\s*INSERT INTO", t[i_b:i_c]):
            return "FALHA", f"{rel}: sem transação com substituição completa"
        corpo = t[i_b:i_c]
        if re.search(r"\bASSERT\s+TRUE\b", corpo, re.I):
            return "FALHA", f"{rel}: ASSERT TRUE"
        asserts = re.findall(r"\bASSERT\b(.*?)\bAS\s+'", corpo, re.S)
        tem = [any(re.search(r"SELECT COUNT\(\*\) FROM `[^`]+`\)\s*>\s*0", a) for a in asserts),
               any(f"COUNT(*) = COUNT(DISTINCT {ch})" in a and f"COUNTIF({ch} IS NULL) = 0" in a for a in asserts),
               any(a.count("EXCEPT DISTINCT") >= 2 and "NOT EXISTS" in a for a in asserts)]
        if not all(tem):
            return "FALHA", f"{rel}: falta ASSERT de destino não vazio, chave única e não nula ou conjunto de chaves"
    c = p.ctx("prd")
    refs, ruins = referencias_leitura(sub(p.m["chaves_origem_sql"], origem=c.src))
    origens = {f"{c.src}.{o['tabela']}" for o in p.m["origens"]}
    if ruins or not refs or not refs <= origens:
        return "FALHA", "chaves_origem_sql não lê só a origem: o ASSERT do conjunto de chaves seria tautológico"
    provas = (p.m.get("provas") or {}).get("carga", [])
    casos = CASOS_CARGA
    ok = set()
    for pr in provas:
        val, erro = ler_prova(p, pr, {"erro_aborta"})
        if erro:
            return "FALHA", erro
        caso = pr.get("caso")
        if not script_admissivel(pr, [f"carga/{a}_forma_B/01_carga.{a}.sql" for a in p.m["ambientes"]]):
            return "FALHA", f"prova de carga com script fora da carga da forma B: {pr.get('script')}"
        if caso in casos and pr.get("leitor") == "erro_aborta" and prova_aborta(val, "erro_aborta") \
                and any(x in str(val.get("erro", "")) for x in casos[caso]):
            ok.add(caso)
    rep = chave_unica_de_prova(p, "carga")
    if rep:
        return "FALHA", "prova reutilizada: " + rep[0]
    if ok != set(casos):
        return "FALHA", "carga sem prova de ABORTA para: " + ", ".join(sorted(set(casos) - ok))
    return "PASSA", ""


def ordem_da_janela(regra_sql):
    """PARTITION BY e ORDER BY da janela de ROW_NUMBER, em qualquer forma (AS rn ou QUALIFY), por parênteses balanceados."""
    m = re.search(r"ROW_NUMBER\(\)\s+OVER\s*\(", regra_sql, re.I)
    if not m:
        return None, None
    i, nivel = m.end(), 1
    while i < len(regra_sql) and nivel:
        nivel += {"(": 1, ")": -1}.get(regra_sql[i], 0)
        i += 1
    dentro = regra_sql[m.end():i - 1]
    q = re.match(r"\s*PARTITION BY (.*?)\s+ORDER BY (.*)$", dentro, re.S | re.I)
    return (q.group(1), q.group(2)) if q else ("", dentro)


def v_contrato_codigos(p, r):
    conf = p.m["conferencia"]
    cats = {v.get("categoria") for v in conf["verificacoes"] if v.get("modo") == "bloqueia"}
    falta = [c for c in p.perfil["conferencia"]["categorias_obrigatorias"] if c not in cats]
    if falta:
        return "FALHA", "conferência sem as categorias " + ", ".join(falta)
    for amb in p.m["ambientes"]:
        c = p.ctx(amb)
        for forma in c.formas:
            rel = f"sql/{amb}/03{forma}_conferencia_{'view' if forma == 'A' else 'tabela'}.{amb}.sql"
            if not p.existe(rel):
                return "FALHA", f"conferência ausente: {rel}"
            t = p.ler(rel)
            contrato = conf["contrato"][forma]
            lista = re.search(r"UNNEST\((\[[^\]]*\])\) AS e", t)
            if not lista or lista.group(1) != "[" + ", ".join(lit(x) for x in contrato) + "]":
                return "FALHA", f"{rel}: lista do COB diferente do contrato"
            for cod in contrato:
                n = len(re.findall(rf"SELECT '{re.escape(cod)}'[ ,]", t))
                if n != 1:
                    return "FALHA", f"{rel}: código {cod} aparece {n} vezes"
            if len(re.findall(r"^  SELECT '", t, re.M)) != len(contrato):
                return "FALHA", f"{rel}: código fora do contrato"
            for trecho in ("res IN ('PASSA', 'FALHA', 'INFORMA') AND obt IS NOT NULL", "COUNTIF(IFNULL(r.qt, 0) = 1)",
                           f"IF(ok = {len(contrato)} AND total = {len(contrato)}, 'PASSA', 'FALHA')"):
                if trecho not in t:
                    return "FALHA", f"{rel}: COB sem {trecho!r}"
    part, ordem = ordem_da_janela(p.m["regra_sql"])
    if ordem is not None:
        alias = p.m["objeto"].get("alias_linha")
        if not alias:
            return "FALHA", "regra com janela sem objeto.alias_linha"
        calculados = set(re.findall(r"\bAS\s+(\w+)", p.m["regra_sql"]))
        particao = set(re.findall(r"\w+", part))
        campos = {f for k in p.m["colunas"] for f in re.findall(rf"\b{re.escape(alias)}\.(\w+)", k["expr"])}
        faltam = sorted(f for f in campos - particao - calculados if not re.search(rf"\b{f}\b", ordem))
        if faltam:
            return "FALHA", "desempate parcial: fora da ordenação da janela " + ", ".join(faltam)
    return "PASSA", ""


RAMOS = [0, 1, 2, 3, 4, 5, 6]
# trecho da mensagem do ASSERT (gerada pelo kit, sql_carga) que cada caso de prova da carga tem de mostrar
CASOS_CARGA = {"carga_chave_repetida": ("chave repetida ou nula",), "carga_chave_trocada": ("chaves diferentes das da origem",),
               # regra que agrega sem grupo devolve uma linha com a origem vazia: quem aborta é o ASSERT do conjunto de chaves
               "carga_origem_vazia": ("origem vazia", "chaves diferentes das da origem")}


def v_disparo(p, r):
    for amb in p.m["ambientes"]:
        for forma in p.ctx(amb).formas:
            agir = "CARREGAR" if forma == "B" else "CONFERIR"
            rel = (f"carga/{amb}_forma_B/00_decide_carga.{amb}.sql" if forma == "B"
                   else f"carga/{amb}_forma_A/00_decide_conferencia.{amb}.sql")
            if not p.existe(rel):
                return "FALHA", f"disparo ausente: {rel}"
            t = p.ler(rel)
            if len(re.findall(rf"THEN '{agir}'", t)) != 6 or "ELSE 'AGUARDAR'" not in t:
                return "FALHA", f"{rel}: sem os seis ramos e o AGUARDAR"
            if "IS DISTINCT FROM" not in t or not re.search(r"= 'COB' AND \w+ = 'PASSA'\) = 1 AND COUNTIF\(\w+ = 'FALHA'\) = 0", t):
                return "FALHA", f"{rel}: aprovação sem COB e sem FALHA, ou sem o ramo da impressão"
    provas = (p.m.get("provas") or {}).get("disparo", [])
    rep = chave_unica_de_prova(p, "disparo")
    if rep:
        return "FALHA", "prova do disparo reutilizada: " + rep[0]
    for forma in p.m["formas"]:
        agir = "CARREGAR" if forma == "B" else "CONFERIR"
        for ramo in RAMOS:
            esperada = "AGUARDAR" if ramo == 0 else agir
            ok = False
            for pr in provas:
                if pr.get("ramo") == ramo and forma in pr.get("formas", []):
                    if pr.get("leitor") == "acao" and len(pr.get("formas", [])) != 1:
                        return "FALHA", f"prova de ação em texto vale para uma forma só: {pr.get('caso')}"
                    decide = {"A": "00_decide_conferencia", "B": "00_decide_carga"}
                    scr = (pr.get("scripts") or {}).get(forma, pr.get("script") if len(pr.get("formas", [])) == 1 else None)
                    aceitos = [f"carga/{a}_forma_{forma}/{decide[forma]}.{a}.sql" for a in p.m["ambientes"]]
                    if not scr or not script_admissivel({"script": scr}, aceitos):
                        return "FALHA", f"forma {forma}: prova do disparo sem o script do disparo dessa forma ({pr.get('caso')})"
                    val, erro = ler_prova(p, pr, {"acao_por_forma", "acao"})
                    if erro:
                        return "FALHA", erro
                    ok = ok or prova_acao(val, pr["leitor"], forma, esperada)
            if not ok:
                return "FALHA", f"forma {forma}: ramo {ramo} sem prova de {esperada}"
    return "PASSA", ""


DESTROI = re.compile(r"\b(?:DROP|TRUNCATE)\s+(?:TABLE|VIEW|SCHEMA|EXTERNAL|MATERIALIZED|FUNCTION|PROCEDURE)\b", re.I)
ALTERA = re.compile(r"^(CREATE (?:OR REPLACE )?(?:VIEW|TABLE IF NOT EXISTS|TABLE|SCHEMA IF NOT EXISTS) `([^`]+)`|ALTER SCHEMA `([^`]+)`|"
                    r"UPDATE `([^`]+)`|MERGE(?: INTO)? `([^`]+)`|"
                    r"INSERT INTO `([^`]+)`|DELETE FROM `([^`]+)`)", re.M)
GUARDA = re.compile(r"RAISE USING MESSAGE = 'ABORTA: (?:dataset )?(\w+) existe sem a marca")


def v_guarda_objeto(p, r):
    alteram = {}
    for rel, t in p.sqls().items():
        if DESTROI.search(t):
            return "FALHA", f"{rel}: instrução destrutiva (DROP ou TRUNCATE) no pacote"
        alts = list(ALTERA.finditer(t))
        if not alts:
            continue
        alteram[norm_script(rel)] = rel
        primeira = alts[0].start()
        guardados = set(GUARDA.findall(t[:primeira]))
        for a in alts:
            alvo = next(g for g in a.groups()[1:] if g).split(".")[-1]
            if alvo not in guardados:
                return "FALHA", f"{rel}: {alvo} alterado sem guarda antes da primeira alteração"
    p0 = "sql/00_pre_requisitos_acesso.sql"
    if not p.existe(p0) or "BASE TABLE" not in p.ler(p0):
        return "FALHA", "P0 ausente ou sem BASE TABLE"
    provados, intactos = set(), set()
    rep = chave_unica_de_prova(p, "guarda")
    if rep:
        return "FALHA", "prova de guarda reutilizada: " + rep[0]
    for pr in (p.m.get("provas") or {}).get("guarda", []):
        val, erro = ler_prova(p, pr, {"texto_aborta", "erro_aborta", "verdadeiro"})
        if erro:
            return "FALHA", erro
        if not prova_aborta(val, pr["leitor"]):
            return "FALHA", f"prova de guarda sem ABORTA ou sem intacto: {pr.get('caso')}"
        alvos = [pr["script"]] + list(pr.get("scripts_intactos") or [])
        if pr["leitor"] == "verdadeiro":
            intactos |= {norm_script(x) for x in alvos}
        else:
            provados.add(norm_script(pr["script"]))
            if pr["leitor"] == "erro_aborta":  # o objeto já traz tabela_intacta
                intactos.add(norm_script(pr["script"]))
    if intactos - provados:
        return "FALHA", "prova de intacto sem a prova ABORTA do mesmo script"
    falta = sorted(rel for k, rel in alteram.items() if k not in provados)
    if falta:
        return "FALHA", "script sem prova de guarda contra objeto alheio: " + ", ".join(falta)
    falta = sorted(rel for k, rel in alteram.items() if k not in intactos)
    if falta:
        return "FALHA", "script sem prova de destino intacto depois do ABORTA: " + ", ".join(falta)
    return "PASSA", ""


def v_sabotagem_por_verificacao(p, r):
    rep = chave_unica_de_prova(p, "sabotagens")
    if rep:
        return "FALHA", rep[0]
    exigidos = {v["codigo"] for v in p.m["conferencia"]["verificacoes"] if v["modo"] == "bloqueia"} | {"F1", "COB"}
    cobertos = set()
    for s in p.m.get("sabotagens", []):
        for pr in s.get("provas", []):
            forma = pr.get("forma")
            conf = {"A": "03A_conferencia_view", "B": "03B_conferencia_tabela"}
            if forma not in conf or forma not in p.m["formas"] or not script_admissivel(
                    pr, [f"sql/{a}/{conf[forma]}.{a}.sql" for a in p.m["ambientes"]]):
                return "FALHA", f"prova de sabotagem com forma ou script fora da conferência da forma: {pr.get('caso')}"
            val, erro = ler_prova(p, pr, {"lista_codigos", "mapa_status"})
            if erro:
                return "FALHA", erro
            formas_v = {v["codigo"]: v["formas"] for v in p.m["conferencia"]["verificacoes"]}
            for cod in s.get("verificacoes", []):
                no_contrato = cod == "COB" or cod in p.m["conferencia"]["contrato"].get(forma, [])
                da_forma = cod in ("F1", "COB") or forma in formas_v.get(cod, [])
                if no_contrato and da_forma and prova_reprova(val, pr["leitor"], cod):
                    cobertos.add(cod)
    falta = sorted(exigidos - cobertos)
    if falta:
        return "FALHA", "verificação sem sabotagem que a reprove: " + ", ".join(falta)
    return "PASSA", ""


def conformidade_md(resultados):
    linhas = ["| Regra | Nível | Resultado | Motivo |", "|---|---|---|---|"]
    for x in resultados:
        linhas.append(f"| {x['id']} | {x['nivel']} | {x['resultado']} | {x['motivo'] or '—'} |")
    return "\n".join(linhas) + "\n"


def v_molde_secoes(p, r, conformidade=None):
    molde = p.perfil["molde"]
    for papel in ("ET", "EF"):
        rel = p.doc(papel)
        if not rel or not p.existe(rel):
            return "FALHA", f"{papel} ausente"
        mol = molde[papel.lower()]
        titulos = [norm_titulo(t) for t in secoes_nivel2(p.ler(rel))]
        extras = {norm_titulo(x) for x in mol.get("extras", [])}
        i = 0
        for item in mol["titulos"]:
            aceitos = {norm_titulo(item["titulo"])} | {norm_titulo(x) for x in item.get("variantes", [])}
            while i < len(titulos) and titulos[i] not in aceitos:
                if titulos[i] not in extras:
                    return "FALHA", f"{papel}: seção fora do molde {titulos[i]!r}"
                i += 1
            if i == len(titulos):
                return "FALHA", f"{papel}: seção do molde ausente {item['titulo']!r}"
            i += 1
        for t in titulos[i:]:
            if t not in extras:
                return "FALHA", f"{papel}: seção fora do molde {t!r}"
    docs = p.m.get("documentos") or {}
    for papel, tipos in OBRIGATORIOS.items():
        rel = p.doc(papel)
        if not rel or rel not in docs or not p.existe(rel):
            return "FALHA", f"documento {papel} ausente do manifesto ou do pacote"
        presentes = [b.get("gerado") for b in docs[rel]]
        texto = p.ler(rel)
        for tipo in tipos:
            if tipo not in presentes:
                return "FALHA", f"{papel}: bloco gerado obrigatório ausente: {tipo}"
            if tipo == "conformidade":
                if conformidade is not None:
                    i0, i1 = texto.find(CONF_INI), texto.find(CONF_FIM)
                    if i0 < 0 or i1 < 0 or texto[i0 + len(CONF_INI) + 1:i1] != conformidade:
                        return "FALHA", f"{papel}: conformidade desatualizada (rodar verificar --gravar-et)"
            elif GERADOS[tipo](p.m) not in texto:
                return "FALHA", f"{papel}: bloco {tipo} diferente do regerado"
    return "PASSA", ""


PASSOS_ENVIO = ["VERIFICAR O PACOTE.", "CONFERIR AS PENDÊNCIAS DECLARADAS.", "REMEDIR OS NÚMEROS DO ENVIO.", "REVISAR O E-MAIL.",
                "OBTER A AUTORIZAÇÃO DO DONO.", "ENVIAR O E-MAIL (DONO).", "REGISTRAR O ENVIO."]


def runbook():
    return os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "tools",
                                         "runbook_analise.py"))


_RB = []


def runbook_mod():
    """O gerador de runbook do framework, carregado uma vez no mesmo processo (sem abrir um Python por chamada)."""
    if not _RB:
        import importlib.util
        cam = runbook()
        if not os.path.isfile(cam):
            raise ErroUso(f"gerador de runbook ausente: {cam}")
        sys.path.insert(0, os.path.dirname(cam))
        spec = importlib.util.spec_from_file_location("runbook_analise_kit", cam)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _RB.append(mod)
    return _RB[0]


def runbook_conferir(xlsx):
    rb = runbook_mod()
    try:
        return rb.conferir_wb(rb.pp._abrir(xlsx))
    except Exception as e:  # xlsx ausente, ilegível ou corrompido: a conferência reprova
        return [f"não abriu {xlsx}: {type(e).__name__}"]


def v_sql_regerado(p, r):
    """Todo SQL do pacote é o regerado do manifesto do pacote: edição à mão depois do `gerar` reprova."""
    esperado = {k: v for k, v in arquivos_do_pacote(p.m, p.perfil).items() if k.endswith(".sql")}
    atuais = p.sqls()
    fora = sorted(set(atuais) - set(esperado))
    if fora:
        return "FALHA", "SQL que o manifesto não gera: " + ", ".join(fora[:3])
    for rel, txt in sorted(esperado.items()):
        if rel not in atuais:
            return "FALHA", f"SQL ausente: {rel}"
        if atuais[rel] != txt:
            return "FALHA", f"SQL diferente do regerado do manifesto: {rel}"
    return "PASSA", ""


def v_checklist_envio(p, r):
    if not p.existe("checklist-envio.json") or not p.existe("checklist-envio.xlsx"):
        return "FALHA", "checklist de envio (json ou xlsx) ausente"
    try:
        c = json.loads(p.ler("checklist-envio.json"))
        acoes = [x[2] for x in c["roteiro"]]
    except (ValueError, KeyError, IndexError, TypeError):
        return "FALHA", "checklist ilegível"
    if len(acoes) != len(PASSOS_ENVIO) or any(not a.startswith(e) for a, e in zip(acoes, PASSOS_ENVIO)):
        return "FALHA", "checklist sem os passos do kit, na ordem (autorização do dono antes do envio)"
    if runbook_conferir(p.caminho("checklist-envio.xlsx")):
        return "FALHA", "runbook_analise conferir reprovou o xlsx"
    rb = runbook_mod()
    ws = rb.pp._abrir(p.caminho("checklist-envio.xlsx"))["Roteiro"]
    linhas = [[str(c.value or "") for c in l[:3]] for l in ws.iter_rows(min_row=2) if any(c.value for c in l[:3])]
    if linhas != [[str(x) for x in passo[:3]] for passo in c["roteiro"]]:
        return "FALHA", "o Roteiro do xlsx difere do roteiro do JSON da checklist"
    return "PASSA", ""


def v_manual(p, r):
    for c in p.m.get("conferencias_manuais", []):
        if c.get("regra") == r["id"] and c.get("quem") and re.fullmatch(r"\d{2}/\d{2}/\d{4}", str(c.get("data", ""))) \
                and c.get("resultado") == "PASSA" and c.get("arquivo") and p.existe(c["arquivo"]):
            return "PASSA", f"conferência manual de {c['quem']} em {c['data']}"
    return "FALHA", "conferência manual sem evidência (quem, data, resultado, arquivo)"


VERIFICADORES = {
    "produto_declarado": v_produto_declarado, "sem_replica": v_sem_replica, "origem_tabela_fisica": v_origem_tabela_fisica,
    "view_prefixo": v_view_prefixo, "pk_sufixo": v_pk_sufixo, "indicador_bool": v_indicador_bool,
    "nomes_padrao": v_nomes_padrao, "descricao_colunas": v_descricao_colunas, "rotulos": v_rotulos,
    "orquestracao": v_orquestracao, "frescor": v_frescor, "origens_permitidas": v_origens_permitidas,
    "sem_decisao_do_publicador": v_sem_decisao_do_publicador, "email_codigo": v_email_codigo,
    "carga_assert": v_carga_assert, "contrato_codigos": v_contrato_codigos, "disparo": v_disparo,
    "guarda_objeto": v_guarda_objeto, "sabotagem_por_verificacao": v_sabotagem_por_verificacao,
    "molde_secoes": v_molde_secoes, "checklist_envio": v_checklist_envio, "sql_regerado": v_sql_regerado,
}


def data_valida(s):
    from datetime import datetime
    try:
        datetime.strptime(str(s), "%d/%m/%Y")
        return True
    except ValueError:
        return False


def texto_real(s, minimo=10):
    return isinstance(s, str) and len(s.strip()) >= minimo


def avaliar_regra(p, r, conformidade=None):
    estados, motivos = [], []
    p.historicas = set()
    for v in r["verificadores"]:
        nome = v["nome"]
        try:
            if nome == "manual":
                e, mot = v_manual(p, r)
            elif nome == "molde_secoes":
                e, mot = v_molde_secoes(p, r, conformidade)
            else:
                e, mot = VERIFICADORES[nome](p, r)
        except Exception as ex:  # entrada malformada nunca vira PASSA nem derruba o comando
            e, mot = "FALHA", f"{nome}: entrada incompleta ou malformada ({type(ex).__name__}: {ex})"
        estados.append(e)
        if mot:
            motivos.append(f"{nome}: {mot}" if e != "PASSA" else mot)
    if "FALHA" in estados:
        res = "FALHA"
    elif "PENDENTE" in estados:
        res = "PENDENTE_PUBLICADOR"
    elif p.historicas:
        res = "PASSA_HISTORICO"
        motivos.append("prova histórica sem hash: " + ", ".join(sorted(p.historicas)))
    else:
        res = "PASSA"
    if res == "FALHA":
        for d in p.m.get("desvios", []):
            if d.get("regra") == r["id"]:
                et = p.doc("ET")
                ok = (r.get("admite_desvio") is True and texto_real(d.get("decisao")) and data_valida(d.get("data"))
                      and et and p.existe(et) and d["decisao"].strip() in sem_conformidade(p.ler(et)))
                if ok:
                    res = "PASSA_COM_DESVIO"
                    motivos.append(f"desvio decidido em {d['data']}")
                else:
                    motivos.append("desvio inválido (regra não admite, sem data ou sem registro na ET)")
    return {"id": r["id"], "nivel": r.get("nivel", ""), "resultado": res, "motivo": "; ".join(motivos)}


def conferir_perfil_em_uso(m, perfil):
    """Se o manifesto registra o perfil (gravado pelo `iniciar`), o perfil lido tem de ser o mesmo slug e a mesma versão."""
    reg = m.get("perfil")
    if not isinstance(reg, dict):
        raise ErroUso("manifesto sem o perfil registrado: rode `iniciar` (entrada da skill) antes de gerar ou verificar")
    if (reg.get("publicador") != perfil["publicador"]["slug"] or str(reg.get("versao")) != str(perfil["versao"])
            or reg.get("sha256") != hash_perfil(perfil)):
        raise ErroUso(f"perfil diferente do registrado no manifesto ({reg.get('publicador')} {reg.get('versao')} x "
                      f"{perfil['publicador']['slug']} {perfil['versao']}, ou conteúdo trocado): rode `iniciar` de novo")


def hash_perfil(perfil):
    import hashlib
    return hashlib.sha256(json.dumps(perfil, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def verificar(pacote, perfil, gravar_et=False):
    validar_perfil(perfil)
    p = Pacote(pacote, perfil)
    conferir_perfil_em_uso(p.m, perfil)
    tem_molde = [r for r in perfil["regras"] if any(v["nome"] == "molde_secoes" for v in r["verificadores"])]
    outras = [avaliar_regra(p, r) for r in perfil["regras"] if r not in tem_molde]
    conf = conformidade_md(outras)
    if gravar_et:
        et = p.doc("ET")
        if not et or not p.existe(et):
            raise ErroUso("ET ausente: não há onde gravar a conformidade")
        t = p.ler(et)
        i0, i1 = t.find(CONF_INI), t.find(CONF_FIM)
        if i0 < 0 or i1 < 0:
            raise ErroUso("ET sem o bloco de conformidade")
        with open(p.caminho(et), "w", encoding="utf-8", newline="") as fh:  # caminho() confere a contenção
            fh.write(t[:i0 + len(CONF_INI)] + "\n" + conf + t[i1:])
    res = {r["id"]: x for r in perfil["regras"] for x in outras if x["id"] == r["id"]}
    for r in tem_molde:
        res[r["id"]] = avaliar_regra(p, r, conf)
    lista = [res[r["id"]] for r in perfil["regras"]]
    return {"perfil_versao": perfil["versao"], "perfil_sha256": hash_perfil(perfil), "regras": lista,
            "falhas": sorted(x["id"] for x in lista if x["resultado"] == "FALHA"),
            "pendentes_publicador": sorted(x["id"] for x in lista if x["resultado"] == "PENDENTE_PUBLICADOR"),
            "desvios": sorted(x["id"] for x in lista if x["resultado"] == "PASSA_COM_DESVIO"),
            "historicas": sorted(x["id"] for x in lista if x["resultado"] == "PASSA_HISTORICO")}


# ---------------------------------------------------------------- iniciar (entrada da skill)

FASES_SKILL = ["(a) resolver a empresa e o perfil do publicador", "(b) critérios do publicador antes do desenho",
               "(c) produto, grão, regra e consumo", "(d) medir as origens", "(e) manifesto e gerar",
               "(f) carga, conferência e sabotagens no desenvolvimento", "(g) e-mail curto com código e verificar",
               "(h) checklist de envio; envio só com frase literal do dono"]


def iniciar(projeto, objeto, biblioteca, publicador):
    caminho, perfil = resolver_perfil(biblioteca, publicador)
    validar_perfil(perfil)
    if not os.path.isdir(projeto):
        raise ErroUso(f"projeto alvo não encontrado: {projeto}")
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,60}", objeto or ""):
        raise ErroUso(f"objeto inválido ({objeto!r}): minúsculas, dígitos, _ e -")
    pasta = os.path.join(projeto, objeto)
    man = os.path.join(pasta, "manifesto.json")
    if os.path.isfile(man):
        m = ler_json(man, "manifesto")
    else:
        os.makedirs(pasta, exist_ok=True)
        m = {"versao_manifesto": 1, "formas": [], "pacote": {}, "produto": {}}
    m["perfil"] = {"caminho": os.path.abspath(caminho), "versao": perfil["versao"], "publicador": publicador,
                   "sha256": hash_perfil(perfil)}
    with open(man, "w", encoding="utf-8", newline="") as fh:
        json.dump(m, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    return {"manifesto": man, "perfil": m["perfil"], "fases": FASES_SKILL}


if __name__ == "__main__":
    sys.exit(main())
