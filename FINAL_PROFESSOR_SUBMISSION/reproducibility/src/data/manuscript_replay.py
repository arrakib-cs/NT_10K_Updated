"""Candidate manuscript specifications. Disagreement is reported, never tuned away."""
import re
from xml.etree import ElementTree as ET
from zipfile import ZipFile

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

from src.data.historical_models import FIN, TRUST, fit, design, trim


def manuscript_tables(path):
    with ZipFile(path) as z:
        xml = ET.fromstring(z.read("word/document.xml"))
    return [[[ "".join(t.text or "" for t in item.iter() if t.tag.endswith("}t")).strip()
             for item in row.findall("{*}tc")] for row in tbl.findall("{*}tr")]
            for tbl in xml.findall(".//{*}tbl")]


def replay(d, clean, car, out, source):
    if not source.is_file():
        return
    tables = manuscript_tables(source)
    if len(tables) != 23 or tables[1][3][0] != "Disclosure Trust":
        (out / "manuscript_layout_changed.txt").write_text(
            "Reconcile the new table layout before running historical comparisons.", encoding="utf8")
        return
    controls = FIN + ["LNTA","big4","firm_age"]
    m = d.dropna(subset=controls + ["delay_days"]).copy()
    for col in FIN:
        m[col] = m[col+"_w"]
    m["ff12"] = clean.loc[m.index, "ff12_label"]
    m["top_quartile"] = m.delay_days.ge(m.delay_days.quantile(.75)).astype(int)
    # Explicitly reconstruct the historical clipped outcome. This is not a legal event duration.
    m["ln_delay"] = np.log1p(m.delay_days.clip(lower=0))
    m["large"] = m.LNTA.gt(m.groupby("year").LNTA.transform("median")).astype(int)
    m["repeat"] = 1 - m.first_nt_filer
    m["post"] = m.year.ge(2004).astype(int)
    m["negative_roa"] = m.ROA1.lt(0).astype(int)
    m["low_altz"] = m.altz.lt(m.altz.median()).astype(float).where(m.altz.notna())
    rows = []

    def record(block, r, k, value, measure, p=None):
        original = tables[block][r][k]
        ref = original.replace(",","").strip("()*%").replace("−","-")
        if not re.fullmatch(r"[-+]?(?:\d+\.?\d*|\.\d+)",ref):
            return
        decimals = len(ref.split(".")[1]) if "." in ref else 0
        stars = None if p is None else ("***" if p<.01 else "**" if p<.05 else "*" if p<.10 else "")
        rows.append(dict(docx_table_index=block, docx_row_index=r, column=k, measure=measure,
                         printed=original, candidate=value, raw_p=p,
                         matches_printed_precision=bool(abs(value-float(ref)) <= .5*10**-decimals+1e-12),
                         stars_consistent=None if stars is None else (stars == "*"*original.count("*"))))

    variables = ["delay_dum","exceed_ext","top_quartile","long_delay_30d","delay_days",TRUST,
                 "CREDIBILITY","TIMELINESS","INTEGRITY",*FIN,"at","big4","firm_age"]
    for i, var in zip([*range(2,7),*range(8,12),*range(13,22)], variables, strict=True):
        s = m[var]
        for k, val in enumerate([s.count(),s.mean(),s.std(),s.min(),s.max()],1):
            record(0,i,k,val,var)
    for label, group in [("year","year"),("industry","ff12"),("delay_bin","bin_n")]:
        counts = m[group].value_counts(dropna=False).sort_index().rename("n").to_frame()
        counts["sample_share"] = counts.n / len(m)
        counts.to_csv(out / f"manuscript_{label}.csv")

    def estimate(block, frame, dv, col, keys, locations, marginal=False):
        include = [v for v in controls if v not in keys]
        if marginal:
            sub, X = design(frame,dv,keys+include)
            # Rescale only for optimization. Transform effects and standard errors back to original units.
            scale = X.abs().max().clip(lower=1)
            model = sm.Logit(sub[dv], X/scale).fit(disp=False, maxiter=100, cov_type="cluster",
                                                 cov_kwds={"groups":sub.gvkey})
            if not model.mle_retvals["converged"]:
                raise RuntimeError(f"Historical logit did not converge for {dv}")
            margins = model.get_margeff(at="overall", method="dydx")
            index = list(X.columns[1:])
        else:
            model = fit(frame, dv, keys, include)
        for name, row in locations.items():
            if marginal:
                i = index.index(name)
                b, se, p = margins.margeff[i]/scale[name], margins.margeff_se[i]/scale[name], margins.pvalues[i]
            else:
                b, se, p = model.params[name], model.bse[name], model.pvalues[name]
            record(block, row, col, b, f"{dv} {name}", p)
            record(block, row+1, col, se, f"{dv} {name} SE")
        for i, item in enumerate(tables[block]):
            if item[0] == "Observations":
                record(block, i, col, model.nobs, f"{dv} n")
            elif item[0] == "Adj. R-squared":
                record(block, i, col, model.rsquared_adj, f"{dv} adjusted R2")

    locations = {TRUST:3, **dict(zip(controls, range(5,23,2)))}
    for col, y in enumerate(["exceed_ext","top_quartile","long_delay_30d","ln_delay"],1):
        estimate(1,m,y,col,[TRUST],locations)
        if col <= 3:
            estimate(2,m,y,col,[TRUST],locations,marginal=True)
        estimate(3,m[~m.year.isin([2008,2009,2020,2021])],y,col,[TRUST],locations)
    components = ["CREDIBILITY","TIMELINESS","INTEGRITY"]
    for i, y in enumerate(["long_delay_30d","ln_delay"]):
        for j, features in enumerate([[v] for v in components]+[components]):
            estimate(4,m,y,4*i+j+1,features,{key:3+2*components.index(key) for key in features})
        for block, moderator in enumerate(["TRANSP_DATE","CONSISTENCY","big4","large","first_nt_filer",
                                            "repeat","post","negative_roa","low_altz"],8):
            start = 3 if block in (8,10) else 2
            keys = [TRUST,moderator,"interaction"] if moderator!="post" else [TRUST,"interaction"]
            frame = m.assign(interaction=m[TRUST]*m[moderator])
            estimate(block,frame,y,i+1,keys,{name:start+2*j for j,name in enumerate(keys)})
    if car is not None:
        trim(car, FIN)
        for k, w in enumerate([5,7,10,15,20,25,30],1):
            y = f"car_neg{w}to{w}_v"
            sub = car[[y,TRUST]].dropna()
            record(5,k,1,100*sub[y].mean(),y + " pct mean",stats.ttest_1samp(sub[y],0).pvalue)
            record(5,k,2,len(sub),y + " n")
            record(5,k,3,sub[y].sem(),y + " naive SE")
            high = sub[TRUST] > car[TRUST].median()
            a, b = sub.loc[~high,y], sub.loc[high,y]
            for j,v in enumerate([a.mean(),b.mean(),b.mean()-a.mean()],1):
                record(6,2*k-1,j,100*v,y + " median groups pct")
            estimate(7,car,y,k,[TRUST],locations)
    pd.DataFrame(rows).to_csv(out / "manuscript_candidate_checks.csv",index=False)
