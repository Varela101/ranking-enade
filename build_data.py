"""Gera data.json para o site de ranking do Enade (2025 e 2023).

Uso: python build_data.py
Lê os microdados (arq1 e arq3) de cada ano. Nomes das IES: planilha de Conceito Enade 2025 (.ods), depois a de 2023
(Conceito_Enade_2023/conceito_enade_2023.ods, baixada do Inep); por último, ies_brasil.json (lista de IES por código e-MEC, na pasta Downloads).
"""
import json
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
TOP = 100
UF_COD = {11: "RO", 12: "AC", 13: "AM", 14: "RR", 15: "PA", 16: "AP", 17: "TO", 21: "MA", 22: "PI",
          23: "CE", 24: "RN", 25: "PB", 26: "PE", 27: "AL", 28: "SE", 29: "BA", 31: "MG", 32: "ES",
          33: "RJ", 35: "SP", 41: "PR", 42: "SC", 43: "RS", 50: "MS", 51: "MT", 52: "GO", 53: "DF"}

ANOS = {
    2025: {
        "dados": ROOT / "Microdados_Enade_Bach_CST_2025" / "2. DADOS",
        "dic": ROOT / "Microdados_Enade_Bach_CST_2025" / "1. LEIA-ME"
               / "Dicionário_arquivos_variáveis_microdados_Enade_2025 - (BACHTEC - 26-11-2025).xlsx",
        "formula": "prova objetiva com peso 80% e discursiva com peso 20%",
    },
    2023: {
        "dados": ROOT / "Microdados_Enade_2023" / "DADOS",
        "dic": ROOT / "Microdados_Enade_2023" / "1.LEIA-ME" / "Dicionário_arquivos_variáveis_microdados_Enade_2023.xlsx",
        "formula": "formação geral com peso 25% e componente específico com peso 75%",
    },
}

# ---------- nomes das IES ----------
cache = BASE / "_conceito_cache.csv"
if cache.exists():
    conc = pd.read_csv(cache)
else:
    conc = pd.read_excel(ANOS[2025]["dados"] / "conceito_enade_bacharelados_e_tecnologos_2025.ods", engine="odf")
    conc.to_csv(cache, index=False)
conc = conc[pd.to_numeric(conc["Código do Curso"], errors="coerce").notna()].copy()
conc.columns = ["ano", "area", "area_nome", "grau", "CO_IES", "ies_nome", "sigla", "org", "cat",
                "CO_CURSO", "modal", "cod_mun", "municipio", "uf", "insc", "part", "nota_bruta",
                "cpc", "faixa", "cebas"]
conc["CO_CURSO"] = conc.CO_CURSO.astype(int)
conc["CO_IES"] = conc.CO_IES.astype(int)
ies_info = conc.drop_duplicates("CO_IES").set_index("CO_IES")

# Conceito Enade 2023 (Inep): nomes das IES que só aparecem em 2023 e municípios com acento
cache23 = BASE / "_conceito2023_cache.csv"
if not cache23.exists():
    pd.read_excel(ROOT / "Conceito_Enade_2023" / "conceito_enade_2023.ods", engine="odf").to_csv(cache23, index=False)
c23 = pd.read_csv(cache23)
c23 = c23[pd.to_numeric(c23["Código do Curso"], errors="coerce").notna()].iloc[:, [4, 5, 6, 8, 11, 12]].copy()
c23.columns = ["CO_IES", "ies_nome", "sigla", "cat", "cod_mun", "municipio"]
c23["CO_IES"] = c23.CO_IES.astype(int)
ies23 = c23.drop_duplicates("CO_IES").set_index("CO_IES")

extra = {}
ies_json = ROOT.parent / "ies_brasil.json"
if ies_json.exists():
    for x in json.loads(ies_json.read_text(encoding="utf-8")):
        cat = x.get("categoria_administrativa") or ""
        sub = x.get("subcategoria_administrativa") or ""
        extra[int(x["codigo_ies"])] = {"n": x["ies"], "k": f"{cat} {sub}".strip() if cat == "Pública" else (sub or cat)}

CAT = {1: "Pública Federal", 2: "Pública Estadual", 3: "Pública Municipal", 4: "Privada com fins lucrativos",
       5: "Privada sem fins lucrativos", 7: "Especial", 8: "Comunitária/Confessional"}


def ies_label(code, categad):
    if code in ies_info.index:
        s = ies_info.at[code, "sigla"]
        return {"s": s.strip() if isinstance(s, str) else "", "n": ies_info.at[code, "ies_nome"],
                "k": ies_info.at[code, "cat"]}
    if code in ies23.index:
        s = ies23.at[code, "sigla"]
        return {"s": s.strip() if isinstance(s, str) and s.strip() != "-" else "", "n": ies23.at[code, "ies_nome"],
                "k": ies23.at[code, "cat"]}
    if code in extra:
        return {"s": "", "n": extra[code]["n"], "k": CAT.get(categad, extra[code]["k"])}
    return {"s": "", "n": f"IES código {code}", "k": CAT.get(categad, "")}


def dense(series):
    """Histograma em décimos: [mínimo, contagens...] do mínimo ao máximo."""
    vc = series.value_counts()
    lo, hi = int(vc.index.min()), int(vc.index.max())
    arr = [0] * (hi - lo + 1)
    for k, v in vc.items():
        arr[int(k) - lo] = int(v)
    return [lo] + arr


def nomes_areas(dic):
    d = pd.read_excel(dic, sheet_name="DICIONÁRIO DE VARIÁVEIS", header=None)
    out, on = {}, False
    for r in d.itertuples(index=False):
        vals = [str(c) for c in r if str(c) != "nan"]
        if not vals:
            continue
        if vals[0] == "CO_GRUPO":
            on = True
        elif on and vals[0].isupper() and "_" in vals[0]:
            break
        if on:
            for line in vals[-1].split("\n"):
                if "=" in line:
                    k, v = line.split("=", 1)
                    if k.strip().isdigit():
                        out[int(k)] = v.strip()
    return out


def municipios(dic):
    m = pd.read_excel(dic, sheet_name="MUNICÍPIOS", header=None).iloc[:, 1:3]
    m.columns = ["cod", "nome"]
    m = m[pd.to_numeric(m.cod, errors="coerce").notna()]
    return dict(zip(m.cod.astype(int), m.nome.astype(str)))


ies_all = {}
anos_out = {}
for ano, cfg in ANOS.items():
    dados = cfg["dados"]
    notas = pd.read_csv(dados / f"microdados{ano}_arq3.txt", sep=";",
                        usecols=["CO_CURSO", "TP_PRES", "NT_GER"], dtype=str)
    notas = notas[notas.TP_PRES.str.strip('"') == "555"].copy()
    notas["nota"] = pd.to_numeric(notas.NT_GER.str.replace(",", "."), errors="coerce")
    notas = notas.dropna(subset=["nota"])
    notas["CO_CURSO"] = notas.CO_CURSO.astype(int)
    notas["t"] = (notas.nota * 10).round().astype(int)

    cur = pd.read_csv(dados / f"microdados{ano}_arq1.txt", sep=";").drop_duplicates("CO_CURSO")
    df = notas.merge(cur, on="CO_CURSO", how="left")
    assert df.CO_GRUPO.notna().all()
    df["uf"] = df.CO_UF_CURSO.map(UF_COD)
    mun = municipios(cfg["dic"])
    # nomes de município da planilha 2025 (com acentos), mesmos códigos IBGE
    for src in (c23, conc):
        ok = pd.to_numeric(src.cod_mun, errors="coerce").notna() & src.municipio.notna()
        mun.update(dict(zip(src.cod_mun[ok].astype(int), src.municipio[ok])))
    df["municipio"] = df.CO_MUNIC_CURSO.map(mun).fillna("")
    nomes = nomes_areas(cfg["dic"])

    areas = []
    for gid in sorted(df.CO_GRUPO.unique(), key=lambda g: nomes[g].upper()):
        d = df[df.CO_GRUPO == gid].sort_values("t", ascending=False).reset_index(drop=True)
        corte = int(d.t.iloc[TOP - 1])
        top = d[d.t >= corte].copy()
        top["pos"] = top.t.rank(method="min", ascending=False).astype(int)
        lista = [{"p": int(r.pos), "t": int(r.t), "i": int(r.CO_IES), "m": r.municipio, "u": r.uf,
                  "e": int(r.CO_MODALIDADE == 0)} for r in top.itertuples()]
        rk = (top.groupby("CO_IES").agg(n=("t", "size"), best=("t", "max"), media=("t", "mean"),
                                        cat=("CO_CATEGAD", "first"))
              .reset_index().sort_values(["n", "best", "media"], ascending=False))
        for r in rk.itertuples():
            ies_all.setdefault(str(int(r.CO_IES)), ies_label(int(r.CO_IES), int(r.cat)))
        nome = nomes[gid]
        areas.append({
            "id": int(gid), "nome": nome,
            "grau": "Tecnológico" if nome.upper().startswith("TECNOLOGIA") else "Bacharelado",
            "n": int(len(d)), "corte": corte, "nTop": int(len(top)),
            "h": dense(d.t), "uf": {uf: dense(g.t) for uf, g in d.groupby("uf")},
            "top": lista,
            "rank": [{"i": int(r.CO_IES), "n": int(r.n), "b": int(r.best)} for r in rk.itertuples()],
        })
        print(f"{ano} {nome:45s} n={len(d):6d} corte={corte/10:5.1f} top={len(top)}")
    anos_out[str(ano)] = {"total": int(len(df)), "formula": cfg["formula"], "areas": areas}

out = {"fonte": "Inep, Microdados do Enade 2023 e 2025; Conceito Enade 2025", "top": TOP,
       "anos": anos_out, "ies": ies_all}
(BASE / "data.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
sem = [k for k, v in ies_all.items() if v["n"].startswith("IES código")]
print("data.json:", round((BASE / "data.json").stat().st_size / 1e6, 2), "MB;", len(ies_all), "IES; sem nome:", sem)
