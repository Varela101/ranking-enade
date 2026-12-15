"""Gera os dados do site de ranking do Enade (2004 a 2025).

Uso: python build_data.py [ano ...]
Saída: data/anos.json (lista de edições) e data/<ano>.json (uma por edição).

Fontes (Inep):
- Microdados do Enade de cada edição: arq1 (curso, IES, área) e arq3 (presença e nota geral).
  2023 e 2025 ficam nas pastas extraídas originais; as demais edições em ../historico/zips.
- Nomes das IES: planilhas de Conceito Enade (2025, 2023, 2022, 2021, 2019), da mais recente
  para a mais antiga; por último ies_brasil.json (lista de IES por código e-MEC, na pasta Downloads).
"""
import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
HIST = ROOT / "historico"
OUT = BASE / "data"
TOP = 100
UF_COD = {11: "RO", 12: "AC", 13: "AM", 14: "RR", 15: "PA", 16: "AP", 17: "TO", 21: "MA", 22: "PI",
          23: "CE", 24: "RN", 25: "PB", 26: "PE", 27: "AL", 28: "SE", 29: "BA", 31: "MG", 32: "ES",
          33: "RJ", 35: "SP", 41: "PR", 42: "SC", 43: "RS", 50: "MS", 51: "MT", 52: "GO", 53: "DF"}
CAT = {1: "Pública Federal", 2: "Pública Estadual", 3: "Pública Municipal", 4: "Privada com fins lucrativos",
       5: "Privada sem fins lucrativos", 6: "Privada", 7: "Especial", 8: "Comunitária/Confessional",
       9: "Privada sem fins lucrativos"}

FIXOS = {  # edições já extraídas nas pastas originais
    2025: ROOT / "Microdados_Enade_Bach_CST_2025",
    2023: ROOT / "Microdados_Enade_2023",
}
ROTULO = {2024: "2024 (licenciaturas)", 2025: "2025 (bacharelados e CST)"}


# ---------------------------------------------------------------- arquivos
def achar(pasta, padrao):
    for p in sorted(pasta.rglob("*")):
        if p.is_file() and re.search(padrao, p.name, re.I) and not p.name.startswith("~$"):
            return p
    return None


def extrair(ano):
    """Pasta com arq1, arq3 e dicionário da edição, extraindo do arquivo baixado se preciso."""
    if ano in FIXOS:
        return FIXOS[ano]
    dest = HIST / "extr" / str(ano)
    if dest.exists() and achar(dest, r"arq3\.txt$"):
        return dest
    arq = next((p for p in (HIST / "zips").glob(f"*{ano}*") if p.suffix in (".zip", ".rar")), None)
    if not arq:
        raise FileNotFoundError(f"sem arquivo para {ano}")
    dest.mkdir(parents=True, exist_ok=True)
    if arq.suffix == ".zip":
        with zipfile.ZipFile(arq) as z:
            for n in z.namelist():
                nome = n.split("/")[-1]
                dic = re.search(r"dicion", nome, re.I) and nome.endswith((".xlsx", ".ods"))
                if (re.search(r"(arq1|arq3)\.txt$", nome, re.I) or dic) and not nome.startswith("~$"):
                    (dest / nome).write_bytes(z.read(n))
    else:  # .rar: o tar do Windows (libarchive) lê RAR
        subprocess.run([r"C:\Windows\System32\tar.exe", "-xf", str(arq), "-C", str(dest)], check=True)
    return dest


def ler_excel(p, **kw):
    return pd.read_excel(p, engine="odf" if p.suffix == ".ods" else None, **kw)


# ---------------------------------------------------------------- nomes de IES e municípios
def tabela_conceito(raw):
    h = next(i for i in range(min(15, len(raw))) if raw.iloc[i].astype(str).str.contains("Código da IES").any())
    df = raw.iloc[h + 1:].copy()
    df.columns = [str(c).strip() for c in raw.iloc[h]]

    def col(txt):
        return df[next(c for c in df.columns if c.startswith(txt))]

    out = pd.DataFrame({
        "ies": pd.to_numeric(col("Código da IES"), errors="coerce"), "nome": col("Nome da IES"),
        "sigla": col("Sigla da IES"), "cat": col("Categoria Administrativa"),
        "mun": pd.to_numeric(col("Código do Município"), errors="coerce"), "mun_nome": col("Município do Curso"),
    })
    return out.dropna(subset=["ies"])


FONTES_NOMES = [  # (arquivo usado, original de onde o cache é gerado)
    (BASE / "_conceito_cache.csv", FIXOS[2025] / "2. DADOS" / "conceito_enade_bacharelados_e_tecnologos_2025.ods"),
    (BASE / "_conceito2023_cache.csv", ROOT / "Conceito_Enade_2023" / "conceito_enade_2023.ods"),
    (HIST / "conceito" / "conceito_enade_2022.xlsx", None),
    (HIST / "conceito" / "conceito_enade_2021.xlsx", None),
    (HIST / "conceito" / "conceito_enade_2019.xlsx", None),
]
IES, MUN = {}, {}
for p, orig in FONTES_NOMES:
    if orig and not p.exists() and orig.exists():
        ler_excel(orig).to_csv(p, index=False)
    if not p.exists():
        continue
    if p.suffix == ".csv":
        raw = pd.read_csv(p, header=None, dtype=str)
    else:  # a planilha certa é a maior das abas
        raw = max(ler_excel(p, sheet_name=None, header=None, dtype=str).values(), key=len)
    for r in tabela_conceito(raw).itertuples():
        k = int(r.ies)
        if k not in IES and isinstance(r.nome, str):
            s = r.sigla.strip() if isinstance(r.sigla, str) and r.sigla.strip() not in ("-", "nan") else ""
            IES[k] = {"s": s, "n": r.nome.strip(), "k": r.cat if isinstance(r.cat, str) else ""}
        if pd.notna(r.mun) and isinstance(r.mun_nome, str) and int(r.mun) not in MUN:
            MUN[int(r.mun)] = r.mun_nome
EXTRA = {}
if (ROOT.parent / "ies_brasil.json").exists():
    EXTRA = {int(x["codigo_ies"]): x["ies"]
             for x in json.loads((ROOT.parent / "ies_brasil.json").read_text(encoding="utf-8"))}


def ies_label(code, categad):
    if code in IES:
        return IES[code]
    k = CAT.get(int(categad), "") if pd.notna(categad) else ""
    if code in EXTRA:
        return {"s": "", "n": EXTRA[code], "k": k}
    return {"s": "", "n": f"IES código {code}", "k": k}


# ---------------------------------------------------------------- dicionário
def dicionario(pasta):
    p = achar(pasta, r"dicion.*\.xlsx$") or achar(pasta, r"dicion.*\.ods$")
    xl = ler_excel(p, sheet_name=None, header=None)
    var = next(v for k, v in xl.items() if "VARI" in k.upper())
    areas, formula, on = {}, "", False
    for r in var.itertuples(index=False):
        vals = [str(c) for c in r if str(c) != "nan"]
        if not vals:
            continue
        nome = vals[0].strip()
        if nome == "NT_GER":
            m = re.search(r"Nota (?:bruta|geral) da prova\s*-\s*(.*?)\s*\(valor", " ".join(vals), re.S)
            formula = re.sub(r"\s+", " ", m.group(1)).strip().rstrip(".") if m else ""
        if nome == "CO_GRUPO":
            on = True
        elif on and re.fullmatch(r"[A-Z0-9_]+", nome) and "_" in nome:
            on = False
        if on:
            for cell in vals:
                for line in cell.split("\n"):
                    m = re.match(r"\s*(\d+)\s*=\s*(.+)", line)
                    if m:
                        areas[int(m.group(1))] = m.group(2).strip()
    mun = {}
    sh = next((v for k, v in xl.items() if "MUNIC" in k.upper()), None)
    if sh is not None:
        for r in sh.itertuples(index=False):
            vals = [c for c in r if pd.notna(c)]
            if len(vals) >= 2 and str(vals[0]).strip().isdigit():
                mun[int(vals[0])] = str(vals[1])
    return areas, formula, mun


# ---------------------------------------------------------------- processamento
def dense(series):
    vc = series.value_counts()
    lo, hi = int(vc.index.min()), int(vc.index.max())
    arr = [0] * (hi - lo + 1)
    for k, v in vc.items():
        arr[int(k) - lo] = int(v)
    return [lo] + arr


ACENTOS = {w.replace("Á", "A").replace("À", "A").replace("Â", "A").replace("Ã", "A").replace("É", "E").replace("Ê", "E")
           .replace("Í", "I").replace("Ó", "O").replace("Ô", "O").replace("Õ", "O").replace("Ú", "U").replace("Ç", "C"): w
           for w in """CIÊNCIAS CIÊNCIA COMPUTAÇÃO FÍSICA HISTÓRIA MATEMÁTICA QUÍMICA ADMINISTRAÇÃO COMUNICAÇÃO EDUCAÇÃO
           ECONÔMICAS CONTÁBEIS FARMÁCIA NUTRIÇÃO VETERINÁRIA SERVIÇO GESTÃO LOGÍSTICA AUTOMAÇÃO PRODUÇÃO ELÉTRICA
           MECÂNICA AGRONEGÓCIOS ESTÉTICA COSMÉTICA PÚBLICA GRÁFICO INFORMAÇÃO ANÁLISE TELEMÁTICA MÚSICA RELAÇÕES
           BIOLÓGICAS AGRÍCOLA CARTOGRÁFICA PETRÓLEO METALÚRGICA TÊXTIL GEOLÓGICA MECATRÔNICA ELETRÔNICA
           TELECOMUNICAÇÕES AERONÁUTICA SANITÁRIA HÍDRICA IRRIGAÇÃO AQÜICULTURA AQUICULTURA GASTRONOMIA MULTIMÍDIA
           AGROINDÚSTRIA LATICÍNIOS SEGURANÇA CONSTRUÇÃO EDIFÍCIOS MINERAÇÃO POLÍMEROS QUÍMICOS METALÚRGICOS
           MANUTENÇÃO ELETROTÉCNICA ELÉTRICOS BIOCOMBUSTÍVEIS FARMACÊUTICA ESTATÍSTICA DANÇA LÍNGUA PORTUGUÊS
           PORTUGUESA INGLÊS ESPANHOL FRANCÊS GEOGRAFIA FILOSOFIA SOCIOLOGIA PEDAGOGIA PSICOLOGIA ODONTOLOGIA
           FISIOTERAPIA FONOAUDIOLOGIA ZOOTECNIA BIOMEDICINA TURISMO HOTELARIA DESIGN ARQUITETURA URBANISMO
           AMBIENTAL ALIMENTOS FLORESTAL CIVIL ENGENHARIA TECNOLOGIA SISTEMAS REDES COMPUTADORES INDUSTRIAL
           PROCESSOS GERENCIAIS FINANCEIRA COMERCIAL RECURSOS HUMANOS MARKETING RADIOLOGIA HOSPITALAR ARTES VISUAIS
           TEATRO CINEMA AUDIOVISUAL FOTOGRAFIA MODA INTERIORES EVENTOS SECRETARIADO SECRETARIADO EXECUTIVO
           BIBLIOTECONOMIA ARQUIVOLOGIA MUSEOLOGIA ENFERMAGEM MEDICINA DIREITO JORNALISMO PUBLICIDADE PROPAGANDA
           LETRAS INFORMÁTICA AGRIMENSURA GEOPROCESSAMENTO SANEAMENTO ÓPTICA ÓTICA ACÚSTICA ENERGIA ELETRÔNICOS
           MÁQUINAS AGRÁRIAS DIGITAIS JOGOS PRÁTICAS GERÊNCIA SAÚDE FABRICAÇÃO NEGÓCIOS COMÉRCIO EXTERIOR PRÓTESE ÓRTESE DIAGNÓSTICO TERAPÊUTICA LINGÜÍSTICA LINGUÍSTICA HIDRÁULICA ELETROTÉCNICA""".split()}


def acentuar(nome):
    if nome == nome.upper():
        return re.sub(r"[A-ZÇ]+", lambda m: ACENTOS.get(m.group(0), m.group(0)), nome)
    return re.sub(r"(?<=\s)(Da|De|Do|Das|Dos|E|Em)(?=\s)", lambda m: m.group(0).lower(), nome)


def grau(nome):
    u = nome.upper()
    if "LICENCIATURA" in u or "BACHARELADO" in u:
        return ""
    return "Tecnológico" if u.startswith("TECNOLOGIA") else ""


def processar(ano):
    pasta = extrair(ano)
    a1, a3 = achar(pasta, r"arq1\.txt$"), achar(pasta, r"arq3\.txt$")
    areas_nome, formula, mun_dic = dicionario(pasta)

    cols3 = {"CO_CURSO", "TP_PRES", "NT_GER", "TP_INSCRICAO", "PESO_AMOSTRA"}
    n3 = pd.read_csv(a3, sep=";", usecols=lambda c: c in cols3, dtype=str, encoding="latin1")
    info = {"lidos": len(n3)}
    if "TP_INSCRICAO" in n3:
        info["insc"] = n3.TP_INSCRICAO.value_counts().to_dict()
        n3 = n3[n3.TP_INSCRICAO.str.strip('"') == "0"]  # 0 = concluinte (1 = ingressante)
    pres = n3.TP_PRES.str.strip('"')
    info["pres"] = pres.value_counts().head(6).to_dict()
    n3 = n3[pres == "555"].copy()
    peso = pd.to_numeric(n3.PESO_AMOSTRA.str.replace(",", "."), errors="coerce") if "PESO_AMOSTRA" in n3 else None
    amostral = peso is not None and peso.round(4).nunique() > 1
    n3["nota"] = pd.to_numeric(n3.NT_GER.str.strip('"').str.replace(",", "."), errors="coerce")
    n3 = n3.dropna(subset=["nota"])
    n3["CO_CURSO"] = pd.to_numeric(n3.CO_CURSO.str.strip('"'), errors="coerce")  # há códigos suprimidos (ex.: "DJ1")
    n3 = n3.dropna(subset=["CO_CURSO"])
    n3["t"] = (n3.nota * 10).round().astype(int)

    cols1 = {"CO_CURSO", "CO_IES", "CO_CATEGAD", "CO_GRUPO", "CO_MODALIDADE", "CO_MUNIC_CURSO", "CO_UF_CURSO"}
    c1 = pd.read_csv(a1, sep=";", usecols=lambda c: c in cols1, encoding="latin1", dtype=str)
    c1 = c1.apply(lambda c: pd.to_numeric(c.str.strip('"'), errors="coerce")).dropna(subset=["CO_CURSO"])
    c1 = c1.drop_duplicates("CO_CURSO")
    df = n3.merge(c1, on="CO_CURSO", how="left")
    falt = int(df.CO_GRUPO.isna().sum())
    df = df.dropna(subset=["CO_GRUPO", "CO_IES"])
    df["CO_GRUPO"] = df.CO_GRUPO.astype(int)
    df["CO_IES"] = df.CO_IES.astype(int)
    if "CO_CATEGAD" not in df:
        df["CO_CATEGAD"] = None
    cod = pd.to_numeric(df["CO_MUNIC_CURSO"], errors="coerce") if "CO_MUNIC_CURSO" in df else None
    if "CO_UF_CURSO" in df:
        df["uf"] = pd.to_numeric(df.CO_UF_CURSO, errors="coerce").map(UF_COD)
    else:
        df["uf"] = (cod // 100000).map(UF_COD) if cod is not None else None
    df["uf"] = df.uf.fillna("")
    df["mun"] = cod.map(MUN).fillna(cod.map(mun_dic)).fillna("") if cod is not None else ""
    df["ead"] = (df.CO_MODALIDADE.eq(0) if "CO_MODALIDADE" in df else pd.Series(False, index=df.index)).astype(int)

    areas, ies = [], {}
    for gid in sorted(df.CO_GRUPO.unique(), key=lambda g: areas_nome.get(g, str(g)).upper()):
        d = df[df.CO_GRUPO == gid].sort_values("t", ascending=False).reset_index(drop=True)
        if len(d) < 30:  # áreas residuais, sem ranking significativo
            continue
        corte = int(d.t.iloc[min(TOP, len(d)) - 1])
        top = d[d.t >= corte].copy()
        top["pos"] = top.t.rank(method="min", ascending=False).astype(int)
        rk = (top.groupby("CO_IES").agg(n=("t", "size"), b=("t", "max"), m=("t", "mean"), c=("CO_CATEGAD", "first"))
              .reset_index().sort_values(["n", "b", "m"], ascending=False))
        for r in rk.itertuples():
            ies.setdefault(str(r.CO_IES), ies_label(int(r.CO_IES), r.c))
        nome = acentuar(areas_nome.get(gid, f"Área {gid}"))
        areas.append({
            "id": int(gid), "nome": nome, "grau": grau(nome),
            "n": int(len(d)), "corte": corte, "nTop": int(len(top)), "h": dense(d.t),
            "uf": {uf: dense(g.t) for uf, g in d.groupby("uf") if uf},
            "top": [{"p": int(r.pos), "t": int(r.t), "i": int(r.CO_IES), "m": r.mun, "u": r.uf, "e": int(r.ead)}
                    for r in top.itertuples()],
            "rank": [{"i": int(r.CO_IES), "n": int(r.n), "b": int(r.b)} for r in rk.itertuples()],
        })
    meta = {"ano": ano, "rotulo": ROTULO.get(ano, str(ano)), "total": int(sum(a["n"] for a in areas)),
            "nAreas": len(areas), "formula": formula, "amostral": bool(amostral)}
    OUT.mkdir(exist_ok=True)
    f = OUT / f"{ano}.json"
    f.write_text(json.dumps({**meta, "areas": areas, "ies": ies}, ensure_ascii=False, separators=(",", ":")),
                 encoding="utf-8")
    sem = sum(1 for v in ies.values() if v["n"].startswith("IES código"))
    print(f"{ano}: {meta['total']:7d} notas, {len(areas):2d} áreas, IES sem nome {sem:3d}/{len(ies)}, "
          f"sem curso {falt}, amostral={amostral}, {f.stat().st_size / 1e6:.2f} MB | {info}", flush=True)


def indice():
    anos = []
    for p in sorted(OUT.glob("[0-9][0-9][0-9][0-9].json"), reverse=True):
        d = json.loads(p.read_text(encoding="utf-8"))
        anos.append({k: d[k] for k in ("ano", "rotulo", "total", "nAreas", "formula", "amostral")})
    (OUT / "anos.json").write_text(json.dumps(anos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("anos.json:", [a["ano"] for a in anos])


if __name__ == "__main__":
    pedidos = [int(a) for a in sys.argv[1:]] or [2004, 2005, 2006, 2007, 2008, 2009, 2010, 2011, 2012, 2013,
                                                   2014, 2015, 2016, 2017, 2018, 2019, 2021, 2022, 2023, 2024, 2025]
    for ano in pedidos:
        try:
            processar(ano)
        except Exception as e:  # segue para as outras edições
            print(f"{ano}: ERRO {type(e).__name__}: {e}", flush=True)
    indice()
