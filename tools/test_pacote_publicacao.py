#!/usr/bin/env python3
"""Canário da skill pacote-publicacao e do kit dela (especificação: docs/specs/pacote-publicacao/spec.md).

Só dado fictício (tools/fixtures/pacote_publicacao). Prova, por execução:
  A2  pacote limpo aprovado; S1 a S8 reprovam com exatamente o id esperado; um teste de reprovação por regra;
      quatro casos por leitor de evidência; hash do SQL alterado depois da prova reprova.
  A1a-s  o comparador reprova arquivo a mais, ausente, byte alterado, troca com contagem errada e cópia de nao_regerado.
  A3  a pasta da skill não tem nome de cliente (denylist), de dataset ou tabela concretos, nem e-mail; os arquivos novos
      do framework não têm nome de cliente; sabotagem por categoria reprova.
  A4  o perfil vem da biblioteca pelo `iniciar`; dois perfis dão vereditos distintos; perfil trocado, inválido ou sem o
      piso dá rc 2; a skill e o kit não mudam; a SKILL.md manda usar a entrada certa.
  A5  a checklist de envio sai em xlsx conferido; sem o passo de autorização, reprova.
  A6  rastreio de tabelas (D-19, D-20): cada passo ausente reprova, também com GAP; NÃO VALIDADO exige GAP da tabela; GAP
      não bloqueia; alcance (origens, auxiliares, SQL de prd e dev, SQL sem ambiente, medições, declaração); evidência por
      registro estruturado; pipeline sem campo nulo e com canário por forma; cada caso confere o motivo.
Uso: python tools/test_pacote_publicacao.py   (exit 0 PASS; 1 FAIL)
"""
import copy
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, ".agent", "skills", "pacote-publicacao")
KIT = os.path.join(SKILL, "kit", "pacote.py")
FX = os.path.join(ROOT, "tools", "fixtures", "pacote_publicacao")
NOVOS = [os.path.join(SKILL, "SKILL.md"), KIT, os.path.abspath(__file__), os.path.join(FX, "manifesto.json"),
         os.path.join(FX, "perfil.json"), os.path.join(FX, "evidencias.json"),
         os.path.join(ROOT, "docs", "specs", "pacote-publicacao", "spec.md")]

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

spec = importlib.util.spec_from_file_location("pacote_kit", KIT)
kit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kit)

FALHAS = []


def confere(cond, nome, detalhe=""):
    print(("PASS " if cond else "FAIL ") + nome + ("" if cond else f"  -> {detalhe}"))
    if not cond:
        FALHAS.append(nome)


def ler(c):
    with open(c, encoding="utf-8") as fh:
        return fh.read()


def gravar(c, txt):
    os.makedirs(os.path.dirname(c), exist_ok=True)
    with open(c, "w", encoding="utf-8", newline="") as fh:
        fh.write(txt)


def jgravar(c, d):
    gravar(c, json.dumps(d, ensure_ascii=False, indent=1) + "\n")


TMP = tempfile.mkdtemp(prefix="test-pacote-")
PERFIL = json.loads(ler(os.path.join(FX, "perfil.json")))
EVID = ler(os.path.join(FX, "evidencias.json"))


def biblioteca(nome, perfil):
    raiz = os.path.join(TMP, nome)
    jgravar(os.path.join(raiz, "governanca", f"perfil-publicador-{perfil['publicador']['slug']}.json"), perfil)
    return raiz


BIB = biblioteca("bib1", PERFIL)


def iniciado(manifesto=None, bib=BIB, slug="exemplo"):
    """Manifesto (dict) depois do `iniciar` com a biblioteca dada."""
    proj = tempfile.mkdtemp(dir=TMP, prefix="proj-")
    jgravar(os.path.join(proj, "obj", "manifesto.json"), manifesto or json.loads(ler(os.path.join(FX, "manifesto.json"))))
    kit.iniciar(proj, "obj", bib, slug)
    return json.loads(ler(os.path.join(proj, "obj", "manifesto.json")))


BASE = iniciado()


def h(raiz, rel):
    with open(os.path.join(raiz, *rel.split("/")), "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def preencher_hash(out):
    cam = os.path.join(out, "manifesto.json")
    m = json.loads(ler(cam))
    for grupo in m.get("provas", {}).values():
        for p in grupo:
            if not p.get("historica"):
                p["sha256"] = h(out, p["script"])
                if p.get("scripts"):
                    p["sha256s"] = {f: h(out, s) for f, s in p["scripts"].items()}
    for s in m.get("sabotagens", []):
        for p in s.get("provas", []):
            if not p.get("historica"):
                p["sha256"] = h(out, p["script"])
    for o in m.get("origens", []) + [a for a in m.get("auxiliares", []) if isinstance(a, dict)]:
        ev = (o.get("validacao") or {}).get("evidencia") if isinstance(o.get("validacao"), dict) else None
        if isinstance(ev, dict) and ev.get("sha256") == "" and isinstance(ev.get("arquivo"), str) \
                and os.path.isfile(os.path.join(out, *ev["arquivo"].split("/"))):
            ev["sha256"] = h(out, ev["arquivo"])
    jgravar(cam, m)


def ensaio(mut_m=None, mut_gerado=None, mut_depois=None, perfil=None, gravar_et=True, mut_m_depois=None):
    """Sequência da especificação: gerar → mutação do gerado → hash das provas → verificar --gravar-et → verificar."""
    perfil = perfil or PERFIL
    m = copy.deepcopy(BASE)
    if mut_m:
        mut_m(m)
    man = os.path.join(tempfile.mkdtemp(dir=TMP, prefix="m-"), "manifesto.json")
    jgravar(man, m)
    out = tempfile.mkdtemp(dir=TMP, prefix="out-")
    os.rmdir(out)
    kit.gerar(man, out, perfil)
    gravar(os.path.join(out, "evidencias", "execucao.json"), EVID)
    if mut_gerado:
        mut_gerado(out)
    preencher_hash(out)
    if mut_m_depois:
        cam = os.path.join(out, "manifesto.json")
        mm = json.loads(ler(cam))
        mut_m_depois(mm)
        jgravar(cam, mm)
    if gravar_et:
        kit.verificar(out, perfil, gravar_et=True)
    if mut_depois:
        mut_depois(out)
    return kit.verificar(out, perfil), out


def falhas(res):
    return res["falhas"]


# ------------------------------------------------------------------ A2: limpo e S1 a S8

res, OUT_LIMPO = ensaio()
confere(falhas(res) == [] and res["historicas"] == [] and res["pendentes_publicador"] == [], "A2 pacote limpo: nenhuma FALHA, histórica ou pendência",
        [(x["id"], x["motivo"]) for x in res["regras"] if x["resultado"] != "PASSA"])


def col(m, nome):
    return next(k for k in m["colunas"] if k["nome"] == nome)


def s1(m):
    col(m, "vdia_chv_ide")["nome"] = "vdia_cod_chave"
    m["objeto"]["chave"] = "vdia_cod_chave"


def s2(m):
    m["colunas"].append({"nome": "vdia_ind_novo", "tipo": "STRING", "expr": "CAST(NULL AS STRING)", "origem": "nenhuma",
                         "descricao": "Indicador novo de teste, gravado como texto por engano."})


def s3(m):
    col(m, "vdia_cod_loja")["descricao"] = ""


def s4(m):
    for par in m["rotulos"]["pares"]:
        if par[0] == "management":
            par[1] = par[1].replace("-", "_")
    for c in m["rotulos"]["conferencia"]:
        if c["chave"] == "management":
            c["valor"] = c["valor"].replace("-", "_")


def s5(m):
    m["regra_sql"] = "SELECT\n  {colunas}\nFROM `{origem}.pedido` AS e WHERE TRUE"


def s6(m):
    m["medicoes"][0]["resultado"]["tipo_fisico"] = "VIEW"


def s7(out):
    for amb in ("dev", "prd"):
        cam = os.path.join(out, "carga", f"{amb}_forma_B", f"01_carga.{amb}.sql")
        linhas, saida, dentro = ler(cam).split("\n"), [], False
        for l in linhas:
            if l.startswith("ASSERT "):
                dentro = True
            if not dentro:
                saida.append(l)
            if dentro and re.match(r"\s+AS '.*';$", l):
                dentro = False
        gravar(cam, "\n".join(saida))


def s8(m):
    m["sabotagens"] = [s for s in m["sabotagens"] if s["verificacoes"] != ["V2"]]


for nome, kw, esperado in (("S1 chave sem o sufixo", {"mut_m": s1}, ["P05"]),
                           ("S2 indicador STRING", {"mut_m": s2}, ["P06"]),
                           ("S3 coluna sem descrição", {"mut_m": s3}, ["P08"]),
                           ("S4 management com sublinhado", {"mut_m": s4}, ["P09"]),
                           ("S5 objeto que replica a origem", {"mut_m": s5}, ["P01"]),
                           ("S6 origem medida como view", {"mut_m": s6}, ["P03"]),
                           ("S7 carga sem ASSERT", {"mut_gerado": s7}, ["P14", "P22"]),
                           ("S8 verificação bloqueante sem sabotagem", {"mut_m": s8}, ["P18"])):
    r, _ = ensaio(**kw)
    confere(falhas(r) == esperado, f"A2 {nome} -> {esperado}", falhas(r))

# ------------------------------------------------------------------ testes de reprovação por regra (seção 5)


def troca_arquivo(rel, de, para):
    def f(out):
        cam = os.path.join(out, *rel.split("/"))
        t = ler(cam)
        assert de in t, (rel, de)
        gravar(cam, t.replace(de, para, 1))
    return f


def doc_texto(rel, de, para):
    def f(m):
        for b in m["documentos"][rel]:
            if "texto" in b and de in b["texto"]:
                b["texto"] = b["texto"].replace(de, para, 1)
                return
        raise AssertionError((rel, de))
    return f


def r1_disfarce(m):
    m["regra_sql"] = "SELECT\n  {colunas}\nFROM `{origem}.pedido` AS e WHERE 2 = 2"


def r1_excecao(m):
    s5(m)
    m["produto"]["excecao_replica"] = {"motivo": "consumidor sem acesso a camada anterior", "decisao": "manter a copia",
                                       "data": "10/12/2026"}
    doc_texto("ET.md", "Um objeto, formas A e B.", "Um objeto, formas A e B. Exceção: consumidor sem acesso a camada anterior.")(m)


def view_sem_prefixo(m):
    m["objeto"]["view"] = "vx_venda_dia_loja"
    for p in m["provas"]["guarda"]:
        p["script"] = p["script"].replace("vw_venda_dia_loja", "vx_venda_dia_loja")
        p["scripts_intactos"] = [x.replace("vw_venda_dia_loja", "vx_venda_dia_loja") for x in p.get("scripts_intactos", [])]
    m["orquestracao"]["ordem_sql"] = [x.replace("vw_venda_dia_loja", "vx_venda_dia_loja") for x in m["orquestracao"]["ordem_sql"]]


def sem_categoria(m):
    next(v for v in m["conferencia"]["verificacoes"] if v["codigo"] == "V7").pop("categoria")


def sem_ramo3(m):
    m["provas"]["disparo"] = [p for p in m["provas"]["disparo"] if p["ramo"] != 3]


def mesma_chave(m):
    next(p for p in m["provas"]["carga"] if p["caso"] == "carga_chave_trocada")["chave"] = "c_rep"


def leitor_errado(m):
    next(s for s in m["sabotagens"] if s["verificacoes"] == ["V5"])["provas"][0]["leitor"] = "mapa_status"


def sem_passo5(out):
    cam = os.path.join(out, "checklist-envio.json")
    c = json.loads(ler(cam))
    del c["roteiro"][4]
    jgravar(cam, c)


def conformidade_adulterada(out):
    cam = os.path.join(out, "ET.md")
    gravar(cam, ler(cam).replace("| P01 |", "| P99 |", 1))


casos = [
    ("P01 réplica disfarçada com WHERE 2 = 2", {"mut_m": r1_disfarce}, ["P01"]),
    ("P01 exceção válida decidida pelo solicitante passa", {"mut_m": r1_excecao}, []),
    ("P02 grão vazio", {"mut_m": lambda m: m["produto"].update(grao="")}, ["P02"]),
    ("P03 leitura sem crase fora das origens", {"mut_m": lambda m: next(v for v in m["conferencia"]["verificacoes"] if v["codigo"] == "V10")
                                                .update(obtido="(SELECT COUNT(*) FROM exemplo-hub-prd.trusted_vendas.outra)")}, ["P03"]),
    ("P04 view sem o prefixo", {"mut_m": view_sem_prefixo}, ["P04"]),
    ("P07 qualificador fora da lista", {"mut_m": lambda m: col(m, "vdia_val_venda").update(nome="vdia_val_xyz_venda")}, ["P07"]),
    ("P09 rótulo diferente só na DDL", {"mut_gerado": troca_arquivo("sql/dev/00_dataset_rf_vendas.dev.sql", "'cc0001'", "'cc0002'")}, ["P09", "P22"]),
    ("P10 orquestração sem responsável", {"mut_m": lambda m: m["orquestracao"].update(dag_responsavel="")}, ["P10"]),
    ("P11 cadência sem classificação", {"mut_m": lambda m: m["frescor"]["cadencia"].update(classificacao="")}, ["P11"]),
    ("P12 origem de trabalho em produção", {"mut_m": lambda m: m["ambientes"]["prd"].update(origem="exemplo-hub-prd.vendas_kb")}, ["P12"]),
    ("P13 frase de decisão do publicador", {"mut_m": doc_texto("README.md", "Consumo: painel de vendas.",
                                                                "Consumo: painel de vendas; o Publicador Exemplo decide a forma.")}, ["P13"]),
    ("P20 rodapé divergente", {"mut_m": doc_texto("pedido/EMAIL.md", "Projeto exemplo-vendas", "Projeto outro")}, ["P20"]),
    ("P20 texto depois do rodapé", {"mut_m": doc_texto("pedido/EMAIL.md", "Projeto exemplo-vendas\n", "Projeto exemplo-vendas\nAbraços.\n")}, ["P20"]),
    ("P20 código ausente do README", {"mut_m": doc_texto("README.md", "Pedido EXPKG-PED-20261213-01.", "Pedido sem código.")}, ["P20"]),
    ("P14 a mesma chave prova dois casos", {"mut_m": mesma_chave}, ["P14"]),
    ("P15 código fora do contrato no SQL", {"mut_gerado": troca_arquivo("sql/prd/03B_conferencia_tabela.prd.sql", "SELECT 'V10' AS cod", "SELECT 'V11' AS cod")}, ["P15", "P22"]),
    ("P15 categoria obrigatória ausente", {"mut_m": sem_categoria}, ["P15"]),
    ("P16 ramo do disparo sem prova", {"mut_m": sem_ramo3}, ["P16"]),
    ("P17 guarda removida", {"mut_gerado": troca_arquivo("sql/dev/02_ft_venda_dia_conferencia.dev.sql", "RAISE USING MESSAGE = 'ABORTA: ft_venda_dia_conferencia existe",
                                                         "SELECT 'sem guarda: ft_venda_dia_conferencia existe")}, ["P17", "P22"]),
    ("P18 leitor com tipo errado", {"mut_m": leitor_errado}, ["P18"]),
    ("P19 seção do molde ausente", {"mut_m": doc_texto("ET.md", "## 1. Objetivo\n\nPublicar a venda diária por loja.\n\n", "")}, ["P19"]),
    ("P19 bloco gerado congelado", {"mut_depois": troca_arquivo("README.md", "| V1 | chave unica |", "| V1 | chave texto livre |")}, ["P19"]),
    ("P19 conformidade adulterada", {"mut_depois": conformidade_adulterada}, ["P19"]),
    ("P21 checklist sem o passo de autorização (A5)", {"mut_gerado": sem_passo5}, ["P21"]),
]
for nome, kw, esperado in casos:
    try:
        r, _ = ensaio(**kw)
        obtido = falhas(r)
    except kit.ErroUso as e:
        obtido = f"ErroUso: {e}"
    confere(obtido == esperado, f"regra: {nome} -> {esperado}", obtido)

# hash: SQL alterado depois da prova
r, _ = ensaio(mut_m_depois=lambda m: None, mut_depois=troca_arquivo("carga/dev_forma_B/01_carga.dev.sql", "COMMIT TRANSACTION;", "COMMIT TRANSACTION; "))
confere(falhas(r) == ["P14", "P17", "P19", "P22"], "evidência: SQL alterado depois da execução reprova (hash; regerado; a conformidade gravada fica desatualizada)", falhas(r))
# prova histórica: aceita só como PASSA_HISTORICO


def historica(m):
    for p in m["provas"]["carga"]:
        p["historica"] = True
        p.pop("sha256", None)


r, _ = ensaio(mut_m_depois=historica)
confere(r["falhas"] == ["P14"], "evidência histórica sem pacote.historico_de reprova", r["falhas"])
r, _ = ensaio(mut_m=lambda m: m["pacote"].update(historico_de="abc1234"), mut_m_depois=historica)
confere(r["falhas"] == [] and r["historicas"] == ["P14"], "evidência histórica com historico_de sai PASSA_HISTORICO, nunca PASSA", (r["falhas"], r["historicas"]))
r, _ = ensaio(mut_gerado=troca_arquivo("sql/prd/01A_vw_venda_dia_loja.prd.sql", "FROM e;", "FROM `exemplo-hub-prd.trusted_vendas.pedido`;"))
confere(falhas(r) == ["P22"], "SQL de prd editado à mão (réplica no corpo da view) reprova", falhas(r))
EV2 = json.loads(EVID)
EV2["c_vazia"]["erro"] = "ABORTA: chaves diferentes das da origem; carga desfeita"
_ev_orig = EVID
EVID = json.dumps(EV2)
r, _ = ensaio(mut_m=lambda m: m.update(regra_sql="WITH e AS (\n  SELECT DATE(MAX(data_pedido)) AS dia, MAX(loja) AS loja, SUM(valor) AS valor_total, LOGICAL_OR(devolvido) AS tem_devolucao\n  FROM `{origem}.pedido`\n)\nSELECT\n  {colunas}\nFROM e"))
EVID = _ev_orig
confere(falhas(r) == [], "agregação sem grupo: origem vazia abortada pelo conjunto de chaves é prova válida", falhas(r))

def sem_par_ramo2_a(m):
    next(p for p in m["provas"]["disparo"] if p["ramo"] == 2)["formas"] = ["B"]


def script_trocado(m):
    next(p for p in m["provas"]["carga"] if p["caso"] == "carga_chave_trocada")["script"] = "sql/dev/02_ft_venda_dia_conferencia.dev.sql"


def forma_trocada(m):
    next(s for s in m["sabotagens"] if s["verificacoes"] == ["V1"])["provas"][0]["forma"] = "A"


for nome, kw, esperado in (("P16 par ramo 2 x forma A sem prova", {"mut_m": sem_par_ramo2_a}, ["P16"]),
                           ("P14 prova com o script de outro arquivo (hash recalculado)", {"mut_m": script_trocado}, ["P14"]),
                           ("P18 prova com a forma trocada (hash recalculado)", {"mut_m": forma_trocada}, ["P18"]),
                           ("P22 SQL a mais no pacote", {"mut_gerado": lambda out: gravar(os.path.join(out, "sql", "dev", "99_extra.dev.sql"), "SELECT 1;\n")}, ["P22"]),
                           ("P22 SQL ausente do pacote", {"mut_gerado": lambda out: os.remove(os.path.join(out, "carga", "prd_forma_A", "00_decide_conferencia.prd.sql"))}, ["P16", "P22"])):
    r, _ = ensaio(**kw)
    confere(falhas(r) == esperado, f"regra: {nome} -> {esperado}", falhas(r))

# pré-revisão do momento 2: contenção de caminho, identificadores, leitura externa, réplica disfarçada, assunto
def doc_fora(m):
    m["documentos"]["../fora.md"] = m["documentos"].pop("AVISO.md")


def prova_fora(m):
    next(p for p in m["provas"]["carga"] if p["caso"] == "carga_chave_repetida")["arquivo"] = "../evidencias/execucao.json"


for nome, kw in (("documento com caminho fora do pacote", {"mut_m": doc_fora}),
                 ("dataset com aspas no nome", {"mut_m": lambda m: m["dataset"].update(nome="rf_x' OR '1")}),
                 ("marca com aspas", {"mut_m": lambda m: m["pacote"].update(marca="[x']")})):
    try:
        ensaio(**kw)
        confere(False, f"gerar recusa {nome} (rc 2)", "aceitou")
    except kit.ErroUso:
        confere(True, f"gerar recusa {nome} (rc 2)")
for nome, kw, esperado in (("P14 prova com arquivo fora do pacote", {"mut_m": prova_fora}, ["P14"]),
                           ("P03 leitura externa por EXTERNAL_QUERY", {"mut_m": lambda m: next(v for v in m["conferencia"]["verificacoes"] if v["codigo"] == "V10")
                                                                       .update(obtido="(SELECT COUNT(*) FROM EXTERNAL_QUERY('conexao', 'SELECT 1'))")}, ["P03"]),
                           ("P01 réplica com a palavra de transformação só em comentário",
                            {"mut_m": lambda m: m.update(regra_sql="SELECT\n  {colunas}\n-- GROUP BY e JOIN so no comentario\nFROM `{origem}.pedido` AS e")}, ["P01"]),
                           ("P20 assunto com texto antes do código", {"mut_m": doc_texto("pedido/EMAIL.md", "**Assunto:** [", "**Assunto:** Pedido [")}, ["P20"])):
    r, _ = ensaio(**kw)
    confere(falhas(r) == esperado, f"regra: {nome} -> {esperado}", falhas(r))

# rc do comando: PASSA_HISTORICO bloqueia (rc 1) mesmo sem FALHA
_, OUT_H = ensaio(mut_m=lambda m: m["pacote"].update(historico_de="abc1234"), mut_m_depois=historica)
q = subprocess.run([sys.executable, "-X", "utf8", KIT, "verificar", OUT_H, "--perfil", os.path.join(BIB, "governanca", "perfil-publicador-exemplo.json")],
                   capture_output=True, text=True, encoding="utf-8")
confere(q.returncode == 1 and json.loads(q.stdout)["falhas"] == [], "rc: PASSA_HISTORICO sem FALHA dá rc 1 (bloqueia o envio)", q.returncode)

# ------------------------------------------------------------------ leitores: quatro casos cada
L = [("lista_codigos", ["V1"], ["V2"], {"V1": "FALHA"}, "reprova", "V1"),
     ("mapa_status", {"V1": "FALHA"}, {"V1": "PASSA"}, ["V1"], "reprova", "V1"),
     ("erro_aborta", {"erro": "ABORTA: x", "tabela_intacta": True}, {"erro": "ABORTA: x", "tabela_intacta": False}, "ABORTA: x", "aborta", None),
     ("texto_aborta", "ABORTA: x", "ok", {"erro": "ABORTA"}, "aborta", None),
     ("verdadeiro", True, False, "true", "aborta", None),
     ("acao_por_forma", {"A": "CONFERIR", "B": "CARREGAR"}, {"A": "AGUARDAR", "B": "AGUARDAR"}, "CARREGAR", "acao", None),
     ("acao", "CARREGAR", "AGUARDAR", {"B": "CARREGAR"}, "acao", None)]
for leitor, pos, neg, tipo_errado, modo, cod in L:
    def ok(v):
        if modo == "reprova":
            return kit.prova_reprova(v, leitor, cod)
        if modo == "aborta":
            return kit.prova_aborta(v, leitor)
        return kit.prova_acao(v, leitor, "B", "CARREGAR")
    confere(ok(pos) and not ok(neg) and not ok(tipo_errado), f"leitor {leitor}: positivo, valor incorreto e tipo errado",
            (ok(pos), ok(neg), ok(tipo_errado)))
    p = kit.Pacote(OUT_LIMPO, PERFIL)
    val, erro = kit.ler_prova(p, {"caso": "x", "script": "carga/dev_forma_B/01_carga.dev.sql", "arquivo": "evidencias/execucao.json",
                                  "chave": "nao_existe", "leitor": leitor, "sha256": h(OUT_LIMPO, "carga/dev_forma_B/01_carga.dev.sql")}, {leitor})
    confere(erro is not None and "chave ausente" in erro, f"leitor {leitor}: chave ausente reprova", erro)

# ------------------------------------------------------------------ A1a-s: comparador


def repo_git(arquivos):
    raiz = tempfile.mkdtemp(dir=TMP, prefix="git-")
    for rel, txt in arquivos.items():
        gravar(os.path.join(raiz, rel), txt)
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    run = lambda *a: subprocess.run(["git", "-C", raiz, "-c", "core.hooksPath=", "-c", "commit.gpgsign=false"] + list(a),
                                    capture_output=True, check=True, env=env)
    run("init", "-q")
    run("-c", "user.email=t@t", "-c", "user.name=t", "add", "--", *arquivos)
    run("-c", "user.email=t@t", "-c", "user.name=t", "-c", "core.autocrlf=false", "commit", "-q", "-m", "base")
    return raiz


ORIGINAL = {"a.sql": "-- Gerado por velho (dev)\nSELECT 1;\n", "b.md": "# B\n\n## Um\nx\n", "hist.md": "historia\n"}
POL = {"arquivos": {"a.sql": {"classe": "identico_salvo", "trocas": [["-- Gerado por velho", "-- Gerado por kit", 1]]},
                    "b.md": {"classe": "identico"}, "hist.md": {"classe": "nao_regerado", "motivo": "registro"},
                    "novo.json": {"classe": "novo", "motivo": "kit"}}}
GIT = repo_git(ORIGINAL)


def comparar_com(gerado, pol=POL):
    pasta = tempfile.mkdtemp(dir=TMP, prefix="ger-")
    for rel, txt in gerado.items():
        gravar(os.path.join(pasta, rel), txt)
    polc = os.path.join(pasta + "-pol.json")
    jgravar(polc, pol)
    return kit.comparar(pasta, GIT, "HEAD", polc)


LIMPO = {"a.sql": "-- Gerado por kit (dev)\nSELECT 1;\n", "b.md": "# B\n\n## Um\nx\n", "novo.json": "{}\n"}
confere(comparar_com(LIMPO) == [], "A1a-s comparador: caso limpo passa", comparar_com(LIMPO))
for nome, ger, pol in (("arquivo a mais", dict(LIMPO, **{"extra.txt": "x"}), POL),
                       ("arquivo ausente", {k: v for k, v in LIMPO.items() if k != "b.md"}, POL),
                       ("byte alterado", dict(LIMPO, **{"b.md": "# B\n\n## Um\ny\n"}), POL),
                       ("troca com contagem errada", LIMPO, {"arquivos": dict(POL["arquivos"], **{"a.sql": {"classe": "identico_salvo", "trocas": [["-- Gerado por velho", "-- Gerado por kit", 2]]}})}),
                       ("cópia de nao_regerado no gerado", dict(LIMPO, **{"hist.md": "historia\n"}), POL)):
    confere(comparar_com(ger, pol) != [], f"A1a-s comparador: {nome} reprova", "passou")

# ------------------------------------------------------------------ A3: nomes na skill
DENY = [l.strip() for l in ler(os.path.join(ROOT, "tools", "sensitive-denylist.txt")).split("\n") if l.strip() and not l.startswith("#")]
ESTRUTURA = [r"\b(?:rw|td|rf)_[a-z0-9]{2,}", r"\b(?:ft|dm|vw|fn)_[a-z0-9]+_[a-z0-9]+", r"`[\w-]+\.[\w-]+\.[\w-]+`",
             r"(?<![\w./{-])[a-z][a-z0-9]*-[a-z0-9-]+\.[a-z_][a-z0-9_]*\.[a-z_][a-z0-9_]*(?![\w({])",
             r"[\w.+-]+@[\w-]+\.[\w.]+"]


def varre(pasta_ou_arqs, estrutura=True):
    arqs = pasta_ou_arqs if isinstance(pasta_ou_arqs, list) else [os.path.join(r, f) for r, _d, fs in os.walk(pasta_ou_arqs) for f in fs]
    achados = []
    for a in arqs:
        if not os.path.isfile(a) or a.endswith((".pyc",)):
            continue
        t = ler(a)
        for rx in DENY + (ESTRUTURA if estrutura else []):
            for mm in re.finditer(rx, t, re.I):
                linha = t[:mm.start()].count("\n") + 1
                if "lint-sensitive:allow" not in t.split("\n")[linha - 1]:
                    achados.append(f"{os.path.basename(a)}:{linha}: {mm.group(0)!r}")
    return achados


confere(varre(SKILL) == [], "A3 pasta da skill sem nome de cliente, dataset, tabela ou e-mail", varre(SKILL)[:5])
confere(varre([a for a in NOVOS if not a.startswith(SKILL)], estrutura=False) == [], "A3 arquivos novos do framework sem nome de cliente",
        varre([a for a in NOVOS if not a.startswith(SKILL)], estrutura=False)[:5])
palavra = next(x for x in DENY if re.fullmatch(r"[A-Za-z]{4,}", x))
for cat, plantado in (("empresa (da denylist)", palavra), ("tabela", "ft_" + "algo_teste"), ("dataset", "rf" + "_algo"), ("e-mail", "a" + "@b.com"),
                      ("projeto.dataset.tabela sem crase", "proj" + "eto-x.dados_y.tabela_z"), ("nome curto sem crase", "proj" + "eto-x.ds.tb")):
    copia = os.path.join(tempfile.mkdtemp(dir=TMP, prefix="sk-"), "skill")
    shutil.copytree(SKILL, copia, ignore=shutil.ignore_patterns("__pycache__"))
    gravar(os.path.join(copia, "SKILL.md"), ler(os.path.join(copia, "SKILL.md")) + f"\nplantado {plantado}\n")
    confere(varre(copia) != [], f"A3 sabotagem: {cat} plantado na skill reprova", "não pegou")

# ------------------------------------------------------------------ A4: perfil pela biblioteca


def sha_skill():
    dig = hashlib.sha256()
    for r, _d, fs in sorted(os.walk(SKILL)):
        for f in sorted(fs):
            if not f.endswith(".pyc"):
                with open(os.path.join(r, f), "rb") as fh:
                    dig.update(f.encode() + fh.read())
    return dig.hexdigest()


ANTES = sha_skill()
P2 = copy.deepcopy(PERFIL)
P2["versao"] = "2.0"
P2["nomes"]["sufixo_chave"] = "_chv_pk"
BIB2 = biblioteca("bib2", P2)
cam, perfil1 = kit.resolver_perfil(BIB, "exemplo")
cam2, perfil2 = kit.resolver_perfil(BIB2, "exemplo")
confere(cam != cam2 and perfil1["versao"] != perfil2["versao"], "A4 resolver-perfil acha o perfil de cada biblioteca", (cam, cam2))
m2 = iniciado(bib=BIB2)
confere(m2["perfil"]["versao"] == "2.0" and BASE["perfil"]["versao"] == "1.0", "A4 iniciar grava o perfil resolvido no manifesto",
        (m2["perfil"], BASE["perfil"]))
r2, _ = ensaio(mut_m=lambda m: m.update(perfil=m2["perfil"]), perfil=P2)
confere(falhas(r2) == ["P05", "P07"], "A4 o mesmo pacote com o perfil da outra biblioteca dá outro veredito (sufixo da chave)", falhas(r2))


def rc_de(fn):
    try:
        fn()
        return 0
    except kit.ErroUso:
        return 2


confere(rc_de(lambda: ensaio(perfil=P2)) == 2, "A4 manifesto de uma biblioteca verificado com o perfil da outra: rc 2")
P1b = copy.deepcopy(PERFIL)
P1b["descricao"]["min_caracteres"] = 5
confere(rc_de(lambda: ensaio(perfil=P1b)) == 2, "A4 perfil com o conteúdo trocado e a mesma versão: rc 2")
confere(rc_de(lambda: ensaio(mut_m=lambda m: m.pop("perfil"))) == 2, "A4 manifesto sem o perfil registrado: rc 2")
for nome, mut in (("regras vazia", lambda p: p.update(regras=[])),
                  ("id repetido", lambda p: p["regras"][1].update(id="P01")),
                  ("regra sem verificador", lambda p: p["regras"][1].update(verificadores=[])),
                  ("verificador desconhecido", lambda p: p["regras"][1].update(verificadores=[{"nome": "inventado"}])),
                  ("sem o piso", lambda p: p.update(regras=[r for r in p["regras"] if r["id"] != "P21"]))):
    pv = copy.deepcopy(PERFIL)
    mut(pv)
    confere(rc_de(lambda: kit.validar_perfil(pv)) == 2, f"A4 perfil inválido ({nome}): rc 2")
confere(rc_de(lambda: kit.resolver_perfil(os.path.join(TMP, "nao-existe"), "exemplo")) == 2, "A4 biblioteca inexistente: rc 2")
confere(rc_de(lambda: kit.resolver_perfil(BIB, "outro")) == 2, "A4 biblioteca sem o perfil do publicador: rc 2")
confere(rc_de(lambda: kit.resolver_perfil(BIB, "Outro!")) == 2, "A4 publicador inválido: rc 2")
confere(sha_skill() == ANTES, "A4 a skill e o kit não mudam ao trocar de perfil")
SK = ler(os.path.join(SKILL, "SKILL.md"))
confere(re.search(r"pacote\.py\S* iniciar\b.*--biblioteca.*--publicador", SK) is not None, "A4 SKILL.md: entrada pelo iniciar com biblioteca e publicador")
confere(re.search(r"perfil-publicador-[a-z0-9]", SK) is None, "A4 SKILL.md: nenhum caminho de perfil fixo")
pos = [SK.find(f"({x})") for x in "abcdefgh"]
confere(all(p >= 0 for p in pos) and pos == sorted(pos), "A4 SKILL.md: fases (a) a (h) na ordem", pos)
confere("perfil ausente" in SK and "frase literal do dono" in SK, "A4 SKILL.md: parada com perfil ausente e frase literal antes do envio")

# ------------------------------------------------------------------ A5: xlsx
xl = os.path.join(OUT_LIMPO, "checklist-envio.xlsx")
q = subprocess.run([sys.executable, "-B", kit.runbook(), "conferir", xl], capture_output=True)
confere(os.path.isfile(xl) and q.returncode == 0, "A5 checklist em xlsx gerada e conferida", q.returncode)

# edge-case-hunter do momento 3: cada caso alto e os médios corrigidos
def regra(sql):
    return lambda m: m.update(regra_sql=sql)


def dup_management(m):
    m["rotulos"]["pares"].insert(0, ["management", "area_sub_time"])


def tudo_informa(m):
    for v in m["conferencia"]["verificacoes"]:
        v["modo"] = "informa"


def disparo_reusado(m):
    for p in m["provas"]["disparo"]:
        if p["ramo"] >= 2:
            p["chave"] = "d_1"


def guarda_reusada(m):
    for p in m["provas"]["guarda"]:
        p["chave"] = "g_0"


def disparo_so_script_b(m):
    for p in m["provas"]["disparo"]:
        p.pop("scripts", None)


def qualify(m):
    m["regra_sql"] = ("WITH e AS (\n  SELECT DATE(data_pedido) AS dia, loja, valor AS valor_total, devolvido AS tem_devolucao\n"
                      "  FROM `{origem}.pedido`\n  QUALIFY ROW_NUMBER() OVER (PARTITION BY DATE(data_pedido) ORDER BY atualizado_em DESC) = 1\n)\n"
                      "SELECT\n  {colunas}\nFROM e")


def chaves_do_destino(m):
    m["chaves_origem_sql"] = "SELECT vdia_dat_venda, vdia_cod_loja FROM `exemplo-proj-prd.rf_vendas.ft_venda_dia_loja`"


ORIG = "FROM `{origem}.pedido` AS e"
for nome, kw, esperado in (
        ("P01 tautologia com texto", {"mut_m": regra("SELECT\n  {colunas}\n" + ORIG + " WHERE 'a' = 'a'")}, ["P01"]),
        ("P01 filtro real depois de WHERE 1 = 1 passa", {"mut_m": regra("SELECT\n  {colunas}\n" + ORIG + " WHERE 1 = 1 AND e.loja <> 'x'")}, []),
        ("P03 crase por parte fora das origens", {"mut_m": regra("SELECT\n  {colunas}\n" + ORIG + " WHERE e.loja IN (SELECT loja FROM `outro-proj`.`ds`.`tab`)")}, ["P03"]),
        ("P03 junção por vírgula fora das origens", {"mut_m": regra("SELECT\n  {colunas}\n" + ORIG + ", `outro-proj.ds.tab` AS f WHERE e.loja = f.loja")}, ["P03"]),
        ("P03 FROM de função não é leitura", {"mut_m": regra("SELECT\n  {colunas}\n" + ORIG + " WHERE EXTRACT(YEAR FROM e.dia) > 2000")}, []),
        ("P15 desempate parcial na forma QUALIFY", {"mut_m": qualify}, ["P15"]),
        ("P09 rótulo com chave repetida", {"mut_m": dup_management}, ["P09"]),
        ("P15 conferência sem verificação que bloqueia", {"mut_m": tudo_informa}, ["P01", "P15"]),
        ("P16 a mesma prova para vários ramos", {"mut_m": disparo_reusado}, ["P16"]),
        ("P16 prova da forma A só com o script da B", {"mut_m": disparo_so_script_b}, ["P16"]),
        ("P17 a mesma prova para várias guardas", {"mut_m": guarda_reusada}, ["P17"]),
        ("P14 chaves da origem lidas do destino", {"mut_m": chaves_do_destino}, ["P14"]),
        ("P13 frase proibida com espaço e quebra de linha", {"mut_m": doc_texto("README.md", "Consumo: painel de vendas.", "Consumo: painel de vendas; o  Publicador\nExemplo decide a forma.")}, ["P13"]),
        ("P17 instrução destrutiva no pacote", {"mut_gerado": lambda out: gravar(os.path.join(out, "sql", "prd", "zz_limpa.prd.SQL"), "DROP TABLE `x.y.z`;\n")}, ["P17", "P22"]),
        ("P20 assunto com Re: repetido passa", {"mut_m": doc_texto("pedido/EMAIL.md", "**Assunto:** [", "**Assunto:** Re: RES: [")}, []),
        ("P07 prefixo de coluna diferente do objeto", {"mut_m": lambda m: col(m, "vdia_val_venda").update(nome="zzzz_val_venda")}, ["P07"])):
    try:
        r, _ = ensaio(**kw)
        obtido = falhas(r)
    except kit.ErroUso as e:
        obtido = f"ErroUso: {e}"
    confere(obtido == esperado, f"edge: {nome} -> {esperado}", obtido)
for nome, mut in (("documento com nome de SQL", lambda m: m["documentos"].update({"sql/prd/00_x.prd.sql": [{"texto": "DROP TABLE x;"}]})),
                  ("segunda instrução na regra", regra("SELECT\n  {colunas}\n" + ORIG + ";\nUPDATE `a.b.c` SET x = 1 WHERE TRUE")),
                  ("modo fora do domínio", lambda m: m["conferencia"]["verificacoes"][1].update(modo="bloquear"))):
    confere(rc_de(lambda: ensaio(mut_m=mut)) == 2, f"edge: gerar recusa {nome} (rc 2)")
# conformidade não trava a correção: frase plantada, gravada no bloco, depois corrigida
r, OUT_F = ensaio(mut_m=doc_texto("README.md", "Consumo: painel de vendas.", "Consumo: painel de vendas; o Publicador Exemplo decide a forma."))
cam = os.path.join(OUT_F, "README.md")
gravar(cam, ler(cam).replace("; o Publicador Exemplo decide a forma.", "."))
mm = json.loads(ler(os.path.join(OUT_F, "manifesto.json")))
doc_texto("README.md", "Consumo: painel de vendas; o Publicador Exemplo decide a forma.", "Consumo: painel de vendas.")(mm)
jgravar(os.path.join(OUT_F, "manifesto.json"), mm)
kit.verificar(OUT_F, PERFIL, gravar_et=True)
confere(falhas(kit.verificar(OUT_F, PERFIL)) == [], "edge: o bloco de conformidade não trava a correção de uma frase proibida")
# fim de linha CRLF no checkout não reprova o pacote correto
_, OUT_C = ensaio()
for r_, _d, fs in os.walk(OUT_C):
    for f in fs:
        if f.endswith((".sql", ".md")):
            c = os.path.join(r_, f)
            with open(c, "rb") as fh:
                b = fh.read()
            with open(c, "wb") as fh:
                fh.write(b.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
confere(falhas(kit.verificar(OUT_C, PERFIL)) == [], "edge: pacote correto com CRLF no checkout passa")
# entrada malformada: rc 2 pela linha de comando, nunca traceback com rc 1
_, OUT_M = ensaio()
mm = json.loads(ler(os.path.join(OUT_M, "manifesto.json")))
mm["produto"]["excecao_replica"] = True
mm["sabotagens"].append("x")
jgravar(os.path.join(OUT_M, "manifesto.json"), mm)
q = subprocess.run([sys.executable, "-X", "utf8", KIT, "verificar", OUT_M, "--perfil", os.path.join(BIB, "governanca", "perfil-publicador-exemplo.json")],
                   capture_output=True, text=True, encoding="utf-8")
confere(q.returncode in (1, 2) and "Traceback" not in q.stderr, "edge: manifesto malformado sem traceback", (q.returncode, q.stderr[-200:]))
polm = os.path.join(TMP, "pol-malformada.json")
jgravar(polm, {"arquivos": {"a.sql": "identico"}})
q = subprocess.run([sys.executable, "-X", "utf8", KIT, "comparar", "--gerado", OUT_M, "--git", GIT, "--ref", "HEAD", "--politica", polm],
                   capture_output=True, text=True, encoding="utf-8")
confere(q.returncode == 2 and "Traceback" not in q.stderr, "edge: política malformada dá rc 2", (q.returncode, q.stderr[-200:]))

# rodada 1 do momento 3: um teste por achado
def rc_cli(*args):
    return subprocess.run([sys.executable, "-X", "utf8", KIT] + list(args), capture_output=True, text=True, encoding="utf-8").returncode


PERFIL_ARQ = os.path.join(BIB, "governanca", "perfil-publicador-exemplo.json")
confere(rc_cli("verificar", OUT_LIMPO, "--perfil", PERFIL_ARQ) == 0, "Q1-18 pacote limpo: rc 0 pela linha de comando")
confere(rc_cli("verificar", OUT_LIMPO, "--perfil", PERFIL_ARQ, "--manifesto", os.path.join(FX, "manifesto.json")) == 2,
        "Q1-01 o verificar não aceita manifesto externo (rc 2)")
for nome, mut in (("componente com unidade no caminho", lambda m: m["documentos"].update({"docs/D:fora.md": m["documentos"].pop("AVISO.md")})),
                  ("quebra de linha em campo de comentário", lambda m: m["pacote"].update(versao="v1\nDROP TABLE x")),
                  ("';' na expressão de coluna", lambda m: col(m, "vdia_cod_loja").update(expr="e.loja; DROP TABLE x")),
                  ("tipo de coluna inválido", lambda m: col(m, "vdia_cod_loja").update(tipo="STRING; x")),
                  ("';' na condição da verificação", lambda m: m["conferencia"]["verificacoes"][9].update(condicao="obt = 0; x"))):
    confere(rc_de(lambda: ensaio(mut_m=mut)) == 2, f"Q1-02/03/04 gerar recusa {nome} (rc 2)")


def manifesto_do_pacote(out, mut):
    cam = os.path.join(out, "manifesto.json")
    mm = json.loads(ler(cam))
    mut(mm)
    jgravar(cam, mm)


_, OUT_Q = ensaio()
manifesto_do_pacote(OUT_Q, lambda mm: mm["documentos"].update({"sql/prd/00_dataset_rf_vendas.prd.sql.md": mm["documentos"]["AVISO.md"]}))
confere(rc_de(lambda: kit.verificar(OUT_Q, PERFIL)) == 2, "Q1-05 verificar recusa documento com caminho reservado no manifesto do pacote (rc 2)")
for nome, kw, esperado in (
        ("Q1-06 réplica com WHERE (TRUE)", {"mut_m": regra("SELECT\n  {colunas}\n" + ORIG + " WHERE (TRUE)")}, ["P01"]),
        ("Q1-06 réplica com CASE de ramo constante", {"mut_m": regra("SELECT\n  {colunas}\n, CASE WHEN FALSE THEN 1 ELSE 0 END AS z\n" + ORIG)}, ["P01"]),
        ("Q1-07 leitura com vírgula sem espaço", {"mut_m": regra("SELECT\n  {colunas}\n" + ORIG + ",outro.ds.tab AS f WHERE e.loja = f.loja")}, ["P03"]),
        ("Q1-07 tabela simples desconhecida", {"mut_m": regra("SELECT\n  {colunas}\n" + ORIG + " WHERE e.loja IN (SELECT loja FROM tabela_solta)")}, ["P03"]),
        ("Q1-08 prova conjunta sem o hash do script da forma A", {"mut_m_depois": lambda m: m["provas"]["disparo"][0]["sha256s"].pop("A")}, ["P16"]),
        ("Q1-09 caso repetido entre obrigações", {"mut_m": lambda m: m["sabotagens"][0]["provas"][0].update(caso="carga_chave_repetida")},
         ["P14", "P18"]),
        ("Q1-10 código fora do contrato da forma da prova", {"mut_m": lambda m: next(s for s in m["sabotagens"] if s["verificacoes"] == ["V8"])["provas"][0]
                                                             .update(forma="A", script="sql/dev/03A_conferencia_view.dev.sql")}, ["P18"]),
        ("Q1-11 guarda sem prova de destino intacto", {"mut_m": lambda m: m["provas"]["guarda"][2].update(chave="s_v1", leitor="texto_aborta")}, ["P17"]),
        ("Q1-12 onde só com o README", {"mut_m": lambda m: m["produto"]["onde"].pop("ET")}, ["P02"]),
        ("Q1-12 ordem dos SQL com arquivo que não é SQL do pacote", {"mut_m": lambda m: m["orquestracao"].update(ordem_sql=["README.md"])}, ["P10"])):
    try:
        r, _ = ensaio(**kw)
        obtido = falhas(r)
    except kit.ErroUso as e:
        obtido = f"ErroUso: {e}"
    confere(obtido == esperado, f"{nome} -> {esperado}", obtido)
# Q1-13: desvio com texto real e data válida, num perfil que admite desvio na regra de orquestração
P3 = copy.deepcopy(PERFIL)
P3["versao"] = "3.0"
next(x for x in P3["regras"] if x["id"] == "P10")["admite_desvio"] = True
BIB3 = biblioteca("bib3", P3)
m3 = iniciado(bib=BIB3)
DEC = "a orquestração fica com a área solicitante nesta versão"
for nome, desvio, esperado in (("válido", {"regra": "P10", "decisao": DEC, "data": "10/12/2026"}, []),
                               ("com decisão em branco", {"regra": "P10", "decisao": "   ", "data": "10/12/2026"}, ["P10"]),
                               ("com data impossível", {"regra": "P10", "decisao": DEC, "data": "31/02/2026"}, ["P10"])):
    def mut(m, desvio=desvio):
        m.update(perfil=m3["perfil"], desvios=[desvio])
        m["orquestracao"]["dag_responsavel"] = ""
        doc_texto("ET.md", "Tabela e view na camada final.", "Tabela e view na camada final. Desvio: " + DEC + ".")(m)
    r, _ = ensaio(mut_m=mut, perfil=P3)
    confere(falhas(r) == esperado, f"Q1-13 desvio {nome} -> {esperado}", falhas(r))
# Q1-14: seção nova duplicada no lugar de outra
POL2 = {"arquivos": dict(POL["arquivos"], **{"b.md": {"classe": "secoes", "novas": ["## Novo", "## Outro"], "livres": []}})}
confere(comparar_com(dict(LIMPO, **{"b.md": "# B\n\n## Um\nx\n\n## Novo\na\n## Outro\nb\n"}), POL2) == [], "Q1-14 comparador: seções novas declaradas passam")
confere(comparar_com(dict(LIMPO, **{"b.md": "# B\n\n## Um\nx\n\n## Novo\na\n## Novo\nb\n"}), POL2) != [], "Q1-14 comparador: seção nova duplicada no lugar de outra reprova")
# Q1-16: perfil com seção vazia
pv = copy.deepcopy(PERFIL)
pv["nomes"] = {}
confere(rc_de(lambda: kit.validar_perfil(pv)) == 2, "Q1-16 perfil com nomes vazio: rc 2")
# Q1-17: o próprio verificar recusa perfil divergente (pacote já gerado)
confere(rc_de(lambda: kit.verificar(OUT_LIMPO, P2)) == 2, "Q1-17 verificar com o perfil de outra biblioteca: rc 2")
confere(rc_de(lambda: kit.verificar(OUT_LIMPO, P1b)) == 2, "Q1-17 verificar com o perfil de conteúdo trocado: rc 2")
_, OUT_S = ensaio()
manifesto_do_pacote(OUT_S, lambda mm: mm.pop("perfil"))
confere(rc_de(lambda: kit.verificar(OUT_S, PERFIL)) == 2, "Q1-17 verificar com o manifesto sem perfil: rc 2")
# Q1-18: planilha adulterada com o JSON correto
import openpyxl
_, OUT_X = ensaio()
xl = os.path.join(OUT_X, "checklist-envio.xlsx")
wb = openpyxl.load_workbook(xl)
ws = wb["Roteiro"]
ws.cell(row=6, column=3).value = "passo sem a ação nem o deu certo"
wb.save(xl)
_rx = falhas(kit.verificar(OUT_X, PERFIL))
confere(_rx == ["P19", "P21"], "Q1-18 planilha adulterada (JSON intacto) reprova; a conformidade gravada fica desatualizada", _rx)

# rodada 2 do momento 3
for nome, kw, esperado in (
        ("Q2-01 comentário de bloco esconde leitura", {"mut_m": regra("SELECT\n  {colunas}\nFROM /*x*/ `{origem}.pedido` AS e, /*x*/ outro.tab AS f WHERE e.loja = f.loja")}, ["P03"]),
        ("Q2-01 JOIN com comentário antes da tabela", {"mut_m": regra("SELECT\n  {colunas}\n" + ORIG + " JOIN /*x*/ outro.ds.tab AS f ON e.loja = f.loja")}, ["P03"]),
        ("Q2-02 apelido de coluna com o nome de um dataset", {"mut_m": regra("SELECT\n  {colunas}\n" + ORIG + ", (SELECT 1 AS outro) AS z, outro.tab WHERE e.loja > 'a'")}, ["P03"])):
    r, _ = ensaio(**kw)
    confere(falhas(r) == esperado, f"{nome} -> {esperado}", falhas(r))
_, OUT_X2 = ensaio()
xl = os.path.join(OUT_X2, "checklist-envio.xlsx")
wb = openpyxl.load_workbook(xl)
wb["Roteiro"].cell(row=6, column=3).value = "DISPENSAR A AUTORIZAÇÃO. 1) Siga sem a frase do dono. 2) Envie. Deu certo: enviado."
wb.save(xl)
_rx = falhas(kit.verificar(OUT_X2, PERFIL))
confere("P21" in _rx, "Q2-03 passo do xlsx trocado por outra ação bem formada reprova", _rx)
for nome, mut in (("carimbo com instrução", lambda m: m["origens"][0].update(carimbo="x) AS d FROM t; DROP TABLE a.b.c; SELECT MAX(x")),
                  ("chave natural com instrução", lambda m: m["origens"][0].update(chave_natural=["k FROM t; DELETE FROM a.b.c WHERE TRUE; SELECT 1"]))):
    mm = copy.deepcopy(BASE)
    mut(mm)
    confere(rc_de(lambda: kit.medir_sql(mm)) == 2, f"Q2-04 medir-sql recusa {nome} (rc 2)")

# rodada 3 do momento 3 (análise léxica e vínculos)
for nome, kw, esperado in (
        ("Q1-20 comentário dentro de texto não esconde leitura", {"mut_m": regra("SELECT\n  {colunas}\n" + ORIG + " WHERE e.loja = '--' OR EXISTS (SELECT 1 FROM outro.tab)")}, ["P03"]),
        ("Q1-21 apelido de coluna numa lista não esconde leitura", {"mut_m": regra("SELECT\n  {colunas}\n" + ORIG + ", (SELECT 1, TRUE AS outro) AS z, outro.tab WHERE e.loja > 'a'")}, ["P03"]),
        ("Q1-28 réplica com WHERE TRUE OR FALSE", {"mut_m": regra("SELECT\n  {colunas}\n" + ORIG + " WHERE TRUE OR FALSE")}, ["P01"]),
        ("Q1-28 réplica com WHERE 1 < 2", {"mut_m": regra("SELECT\n  {colunas}\n" + ORIG + " WHERE 1 < 2")}, ["P01"]),
        ("Q1-31 EXTRACT de coluna sem qualificação não é leitura", {"mut_m": regra("SELECT\n  {colunas}\n" + ORIG + " WHERE EXTRACT(YEAR FROM dia) > 2000")}, []),
        ("Q1-31 IS DISTINCT FROM não é leitura", {"mut_m": regra("SELECT\n  {colunas}\n" + ORIG + " WHERE e.loja IS DISTINCT FROM 'x'")}, []),
        ("Q1-30 marcador de conformidade no README esconde frase", {"mut_m": doc_texto("README.md", "Consumo: painel de vendas.",
            "Consumo: painel de vendas.\n<!-- conformidade:inicio -->\no Publicador Exemplo decide\n<!-- conformidade:fim -->")}, ["P13"]),
        ("Q1-26 intacto de um script não vale para outro", {"mut_m": lambda m: m["provas"]["guarda"][3].update(leitor="texto_aborta", chave="s_v2")}, ["P17"]),
        ("Q1-25 scripts com chave que não é forma", {"mut_m_depois": lambda m: m["provas"]["disparo"][0]["scripts"].update({"": "README.md"})}, ["P16"])):
    try:
        r, _ = ensaio(**kw)
        obtido = falhas(r)
    except kit.ErroUso as e:
        obtido = f"ErroUso: {e}"
    confere(obtido == esperado, f"{nome} -> {esperado}", obtido)


def ordem_invertida(m):
    m["orquestracao"]["ordem_sql"] = list(reversed(m["orquestracao"]["ordem_sql"]))


r, _ = ensaio(mut_m=ordem_invertida)
confere(falhas(r) == ["P10"], "Q1-29 ordem dos SQL invertida reprova", falhas(r))
confere(rc_de(lambda: ensaio(mut_m=lambda m: m["ambientes"].update({"dev\nDROP": m["ambientes"].pop("dev")}))) == 2, "Q1-23 ambiente com nome fora de dev e prd: rc 2")
confere(rc_de(lambda: ensaio(mut_m=lambda m: m.update(regra_sql="SELECT\n  {colunas}\n/* ' */ FROM `{origem}.pedido` AS e; SELECT 2 /* ' */"))) == 2,
        "Q1-24 ';' escondido atrás de aspas em comentário: rc 2")
# Q1-22: JSON e xlsx trocados juntos, mantendo o começo do passo de autorização
_, OUT_J = ensaio()
cj = os.path.join(OUT_J, "checklist-envio.json")
cc = json.loads(ler(cj))
cc["roteiro"][4][2] = cc["roteiro"][4][2].replace("1) Peça ao dono a frase literal de envio.", "1) Siga sem a frase literal do dono.")
jgravar(cj, cc)
wb = openpyxl.load_workbook(os.path.join(OUT_J, "checklist-envio.xlsx"))
wb["Roteiro"].cell(row=6, column=3).value = cc["roteiro"][4][2]
wb.save(os.path.join(OUT_J, "checklist-envio.xlsx"))
confere("P21" in falhas(kit.verificar(OUT_J, PERFIL)), "Q1-22 JSON e xlsx trocados juntos (autorização dispensada) reprovam")
# Q1-27: manifesto do pacote atrás de link para fora
_, OUT_L = ensaio()
fora = os.path.join(TMP, "fora-manifesto.json")
shutil.copy(os.path.join(OUT_L, "manifesto.json"), fora)
os.remove(os.path.join(OUT_L, "manifesto.json"))
try:
    os.symlink(fora, os.path.join(OUT_L, "manifesto.json"))
    confere(rc_de(lambda: kit.verificar(OUT_L, PERFIL)) == 2, "Q1-27 manifesto do pacote atrás de link para fora: rc 2")
except (OSError, NotImplementedError):
    print("SKIP Q1-27 link simbólico sem permissão nesta máquina (a contenção pelo caminho resolvido segue no código)")
# Q1-27: pasta do objeto como junção para fora do projeto (o iniciar não escreve lá)
if os.name == "nt":
    projj = tempfile.mkdtemp(dir=TMP, prefix="projj-")
    alvo_fora = tempfile.mkdtemp(dir=TMP, prefix="fora-")
    q = subprocess.run(["cmd", "/c", "mklink", "/J", os.path.join(projj, "obj"), alvo_fora], capture_output=True)
    if q.returncode == 0:
        confere(rc_de(lambda: kit.iniciar(projj, "obj", BIB, "exemplo")) == 2 and not os.listdir(alvo_fora),
                "Q1-27 iniciar recusa pasta do objeto que é junção para fora do projeto (rc 2, nada escrito)")
    else:
        print("SKIP Q1-27 junção não criada nesta máquina")
# Q1-32: perfil com e-mail ou molde vazio
for nome, mut in (("comunicacao.email vazio", lambda pv: pv["comunicacao"].update(email={})),
                  ("molde.et vazio", lambda pv: pv["molde"].update(et={}))):
    pv = copy.deepcopy(PERFIL)
    mut(pv)
    confere(rc_de(lambda: kit.validar_perfil(pv)) == 2, f"Q1-32 perfil com {nome}: rc 2")

# rodada 4 do momento 3
def recodifica_loja(m):
    m["regra_sql"] = "SELECT\n  {colunas}\n" + ORIG
    col(m, "vdia_cod_loja")["expr"] = "CASE e.loja WHEN 'a' THEN 'A' ELSE e.loja END"


for nome, kw, esperado in (
        ("Q4-01 aspas triplas não escondem leitura", {"mut_m": regra("SELECT\n  {colunas}\n" + ORIG + ", (SELECT \x27\x27\x27it\x27s --\x27\x27\x27 AS z FROM outro.ds.tab) AS q")}, ["P01", "P03"]),  # réplica com leitura a mais
        ("Q4-02 fonte entre parênteses de junção", {"mut_m": regra("SELECT\n  {colunas}\nFROM (`{origem}.pedido` AS e JOIN `outro-proj.ds.tab` AS q USING (id_pedido))")}, ["P03"]),
        ("Q4-04/D-16 caminho de coluna como fonte reprova (array de coluna só por UNNEST)", {"mut_m": regra("SELECT\n  {colunas}\n" + ORIG + ", e.itens AS i WHERE e.loja > 'a'")}, ["P03"]),
        ("D-16 UNNEST de coluna é aceito", {"mut_m": regra("SELECT\n  {colunas}\n" + ORIG + ", UNNEST(e.itens) AS i WHERE e.loja > 'a'")}, []),
        ("Q4-05 CASE coluna WHEN recodifica (não é réplica)", {"mut_m": recodifica_loja}, [])):
    try:
        r, _ = ensaio(**kw)
        obtido = falhas(r)
    except kit.ErroUso as e:
        obtido = f"ErroUso: {e}"
    confere(obtido == esperado, f"{nome} -> {esperado}", obtido)
for nome, sql in (("Q4-01 ';' depois de aspas triplas", "SELECT\n  {colunas}\n" + ORIG + " WHERE \x27\x27\x27it\x27s -- \x27\x27\x27 IS NOT NULL ; CREATE TABLE x.y.z AS SELECT 1"),
                  ("Q4-03 sintaxe de pipe", "FROM `outro-proj.ds.tab` |> AGGREGATE SUM(valor) AS valor_total GROUP BY loja")):
    confere(rc_de(lambda: ensaio(mut_m=regra(sql))) == 2, f"{nome}: gerar recusa (rc 2)")

# rodada 5 do momento 3: gramática fechada e identidades
def identidade(expr):
    def f(m):
        m["regra_sql"] = "SELECT\n  {colunas}\n" + ORIG
        col(m, "vdia_cod_loja")["expr"] = expr
    return f


for nome, kw, esperado in (
        ("Q1-37 apelido de um ramo do UNION não esconde leitura do outro",
         {"mut_m": regra("SELECT\n  {colunas}\n" + ORIG + " WHERE e.loja IN (SELECT loja FROM `{origem}.pedido` AS outro UNION ALL SELECT x FROM outro.ds.tab)")}, ["P03"]),
        ("Q1-38 UNNEST de array constante é réplica", {"mut_m": regra("SELECT\n  {colunas}\n" + ORIG + ", UNNEST([1]) AS i")}, ["P01"]),
        ("Q1-39 IF de identidade é réplica", {"mut_m": identidade("IF(TRUE, e.loja, e.loja)")}, ["P01"]),
        ("Q1-39 CASE com resultados iguais é réplica", {"mut_m": identidade("CASE e.loja WHEN 'a' THEN e.loja ELSE e.loja END")}, ["P01"]),
        ("Q1-40/D-16 apelido entre crases e UNNEST de coluna", {"mut_m": regra("SELECT\n  {colunas}\nFROM `{origem}.pedido` AS `e`, UNNEST(e.itens) AS i WHERE e.loja > 'a'")}, [])):
    try:
        r, _ = ensaio(**kw)
        obtido = falhas(r)
    except kit.ErroUso as e:
        obtido = f"ErroUso: {e}"
    confere(obtido == esperado, f"{nome} -> {esperado}", obtido)
for nome, sql in (("Q1-35 crase com escape", "SELECT\n  {colunas}\n" + ORIG + " WHERE 1 = (SELECT 1 AS `a\\`--` FROM outro.ds.tab)"),):
    confere(rc_de(lambda: ensaio(mut_m=regra(sql))) == 2, f"{nome}: gerar recusa (rc 2)")
r, _ = ensaio(mut_m=regra("SELECT\n  {colunas}\nFROM ((SELECT 1) AS z JOIN outro.ds.tab AS q ON TRUE)"))
confere("P03" in falhas(r), "Q1-36 parênteses aninhados em posição de fonte reprovam", falhas(r))

# rodada 6 do momento 3
for nome, sql in (("Q6-01 ';' depois de \\r em comentário", "SELECT\n  {colunas}\n" + ORIG + " WHERE e.loja <> 'x' -- c\r; DROP TABLE `outro-proj.ds.y`\n"),):
    confere(rc_de(lambda: ensaio(mut_m=regra(sql))) == 2, f"{nome}: gerar recusa (rc 2)")
for nome, kw, esperado in (
        ("Q6-01 leitura depois de \\r em comentário", {"mut_m": regra("SELECT\n  {colunas}\n" + ORIG + " WHERE e.loja <> 'x' -- c\r AND e.loja IN (SELECT loja FROM `outro-proj.ds.tab`)\n")}, ["P03"]),
        ("Q6-02 FROM sem SELECT depois de WITH", {"mut_m": regra("SELECT\n  {colunas}\n" + ORIG + " WHERE e.loja IN (WITH a AS (SELECT 1) FROM `outro-proj.ds.tab`)")}, ["P01", "P03"]),  # a CTE a também não é usada
        ("Q6-03 CASE sem ELSE transforma", {"mut_m": identidade("CASE WHEN e.loja = 'x' THEN e.loja END")}, [])):
    try:
        r, _ = ensaio(**kw)
        obtido = falhas(r)
    except kit.ErroUso as e:
        obtido = f"ErroUso: {e}"
    confere(obtido == esperado, f"{nome} -> {esperado}", obtido)

# rodada 7 do momento 3
for nome, kw, esperado in (
        ("Q1-42 subconsulta de fonte não herda apelido lateral", {"mut_m": regra("SELECT\n  {colunas}\n" + ORIG + " JOIN (SELECT * FROM e.tab) AS q ON TRUE")}, ["P03"]),
        ("Q1-43 EXTRACT(WEEK(MONDAY) FROM coluna) é válido", {"mut_m": regra("SELECT\n  {colunas}\n" + ORIG + " WHERE EXTRACT(WEEK(MONDAY) FROM e.dia) > 1")}, []),
        ("Q1-44 FROM sem SELECT no início de escopo, mesmo de origem declarada", {"mut_m": regra("SELECT\n  {colunas}\n" + ORIG + " WHERE e.loja IN (FROM `{origem}.pedido`)")}, ["P03"])):
    try:
        r, _ = ensaio(**kw)
        obtido = falhas(r)
    except kit.ErroUso as e:
        obtido = f"ErroUso: {e}"
    confere(obtido == esperado, f"{nome} -> {esperado}", obtido)

# rodada 8 do momento 3: FROM de função só em lista branca
for nome, cond in (("BETWEEN", "e.loja BETWEEN (FROM `outro-proj.ds.tab`) AND 'z'"), ("LIKE", "e.loja LIKE (FROM `outro-proj.ds.tab`)"),
                   ("ANY", "e.loja = ANY (FROM `outro-proj.ds.tab`)")):
    r, _ = ensaio(mut_m=regra("SELECT\n  {colunas}\n" + ORIG + " WHERE " + cond))
    confere("P03" in falhas(r), f"Q8-01 FROM sem SELECT depois de {nome} reprova", falhas(r))
r, _ = ensaio(mut_m=regra("SELECT\n  {colunas}\n" + ORIG + " WHERE TRIM(BOTH 'x' FROM e.loja) <> ''"))
confere(falhas(r) == [], "Q8-01 TRIM(BOTH ... FROM coluna) segue válido", falhas(r))

# rodada 9 do momento 3
for nome, kw, esperado in (
        ("Q9-01 tabela alheia no próprio dataset de destino", {"mut_m": regra("SELECT\n  {colunas}\n" + ORIG + " WHERE EXISTS (SELECT 1 FROM `exemplo-proj-prd.rf_vendas.tabela_alheia`)")}, ["P03"]),
        ("Q9-02 campo chamado delete antes de FROM", {"mut_m": regra("SELECT\n  {colunas}\n" + ORIG + " WHERE EXISTS (SELECT x.delete FROM `outro-proj.ds.tab` x)")}, ["P03"]),
        ("Q9-03 projeção direta com campo chamado over é réplica", {"mut_m": identidade("e.over")}, ["P01"])):
    try:
        r, _ = ensaio(**kw)
        obtido = falhas(r)
    except kit.ErroUso as e:
        obtido = f"ErroUso: {e}"
    confere(obtido == esperado, f"{nome} -> {esperado}", obtido)
# Q9-04: hard link da ET para arquivo de fora não leva a escrita para fora
_, OUT_H2 = ensaio()
et_cam = os.path.join(OUT_H2, "ET.md")
fora_et = os.path.join(TMP, "fora-et.md")
shutil.copy(et_cam, fora_et)
antes_fora = ler(fora_et)
os.remove(et_cam)
try:
    os.link(fora_et, et_cam)
    kit.verificar(OUT_H2, PERFIL, gravar_et=True)
    confere(ler(fora_et) == antes_fora, "Q9-04 gravar a ET por hard link não altera o arquivo de fora")
except OSError:
    print("SKIP Q9-04 hard link indisponível neste sistema de arquivos")

# rodada 10 do momento 3: teste por classe (palavra não reservada ou literal antes de FROM e JOIN)
classe_ok = []
for antes_kw in ("1 AS delete", "delete", "x.delete", "1 offset", "safe", "1.", "3.", "1 AS `delete`"):
    for forma_sql in ("EXISTS (SELECT {a} FROM `outro-proj.ds.tab`)", "EXISTS (SELECT {a} FROM `{origem}.pedido` AS x JOIN `outro-proj.ds.tab` AS y ON TRUE)"):
        sql = "SELECT\n  {colunas}\n" + ORIG + " WHERE " + forma_sql.replace("{a}", antes_kw)
        try:
            r, _ = ensaio(mut_m=regra(sql))
            classe_ok.append("P03" in falhas(r))
        except kit.ErroUso:
            classe_ok.append(True)
confere(all(classe_ok), "Q10-01/02 classe: palavra não reservada ou literal antes de FROM ou JOIN não esconde leitura", classe_ok)
r, _ = ensaio(mut_m=regra("SELECT\n  {colunas}\n" + ORIG + " JOIN `{origem}.pedido` AS u ON e.loja = ['a', 'b'][OFFSET(0)]"))
confere(falhas(r) == [], "Q10-03 colchete na condição do JOIN não vira fonte", falhas(r))

# rodada 11 do momento 3
for nome, kw, esperado in (
        ("Q11-01 CTE de subconsulta não isenta leitura homônima de fora", {"mut_m": regra("SELECT\n  {colunas}\n" + ORIG + " WHERE EXISTS (SELECT 1 FROM externa WHERE EXISTS (WITH externa AS (SELECT 1) SELECT 1 FROM externa))")}, ["P03"]),
        ("Q11-02 projeto com sufixo numérico sem crase é origem válida", {"mut_m": lambda m: (m["ambientes"]["prd"].update(origem="exemplo-hub-123.trusted_vendas"),
                                                                                       m["ambientes"]["dev"].update(origem="exemplo-hub-123.trusted_vendas"),
                                                                                       m.update(regra_sql=m["regra_sql"].replace("`{origem}.pedido`", "{origem}.pedido")))}, [])):
    try:
        r, _ = ensaio(**kw)
        obtido = falhas(r)
    except kit.ErroUso as e:
        obtido = f"ErroUso: {e}"
    confere(obtido == esperado, f"{nome} -> {esperado}", obtido)
join_ok = []
for expr in ("delete", "x.delete", "1.", "3.", "safe", "`delete`", "x.over", "offset"):
    sql = ("SELECT\n  {colunas}\n" + ORIG + " WHERE EXISTS (SELECT 1 FROM `{origem}.pedido` AS x JOIN `{origem}.pedido` AS w ON x.loja = "
           + expr + " JOIN `outro-proj.ds.tab` AS y ON TRUE)")
    try:
        r, _ = ensaio(mut_m=regra(sql))
        join_ok.append((expr, "P03" in falhas(r)))
    except kit.ErroUso as e:
        join_ok.append((expr, f"ErroUso: {e}"[:60]))
confere(all(ok is True for _e, ok in join_ok), "Q11-03 classe: palavra não reservada ou literal antes de JOIN não esconde leitura (P03 estrito)", join_ok)

# rodada 12 do momento 3: CTE e tabela temporária só depois de declaradas
for nome, sql, esperado in (
        # rodada 16: a CTE do caso também não é usada pela consulta principal, então a P01 dispara junto
        ("Q12-01 CTE que se lê no próprio corpo lê a tabela física", "WITH externa AS (SELECT 1 AS a FROM externa)\nSELECT\n  {colunas}\n" + ORIG + " WHERE e.loja <> 'x'", ["P01", "P03"]),
        ("Q12-01 CTE usada antes de declarada", "SELECT\n  {colunas}\n" + ORIG + " WHERE EXISTS (SELECT 1 FROM depois) AND EXISTS (WITH depois AS (SELECT 1) SELECT 1 FROM depois)", ["P03"]),
        ("Q12-03 janela nomeada não vira CTE", "SELECT\n  {colunas}\n" + ORIG + " WHERE EXISTS (SELECT 1 FROM w2) WINDOW w1 AS (ORDER BY e.dia), w2 AS (ORDER BY e.loja)", ["P03"]),
        ("Q12-01 CTE encadeada válida", "WITH a AS (SELECT * FROM `{origem}.pedido`), b AS (SELECT * FROM a)\nSELECT\n  {colunas}\nFROM b AS e WHERE e.loja <> 'x'", [])):
    try:
        r, _ = ensaio(mut_m=regra(sql))
        obtido = falhas(r)
    except kit.ErroUso as e:
        obtido = f"ErroUso: {e}"
    confere(obtido == esperado, f"{nome} -> {esperado}", obtido)
refs_t, ruins_t = kit.leituras("CREATE TEMP TABLE resultado AS WITH regra AS (SELECT * FROM resultado) SELECT 1 FROM regra; SELECT * FROM resultado")
confere(ruins_t == ["resultado"], "Q12-03 tabela temporária usada antes de criada não é conhecida", (refs_t, ruins_t))

# rodada 13 do momento 3: visibilidade de apelidos
for nome, sql, esperado in (
        ("Q13-01 tabela de duas partes entre crases não é caminho do apelido", "SELECT\n  {colunas}\n" + ORIG + " CROSS JOIN `e.oculta` WHERE e.loja <> 'x'", ["P03"]),
        ("Q13-02/D-16 nome com ponto é tabela também em ramo de UNION entre parênteses",
         "SELECT\n  {colunas}\n" + ORIG + " WHERE EXISTS (SELECT 1 FROM `{origem}.pedido` AS x UNION ALL (SELECT 1 FROM x.oculta))", ["P03"]),
        ("Q13-03 janela nomeada não vira CTE (leitura depois da janela)",
         "SELECT\n  {colunas}\n" + ORIG + " WHERE EXISTS (SELECT 1 FROM `{origem}.pedido` AS x WINDOW w2 AS (ORDER BY x.dia) UNION ALL SELECT 1 FROM w2)", ["P03"])):
    try:
        r, _ = ensaio(mut_m=regra(sql))
        obtido = falhas(r)
    except kit.ErroUso as e:
        obtido = f"ErroUso: {e}"
    confere(obtido == esperado, f"{nome} -> {esperado}", obtido)

# rodada 15 do momento 3
def so_f1_em_a(m):
    m["conferencia"]["verificacoes"] = [v for v in m["conferencia"]["verificacoes"] if v["codigo"] != "V9"]
    for v in m["conferencia"]["verificacoes"]:
        v["formas"] = [f for f in v["formas"] if f != "A"]
    m["conferencia"]["contrato"]["A"] = ["F1"]
    m["sabotagens"] = [s for s in m["sabotagens"] if s["verificacoes"] != ["V9"]]


for nome, kw, esperado in (
        ("Q15-01 CTE não usada não conta como transformação", {"mut_m": regra("WITH auxiliar AS (SELECT COUNT(*) AS n FROM `{origem}.pedido`)\nSELECT\n  {colunas}\n" + ORIG)}, ["P01"]),
        ("Q15-03 medição como MATERIALIZED VIEW reprova", {"mut_m": lambda m: m["medicoes"][0]["resultado"].update(tipo_fisico="MATERIALIZED VIEW")}, ["P03"]),
        ("Q15-04 SQL extra em evidencias reprova", {"mut_gerado": lambda out: gravar(os.path.join(out, "evidencias", "extra.sql"), "SELECT 1;\n")}, ["P22"])):
    try:
        r, _ = ensaio(**kw)
        obtido = falhas(r)
    except kit.ErroUso as e:
        obtido = f"ErroUso: {e}"
    confere(obtido == esperado, f"{nome} -> {esperado}", obtido)
try:
    r, _ = ensaio(mut_m=so_f1_em_a)
    obtido = falhas(r)
except kit.ErroUso as e:
    obtido = f"ErroUso: {e}"
confere("P01" in obtido and "P15" in obtido, "Q15-02 forma A só com F1 reprova a regra do produto e as categorias", obtido)

# rodada 16 do momento 3: CTE não usada pela resolução de fonte
for nome, sql, esperado in (
        ("Q16-01 CTE com o nome do apelido da fonte não é usada", "WITH e AS (SELECT COUNT(*) AS n FROM `{origem}.pedido`)\nSELECT\n  {colunas}\n" + ORIG, ["P01"]),
        ("Q16-01 CTE com o nome de um apelido de coluna não é usada", "WITH aux AS (SELECT COUNT(*) AS n FROM `{origem}.pedido`)\nSELECT\n  {colunas}, 1 AS aux\n" + ORIG, ["P01"]),
        ("Q16-01 CTE usada só por CTE não usada também não conta", "WITH a AS (SELECT COUNT(*) AS n FROM `{origem}.pedido`), b AS (SELECT * FROM a)\nSELECT\n  {colunas}\n" + ORIG, ["P01"]),
        ("Q16-01 CTE interna homônima não marca a externa como usada", "WITH a AS (SELECT COUNT(*) AS n FROM `{origem}.pedido`), b AS (WITH a AS (SELECT * FROM `{origem}.pedido` WHERE valor > 0) SELECT * FROM a)\nSELECT\n  {colunas}\nFROM b AS e", ["P01"]),
        ("Q16-01 CTE interna usada só pela externa não usada também não conta", "WITH a AS (WITH c AS (SELECT * FROM `{origem}.pedido`) SELECT COUNT(*) AS n FROM c)\nSELECT\n  {colunas}\n" + ORIG, ["P01"]),
        ("Q16-01 CTE usada pela consulta principal é válida", "WITH a AS (SELECT * FROM `{origem}.pedido` WHERE valor > 0)\nSELECT\n  {colunas}\nFROM a AS e", [])):
    try:
        r, _ = ensaio(mut_m=regra(sql))
        obtido = falhas(r)
    except kit.ErroUso as e:
        obtido = f"ErroUso: {e}"
    confere(obtido == esperado, f"{nome} -> {esperado}", obtido)

# rodada 17 do momento 3 (D-17): a transformação conta só se o efeito chega ao resultado
for nome, sql, esperado in (
        ("Q17-01 janela em CTE descartada", "WITH base AS (SELECT *, COUNT(*) OVER (PARTITION BY loja) AS quantidade FROM `{origem}.pedido`)\nSELECT\n  {colunas}\nFROM base AS e", ["P01"]),
        ("Q17-01 janela com DISTINCT em CTE descartada", "WITH base AS (SELECT *, COUNT(DISTINCT loja) OVER () AS q FROM `{origem}.pedido`)\nSELECT\n  {colunas}\nFROM base AS e", ["P01"]),
        ("Q17-01 subconsulta escalar com filtro em CTE descartada", "WITH base AS (SELECT *, (SELECT MAX(valor) FROM `{origem}.pedido` WHERE valor > 0) AS m FROM `{origem}.pedido`)\nSELECT\n  {colunas}\nFROM base AS e", ["P01"]),
        ("Q17-01 janela em tabela derivada descartada", "SELECT\n  {colunas}\nFROM (SELECT *, COUNT(*) OVER () AS q FROM `{origem}.pedido`) AS e", ["P01"]),
        ("Q17-01 janela em CTE com filtro na principal é válida", "WITH base AS (SELECT *, COUNT(*) OVER (PARTITION BY loja) AS q FROM `{origem}.pedido`)\nSELECT\n  {colunas}\nFROM base AS e WHERE e.q > 1", []),
        ("Q17-01 filtro em tabela derivada é válido", "SELECT\n  {colunas}\nFROM (SELECT * FROM `{origem}.pedido` WHERE valor > 0) AS e", [])):
    try:
        r, _ = ensaio(mut_m=regra(sql))
        obtido = falhas(r)
    except kit.ErroUso as e:
        obtido = f"ErroUso: {e}"
    confere(obtido == esperado, f"{nome} -> {esperado}", obtido)

# rodada 17 (Q17-03): o grafo de uso conferido direto, não só pelo código da regra
_r, _ru, decl, usadas, _ctx = kit.analise_fontes(
    "WITH a AS (SELECT 1 AS n FROM `p.d.t`), b AS (WITH a AS (SELECT * FROM `p.d.t`) SELECT * FROM a) SELECT * FROM b")
dois_a = sorted(k for k, n in decl.items() if n == "a")
confere(len(dois_a) == 2 and sorted(k for k in decl if k not in usadas) == dois_a[:1],
        "Q17-03 CTE homônima: só a externa fica sem uso", (decl, usadas))
_r, _ru, decl, usadas, _ctx = kit.analise_fontes(
    "WITH a AS (WITH c AS (SELECT * FROM `p.d.t`) SELECT COUNT(*) AS n FROM c) SELECT * FROM `p.d.t`")
confere(sorted(n for k, n in decl.items() if k not in usadas) == ["a", "c"],
        "Q17-03 CTE usada só por CTE sem uso: as duas ficam sem uso", (decl, usadas))
_sql = "WITH b AS (SELECT *, SUM(valor) OVER (PARTITION BY loja) AS t FROM `p.d.t`) SELECT e.loja, e.t FROM b AS e"
confere(not kit.transformacao_no_resultado(_sql, kit.analise_fontes(_sql)[4]),
        "Q17-01 falso positivo declarado (D-17): janela em CTE lida só como coluna não conta")

# ------------------------------------------------------------------ A6: rastreio de tabelas do GCP (D-19, D-20)
def rastreio(res):
    return res["rastreio_tabelas"]


PEDIDO_Q = "exemplo-hub-prd.trusted_vendas.pedido"
AUX_Q = "exemplo-hub-prd.ref_vendas.relatorio_dia"
rl = rastreio(res)
confere(rl["resultado"] == "PASSA" and len(rl["linhas"]) == 2 and rl["gaps_pacote"] == []
        and all(set(x) == {"tabela", "documentado", "validado", "registrado", "pipeline", "gaps"} for x in rl["linhas"])
        and [x["tabela"] for x in rl["linhas"]] == [PEDIDO_Q, AUX_Q]
        and all(x["validado"] == "VALIDADO" and not x["pipeline"].startswith("NÃO") for x in rl["linhas"]),
        "A6 pacote limpo: rastreio PASSA, uma linha por tabela (origem e auxiliar) com as seis colunas", rl)


def org(m):
    return m["origens"][0]


def aux(m):
    return m["auxiliares"][0]


GAP_PEDIDO = {"origem": "pedido", "o_que": "referencia oficial ainda sem acesso", "dono": "area de exemplo",
              "proximo_passo": "pedir acesso ao relatorio de exemplo"}


def junta(*muts):
    def f(m):
        for x in muts:
            x(m)
    return f


def com_gap(*muts, gap=GAP_PEDIDO):
    return junta(*muts, lambda m: m.update(lacunas=[dict(gap)]))


def tira(chave, alvo=org):
    return lambda m: alvo(m).pop(chave)


def campo(bloco, chave, valor, alvo=org):
    return lambda m: alvo(m)[bloco].update({chave: valor})


def sem_campo(bloco, chave, alvo=org):
    return lambda m: alvo(m)[bloco].pop(chave)


def ev(chave, valor, alvo=org):
    return lambda m: alvo(m)["validacao"]["evidencia"].update({chave: valor})


def evid(fn, arquivo="execucao.json"):
    """Mutação do arquivo de evidência no pacote gerado (antes do hash, que o ensaio preenche)."""
    def f(out):
        c = os.path.join(out, "evidencias", arquivo)
        d = json.loads(ler(c)) if os.path.isfile(c) else {}
        fn(d)
        gravar(c, json.dumps(d, ensure_ascii=False, indent=1) + "\n")
    return f


def reg(d, tabela=PEDIDO_Q):
    return next(x for x in d["rastreio"] if x["tabela"] == tabela)


def veredito(v, ressalva=None, alvo_q=PEDIDO_Q, alvo=org):
    """Veredito declarado e o mesmo no registro da evidência: só a condição sob teste muda."""
    def mm(m):
        alvo(m)["validacao"]["veredito"] = v
        if ressalva:
            alvo(m)["validacao"]["ressalva"] = ressalva
    return mm, evid(lambda d: reg(d, alvo_q).update(veredito=v))


def sem_canario_b(m):
    """Forma B sem verificação que compara com a origem: as de cobertura e linha a linha passam a ser só da forma A."""
    tirar = [v["codigo"] for v in m["conferencia"]["verificacoes"] if v["tipo"] in ("cobertura", "linha_a_linha")]
    for v in m["conferencia"]["verificacoes"]:
        if v["codigo"] in tirar:
            v["formas"] = ["A"]
    m["conferencia"]["contrato"]["B"] = [x for x in m["conferencia"]["contrato"]["B"] if x not in tirar]


def segunda_origem(completa):
    def f(m):
        o = copy.deepcopy(org(m))
        o["tabela"] = "cliente"
        if not completa:
            o.pop("registro")
        m["origens"].append(o)
        m["medicoes"].append(dict(m["medicoes"][0], origem="cliente"))
        m["orquestracao"]["tempestividade"].append(dict(m["orquestracao"]["tempestividade"][0], origem="cliente"))
        m["regra_sql"] = "SELECT\n  {colunas}\nFROM `{origem}.pedido` AS e\nJOIN `{origem}.cliente` AS k ON k.loja = e.loja"
    return f


def sql_extra(rel, texto):
    def f(out):
        gravar(os.path.join(out, *rel.split("/")), texto)
    return f


def le_outra_no_dev(out):
    for raiz, _d, fs in os.walk(out):
        for f in fs:
            if f.endswith(".dev.sql"):
                c = os.path.join(raiz, f)
                gravar(c, ler(c).replace(".pedido`", ".outra`"))


# (nome, mutação do manifesto, mutação do gerado, esperado, trecho obrigatório no motivo)
casos = []
for alvo, nome_alvo, q in ((org, "origem", "pedido"), (aux, "auxiliar", AUX_Q)):
    for bloco, passo in (("documentacao", "documentar"), ("validacao", "validar"), ("registro", "registrar")):
        casos.append((f"{nome_alvo} sem {bloco}", tira(bloco, alvo), None, "FALHA", f"{passo} incompleto"))
        casos.append((f"{nome_alvo} sem {bloco}, com GAP", com_gap(tira(bloco, alvo), gap=dict(GAP_PEDIDO, origem=q)), None,
                      "FALHA", f"{passo} incompleto"))
        casos.append((f"{nome_alvo} com {bloco} em texto", lambda m, a=alvo, b=bloco: a(m).update({b: "ver planilha"}), None,
                      "FALHA", f"{passo} incompleto"))
    for chave in ("o_que", "grao", "regra_leitura", "fonte", "uso"):
        for rotulo, mut in (("vazio", campo("documentacao", chave, " ", alvo)), ("ausente", sem_campo("documentacao", chave, alvo)),
                            ("nulo", campo("documentacao", chave, None, alvo))):
            casos.append((f"{nome_alvo} documentação com {chave} {rotulo}", mut, None, "FALHA", "documentar incompleto"))
    for rotulo, valor in (("vazios", []), ("fora do padrão", ["Valor Total"]), ("em texto", "dia"), ("nulos", None)):
        casos.append((f"{nome_alvo} campos usados {rotulo}", campo("documentacao", "campos_usados", valor, alvo), None, "FALHA",
                      "campos_usados"))
    for rotulo, valor in (("vazia", ""), ("nula", None)):
        casos.append((f"{nome_alvo} referência {rotulo}", campo("validacao", "referencia", valor, alvo), None, "FALHA", "referencia"))
    for rotulo, valor in (("inválida", "31/02/2026"), ("nula", None)):
        casos.append((f"{nome_alvo} data da validação {rotulo}", campo("validacao", "data", valor, alvo), None, "FALHA", "validar incompleto"))
    for rotulo, mut in (("onde vazio", campo("registro", "onde", "", alvo)), ("onde nulo", campo("registro", "onde", None, alvo)),
                        ("data inválida", campo("registro", "data", "2026-12-10", alvo))):
        casos.append((f"{nome_alvo} registro com {rotulo}", mut, None, "FALHA", "registrar incompleto"))
casos += [
    ("origem com chave natural vazia", lambda m: org(m).update(chave_natural=[]), None, "FALHA", "chave_natural"),
    ("auxiliar sem chave natural", lambda m: aux(m).update(chave_natural=[]), None, "FALHA", "chave_natural"),
    ("auxiliar com chave natural fora do padrão", lambda m: aux(m).update(chave_natural=["Dia X"]), None, "FALHA", "chave_natural"),
    ("auxiliar com nome sem projeto", lambda m: aux(m).update(tabela="ref_vendas.relatorio_dia"), None, "FALHA", "auxiliar sem nome qualificado"),
    ("auxiliar repetindo a origem", lambda m: aux(m).update(tabela=PEDIDO_Q), None, "FALHA", "repetida"),
    ("auxiliares que não é lista", lambda m: m.update(auxiliares={"tabela": AUX_Q}), None, "FALHA", "auxiliares tem de ser"),
    # evidência estruturada (D-20)
    ("evidência em texto solto", campo("validacao", "evidencia", "evidencias/execucao.json"), None, "FALHA", "evidencia {arquivo"),
    ("evidência ausente", ev("arquivo", "evidencias/nao_existe.json"), None, "FALHA", "evidencia.arquivo"),
    ("evidência fora de evidencias/", ev("arquivo", "README.md"), None, "FALHA", "evidencia.arquivo"),
    ("evidência que sobe de pasta", ev("arquivo", "evidencias/../README.md"), None, "FALHA", "evidencia.arquivo"),
    ("evidência em caminho absoluto", ev("arquivo", "C:/fora.json"), None, "FALHA", "evidencia.arquivo"),
    ("evidência que não é JSON pelo nome", ev("arquivo", "evidencias/nota.txt"), sql_extra("evidencias/nota.txt", "VALIDADO"),
     "FALHA", "evidencia.arquivo"),
    ("evidência JSON inválido", ev("arquivo", "evidencias/ruim.json"), sql_extra("evidencias/ruim.json", "{nao e json"),
     "FALHA", "JSON inválido"),
    ("evidência sem a lista rastreio", None, evid(lambda d: d.pop("rastreio")), "FALHA", "sem a lista rastreio"),
    ("evidência sem registro da tabela", None, evid(lambda d: d.update(rastreio=[x for x in d["rastreio"] if x["tabela"] != PEDIDO_Q])),
     "FALHA", "0 registros"),
    ("evidência com dois registros da tabela", None, evid(lambda d: d["rastreio"].append(dict(reg(d), veredito="NÃO VALIDADO"))),
     "FALHA", "2 registros"),
    ("evidência que diz NÃO VALIDADO para VALIDADO declarado", None, evid(lambda d: reg(d).update(veredito="NÃO VALIDADO")),
     "FALHA", "evidencia.veredito"),
    ("evidência com outra referência", None, evid(lambda d: reg(d).update(referencia="outro relatorio")), "FALHA", "evidencia.referencia"),
    ("evidência com outra data", None, evid(lambda d: reg(d).update(data="11/12/2026")), "FALHA", "evidencia.data"),
    ("evidência só pelo nome curto", None, evid(lambda d: reg(d).update(tabela="pedido")), "FALHA", "0 registros"),
    ("auxiliar homônima de outro projeto usa a prova da origem",
     junta(lambda m: aux(m).update(tabela="outro-hub-prd.trusted_vendas.pedido"),
           lambda m: aux(m)["validacao"].update(referencia="relatorio de vendas de exemplo")),
     None, "FALHA", "outro-hub-prd.trusted_vendas.pedido: validar incompleto"),
    ("veredito fora do conjunto", campo("validacao", "veredito", "OK"), evid(lambda d: reg(d).update(veredito="OK")), "FALHA", "veredito ("),
    ("COM RESSALVA sem ressalva", *veredito("COM RESSALVA"), "FALHA", "ressalva"),
    ("COM RESSALVA com ressalva", *veredito("COM RESSALVA", ressalva="centavos de arredondamento"), "PASSA", ""),
    ("NÃO VALIDADO sem GAP", *veredito("NÃO VALIDADO"), "FALHA", "NÃO VALIDADO sem GAP"),
    ("NÃO VALIDADO com GAP só do pacote", com_gap(veredito("NÃO VALIDADO")[0], gap=dict(GAP_PEDIDO, origem="pacote")),
     veredito("NÃO VALIDADO")[1], "FALHA", "NÃO VALIDADO sem GAP"),
    ("NÃO VALIDADO com GAP da outra tabela", com_gap(veredito("NÃO VALIDADO")[0], gap=dict(GAP_PEDIDO, origem=AUX_Q)),
     veredito("NÃO VALIDADO")[1], "FALHA", "NÃO VALIDADO sem GAP"),
    ("NÃO VALIDADO com GAP da tabela", com_gap(veredito("NÃO VALIDADO")[0]), veredito("NÃO VALIDADO")[1], "GAP", ""),
    # GAP
    ("lacunas que não é lista", lambda m: m.update(lacunas={"origem": "pedido"}), None, "FALHA", "lacunas tem de ser"),
    ("GAP sem o que falta", com_gap(gap=dict(GAP_PEDIDO, o_que="")), None, "FALHA", "GAP malformado"),
    ("GAP sem dono", com_gap(gap=dict(GAP_PEDIDO, dono=None)), None, "FALHA", "GAP malformado"),
    ("GAP sem próximo passo", com_gap(gap=dict(GAP_PEDIDO, proximo_passo=" ")), None, "FALHA", "GAP malformado"),
    ("GAP de origem não declarada", com_gap(gap=dict(GAP_PEDIDO, origem="cliente")), None, "FALHA", "GAP malformado"),
    ("GAP de origem nula", com_gap(gap=dict(GAP_PEDIDO, origem=None)), None, "FALHA", "GAP malformado"),
    ("GAP da origem válido", com_gap(), None, "GAP", ""),
    ("GAP da origem pelo nome qualificado válido", com_gap(gap=dict(GAP_PEDIDO, origem=PEDIDO_Q)), None, "GAP", ""),
    ("GAP do pacote válido", com_gap(gap=dict(GAP_PEDIDO, origem="pacote")), None, "GAP", ""),
    ("GAP da auxiliar válido", com_gap(gap=dict(GAP_PEDIDO, origem=AUX_Q)), None, "GAP", ""),
    # alcance
    ("sem a declaração de completude", lambda m: m.pop("rastreio"), None, "FALHA", "declaração de completude"),
    ("declaração de completude falsa", lambda m: m["rastreio"].update(completo=False), None, "FALHA", "declaração de completude"),
    ("declaração de completude em texto", lambda m: m["rastreio"].update(completo="true"), None, "FALHA", "declaração de completude"),
    ("declaração de completude sem quem", lambda m: m["rastreio"].update(quem=""), None, "FALHA", "declaração de completude"),
    ("declaração de completude com data inválida", lambda m: m["rastreio"].update(data="32/12/2026"), None, "FALHA",
     "declaração de completude"),
    ("medição de tabela fora das origens", lambda m: m["medicoes"].append(dict(m["medicoes"][0], origem="cliente")), None, "FALHA",
     "medição de tabela fora"),
    ("tabela lida fora das origens", regra("SELECT\n  {colunas}\nFROM `{origem}.pedido` AS e\n"
                                           "JOIN `{origem}.cliente` AS k ON k.loja = e.loja"), None, "FALHA", "fora das origens"),
    ("tabela lida só nos SQL de desenvolvimento", None, le_outra_no_dev, "FALHA", "SQL de dev fora"),
    ("SQL sem sufixo de ambiente", None, sql_extra("sql/dev/analise.sql", "SELECT 1 FROM `exemplo-hub-prd.trusted_vendas.outra`;\n"),
     "FALHA", "SQL sem ambiente"),
    ("SQL com sufixo em maiúsculas", None, sql_extra("sql/prd/99_extra.PRD.SQL", "SELECT 1 FROM `exemplo-hub-prd.trusted_vendas.outra`;\n"),
     "FALHA", "SQL sem ambiente"),
    ("segunda origem lida e completa", segunda_origem(True),
     evid(lambda d: d["rastreio"].append(dict(reg(d), tabela="exemplo-hub-prd.trusted_vendas.cliente"))), "PASSA", ""),
    ("segunda origem lida sem registro", segunda_origem(False),
     evid(lambda d: d["rastreio"].append(dict(reg(d), tabela="exemplo-hub-prd.trusted_vendas.cliente"))), "FALHA",
     "trusted_vendas.cliente: registrar incompleto"),
    # pipeline
    ("pipeline sem responsável", lambda m: m["orquestracao"].update(dag_responsavel=""), None, "FALHA", "pipeline"),
    ("pipeline com responsável nulo", lambda m: m["orquestracao"].update(dag_responsavel=None), None, "FALHA", "pipeline"),
    ("pipeline com local nulo", lambda m: m["orquestracao"].update(dag_local=None), None, "FALHA", "pipeline"),
    ("pipeline com a ordem só do dataset", lambda m: m["orquestracao"].update(ordem_sql=m["orquestracao"]["ordem_sql"][1:2]),
     None, "FALHA", "pipeline"),
    ("pipeline sem tempestividade da origem", lambda m: m["orquestracao"].update(tempestividade=[]), None, "FALHA", "pipeline"),
    ("pipeline com cadência da origem nula", lambda m: m["orquestracao"]["tempestividade"][0].update(cadencia=None), None, "FALHA",
     "pipeline"),
    ("pipeline sem cadência", lambda m: m["frescor"].update(cadencia={}), None, "FALHA", "pipeline"),
    ("pipeline com detecção de fim nula", lambda m: m["orquestracao"]["tempestividade"][0].update(deteccao_fim=None), None, "FALHA",
     "pipeline"),
    ("pipeline com evidência da cadência nula", lambda m: m["frescor"]["cadencia"].update(evidencia=None), None, "FALHA", "pipeline"),
    ("pipeline com cadência numérica", lambda m: m["frescor"].update(cadencia=1), None, "FALHA", "pipeline"),
    ("auxiliar com quebra de linha no nome", lambda m: aux(m).update(tabela=AUX_Q + "\n"), None, "FALHA", "auxiliar sem nome qualificado"),
    ("campo usado com quebra de linha no fim", campo("documentacao", "campos_usados", ["dia\n"]), None, "FALHA", "campos_usados"),
    ("chave natural da auxiliar com quebra de linha no fim", lambda m: aux(m).update(chave_natural=["dia\n"]), None, "FALHA",
     "chave_natural"),
    ("pipeline com valor da cadência nulo", lambda m: m["frescor"]["cadencia"].update(valor=None), None, "FALHA", "cadência sem valor"),
    ("pipeline sem alerta", lambda m: m["frescor"].update(alerta=""), None, "FALHA", "pipeline"),
    ("pipeline com alerta nulo", lambda m: m["frescor"].update(alerta=None), None, "FALHA", "pipeline"),
    ("pipeline com preservação nula", lambda m: m["frescor"].update(preservacao=None), None, "FALHA", "pipeline"),
    ("pipeline sem alerta, com GAP do pacote", com_gap(lambda m: m["frescor"].update(alerta=""), gap=dict(GAP_PEDIDO, origem="pacote")),
     None, "FALHA", "pipeline"),
    ("pipeline sem verificação que bloqueia", tudo_informa, None, "FALHA", "pipeline"),
    ("forma B sem canário de dados", sem_canario_b, None, "FALHA", "forma B"),
]
for nome, mut, mut_g, esperado, trecho in casos:
    try:
        r, _o = ensaio(mut_m=mut, mut_gerado=mut_g)
        obtido, motivo = rastreio(r)["resultado"], rastreio(r)["motivo"]
    except kit.ErroUso as e:
        obtido, motivo = f"ErroUso: {e}", ""
    confere(obtido == esperado and trecho in motivo, f"A6 {nome} -> {esperado}" + (f" ({trecho})" if trecho else ""),
            (obtido, motivo[:400]))

r, _o = ensaio(mut_m_depois=lambda m: org(m)["validacao"]["evidencia"].update(sha256="0" * 64))
confere(rastreio(r)["resultado"] == "FALHA" and "evidencia.sha256" in rastreio(r)["motivo"],
        "A6 sha256 da evidência diferente do arquivo -> FALHA", rastreio(r)["motivo"][:300])
mm, mg = veredito("NÃO VALIDADO")
r, out_gap = ensaio(mut_m=com_gap(mm), mut_gerado=mg)
ln = rastreio(r)["linhas"][0]
confere(falhas(r) == [] and rastreio(r)["resultado"] == "GAP" and ln["validado"] == "NÃO VALIDADO" and len(ln["gaps"]) == 1
        and rc_cli("verificar", out_gap, "--perfil", PERFIL_ARQ) == 0,
        "A6 NÃO VALIDADO com GAP da tabela não bloqueia: rc 0 e o GAP sai na linha", (falhas(r), rastreio(r)["motivo"][:300], ln))
r, _o = ensaio(mut_m=com_gap(gap=dict(GAP_PEDIDO, origem="pacote")))
confere(len(rastreio(r)["gaps_pacote"]) == 1 and all(x["gaps"] == [] for x in rastreio(r)["linhas"]),
        "A6 GAP do pacote sai à parte, fora das linhas", rastreio(r))
r, out_sem_reg = ensaio(mut_m=tira("registro"))
confere(falhas(r) == [] and rastreio(r)["resultado"] == "FALHA" and rc_cli("verificar", out_sem_reg, "--perfil", PERFIL_ARQ) == 1,
        "A6 FALHA só no rastreio de tabelas dá rc 1", (falhas(r), rastreio(r)["resultado"]))
confere(re.search(r"\n\| \(d\) \|[^\n]*Rastrear cada tabela localizada[^\n]*regra 7", SK) is not None
        and re.search(r"\n7\. Rastreio de tabelas do GCP[\s\S]*?GAP[\s\S]*?não\s+dispensa nenhum passo[\s\S]*?rc 1", SK) is not None
        and re.search(r"## Saída ao dono[\s\S]*tabela de rastreio[\s\S]*rastreio_tabelas\.linhas[\s\S]*PR ou handoff", SK) is not None,
        "A6 SKILL.md: fase (d) com o rastreio, regra 7 (GAP não dispensa passo; FALHA dá rc 1) e a tabela no PR ou handoff")

shutil.rmtree(TMP, ignore_errors=True)
print(f"\n{'FAIL' if FALHAS else 'PASS'}: {len(FALHAS)} falha(s)")
sys.exit(1 if FALHAS else 0)
