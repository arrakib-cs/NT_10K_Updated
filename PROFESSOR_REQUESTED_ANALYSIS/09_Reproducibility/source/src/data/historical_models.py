"""Historical replay of scripts 06–11. These estimators deliberately reproduce legacy defects.

Never import these functions into a forecasting, identification or corrected analysis stage.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression, LogisticRegressionCV
from sklearn.metrics import confusion_matrix, f1_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.preprocessing import StandardScaler
from xgboost import XGBClassifier

TRUST = "Trust_Score_EW"
CONTROLS = ["ln_at", "ROA1", "leverage2at", "tobQ", "firm_age", "big4"]
FACTORS = ["CREDIBILITY", "TRANSPARENCY", "TIMELINESS", "INTEGRITY"]
FIN = ["rd2at", "tobQ", "leverage2at", "Cash2at", "capx2at", "ROA1"]
FE = ("year", "ff12")


class Comparison:
    """Cell comparisons using fixed script row order and explicit archive rounding precision."""
    def __init__(self, source):
        self.source = source
        self.checks = []
        self.missing = set()
        self.tables = {}

    def add(self, table, i, values, precision=4):
        if table not in self.tables:
            p = self.source / (table + ".csv")
            if not p.is_file():
                self.missing.add(table)
                return
            self.tables[table] = pd.read_csv(p, keep_default_na=False)
        saved = self.tables[table]
        for field, value in values.items():
            ref = saved.iloc[i].get(field, "") if i < len(saved) else ""
            try:
                ref = float(str(ref).replace(",", ""))
            except ValueError:
                ref = np.nan
            decimals = 0 if field in ("N", "N_test", "N_train") else precision
            self.checks.append(dict(table=table, data_row=i+1, field=field, archive=ref, replay=value,
                                    decimals=decimals, agrees=bool(np.isclose(
                                        ref, np.round(value, decimals), rtol=0, atol=1e-11))))


def trim(frame, names):
    for name in names:
        s = frame[name]
        frame[name] = s.clip(*s.quantile([.01, .99]))


def design(d, outcome, regressors, fixed=FE):
    s = d[[outcome, "gvkey", *regressors, *fixed]].dropna()
    X = s[regressors].astype(float)
    for name in fixed:
        X = X.join(pd.get_dummies(s[name], prefix=name, drop_first=True, dtype=float))
    return s, sm.add_constant(X, has_constant="add")


def fit(d, outcome="ln_delay", features=(TRUST,), controls=CONTROLS, fixed=FE, clustered=True):
    s, X = design(d, outcome, list(features) + list(controls), fixed)
    model = sm.OLS(s[outcome], X)
    if not clustered:
        return model.fit()
    return model.fit(cov_type="cluster", cov_kwds={"groups": s.gvkey})


def term(model, name=TRUST, with_r2=False):
    values = dict(Beta=model.params[name], SE=model.bse[name], P=model.pvalues[name], N=int(model.nobs))
    if with_r2:
        values["R2"] = model.rsquared
    return values


def descriptives(d, audit):
    dependence = ["delay_days", "delay_dum", "long_delay_30d", "ln_delay"]
    comps = [TRUST, "CREDIBILITY", "CONSISTENCY"]
    others = ["word_count", "numerical_density", "LNTA", "ROA1", "leverage2at", "tobQ",
              "Cash2at", "capx2at", "rd2at", "firm_age", "big4"]
    for table, outcomes, factors in [
        ("table1_summary_stats", [*dependence, "exceed_ext", "long_delay_30d"],
         [*comps, "NARRATIVE_COMPLEXITY", "TIMELINESS", "INTEGRITY"]),
        ("TABLE_1_Summary_Statistics", dependence, [*comps, "TRANSPARENCY", "TIMELINESS", "INTEGRITY", "NARRATIVE_COMPLEXITY"]),
    ]:
        columns = [None, *outcomes, None, *factors, None, *others[:2], None, *others[2:]]
        for i, col in enumerate(columns):
            if col:
                s = d[col]
                audit.add(table, i, dict(N=s.count(), Mean=s.mean(), Median=s.median(), Std=s.std(),
                                         Min=s.min(), P25=s.quantile(.25), P75=s.quantile(.75), Max=s.max()), 3)
    names = [TRUST, "delay_days", "ln_delay", "CREDIBILITY", "CONSISTENCY", "TIMELINESS", "INTEGRITY",
             "NARRATIVE_COMPLEXITY", "LNTA", "ROA1", "leverage2at", "tobQ"]
    labels = ["Trust Score", "Delay Days", "ln(Delay)", "Credibility", "Consistency", "Timeliness", "Integrity",
              "Narr. Complexity", "Log(Assets)", "ROA", "Leverage", "Tobin's Q"]
    matrix = d[names].rename(columns=dict(zip(names, labels))).corr()
    for table, cols in [("TABLE_2_Correlations", labels), ("correlation_matrix", [labels[i] for i in [0,1,2,3,7,5,8,9,10,11]])]:
        for i, col in enumerate(cols):
            audit.add(table, i, matrix.loc[col, cols].to_dict(), 3)
    for group in ["year", "ff12"]:
        by = d.groupby(group).agg(N=(TRUST, "count"), Trust_Mean=(TRUST, "mean"), Delay_Mean=("delay_days", "mean"),
                                  Trust_Std=(TRUST, "std"), Delay_Median=("delay_days", "median"))
        if group == "ff12":
            by = by[["N","Trust_Mean","Delay_Mean"]].round(3).sort_values("Trust_Mean", ascending=False)
        for i, (key, entry) in enumerate(by.iterrows()):
            audit.add("trust_by_year" if group == "year" else "trust_by_industry", i, {group:key, **entry}, 3)
    score, delay = d[TRUST], d.delay_days
    high, early = score.gt(score.median()), delay.le(delay.median())
    short, long = score[delay.le(5)], score[delay.gt(30)]
    consistency = [high.eq(early).mean(), early[high].mean(), high[early].mean(),
                   (score.gt(score.quantile(.75)) & delay.gt(delay.quantile(.75))).mean()*100,
                   short.mean(), long.mean(), short.mean()-long.mean(), stats.ttest_ind(short, long).pvalue]
    for i, value in enumerate(consistency):
        audit.add("consistency_analysis", i, dict(Value=value), {3:2,7:4}.get(i,3))


def archived_ols(d, audit):
    trim(d, FIN)
    for i, dv in enumerate(["delay_days_w", "ln_delay", "delay_days_w", "long_delay_30d"]):
        model = fit(d[d.delay_days_w.gt(0)] if i == 2 else d, dv)
        audit.add("table3_main_results", i, term(model, with_r2=True))
    for i, dv in enumerate(["exceed_ext", "long_delay_30d"]):
        audit.add("table4_robustness", i, term(fit(d, dv)))
    for i, comp in enumerate(["CREDIBILITY", "CONSISTENCY", "NARRATIVE_COMPLEXITY", "TIMELINESS", "INTEGRITY"]):
        audit.add("table5_components", i, term(fit(d, features=[comp]), comp, True))
    restricted, full = fit(d, features=[]), fit(d)
    delta = full.rsquared - restricted.rsquared
    for i, model in enumerate([restricted, full]):
        audit.add("incremental_r2", i, dict(R2=model.rsquared, N=model.nobs))
    audit.add("incremental_r2", 1, {"Delta_R2":delta})
    archived_f = delta / ((1 - full.rsquared) / (full.nobs - len(CONTROLS) - 2))
    audit.add("incremental_r2", 1, {"F_stat":archived_f}, 3)
    # 07's helper adds every control on all rows, including "FE only".
    for i in range(len(CONTROLS)+2):
        last = i == len(CONTROLS)+1
        audit.add("benchmark_r2", i, dict(R2=full.rsquared if last else restricted.rsquared,
                                         Delta_R2=delta if last else 0.))
    cols = ["ln_delay", TRUST, *CONTROLS]
    within = d[[*cols, "gvkey", "year"]].dropna().copy()
    within[cols] -= within.groupby("gvkey")[cols].transform("mean")
    audit.add("table_firm_fe", 0, term(fit(within, fixed=("year",))))
    d["interaction"] = d[TRUST] * d.TRANSPARENCY
    terms = [TRUST, "TRANSPARENCY", "interaction"]
    moderation = fit(d, features=terms)
    for i, key in enumerate(terms):
        audit.add("transparency_moderator", i, dict(Beta=moderation.params[key], P=moderation.pvalues[key]))
    audit.add("transparency_moderator", 3, {"Beta":moderation.nobs})
    audit.add("transparency_moderator", 4, {"Beta":moderation.rsquared})
    block = ["TIMELINESS", "CREDIBILITY", "CONSISTENCY", "INTEGRITY"]
    joint = d.dropna(subset=block)
    reduced = fit(joint, features=block[:1])
    audit.add("timeliness_decomposition", 0, dict(Beta_TIMELINESS=reduced.params["TIMELINESS"], R2=reduced.rsquared))
    audit.add("timeliness_decomposition", 1, dict(R2=fit(joint, features=block).rsquared))
    b = full.params[TRUST]
    audit.add("economic_magnitude", 0, {"Beta":b, "Median_delay":d.delay_days.median()})
    audit.add("economic_magnitude", 0, {"1SD_pct_reduction":100*(1-np.exp(b*d[TRUST].std())),
                                        "IQR_pct_reduction":100*(1-np.exp(b*(d[TRUST].quantile(.75)-d[TRUST].quantile(.25))))}, 2)
    for i, sample in enumerate([d, d[d.year<2010], d[d.year>=2010], d[d.year<2015], d[d.year>=2015],
                                d[d.year<2004], d[d.year>=2004]]):
        row = term(fit(sample, fixed=("year",)))
        audit.add("subsample_analysis", i, row)
        if i >= 5:
            audit.add("sox_natural_experiment", i-5, row)
    for i, (code, sub) in enumerate(d.groupby("ff12")):
        audit.add("industry_heterogeneity", i, {"FF12":code, **term(fit(sub, fixed=("year",)))})


def archived_placebos(d, audit, out):
    """Script 09b's unrestricted historical permutation, computed via partial projection."""
    trim(d, ["ln_at", "ROA1", "leverage2at", "tobQ"])
    base = d.dropna(subset=[TRUST, "gvkey", "year", "delay_days", *CONTROLS]).copy()
    base.ff12 = base.ff12.fillna(d.ff12.mode().iloc[0])
    result = fit(base)
    table = "placebo_heterogeneity"
    audit.add(table, 0, {"Beta":result.params[TRUST], "P_parametric":result.pvalues[TRUST]})
    s, X = design(base, "ln_delay", CONTROLS)
    q, _ = np.linalg.qr(X.to_numpy())
    y, trust = s.ln_delay.to_numpy(), base.loc[s.index, TRUST].to_numpy()
    residual = y - q @ (q.T @ y)
    random = np.random.RandomState(42)
    draws = []
    for _ in range(1000):
        x = trust[random.choice(len(s), len(s), replace=False)]
        z = x - q @ (q.T @ x)
        draws.append(abs((z @ residual) / (z @ z)))
    p = np.mean(np.asarray(draws) >= abs(result.params[TRUST]))
    audit.add(table, 0, {"P_empirical":p})
    ref = pd.read_csv(audit.source / "placebo_permutation_dist.csv").perm_beta
    pd.DataFrame({"absolute_beta":draws, "archived":ref, "within_1e_8":np.isclose(
        draws, ref, atol=1e-8, rtol=0)}).to_csv(out / "historical_permutations.csv", index=False)
    future = d[["gvkey", "year", TRUST]].copy()
    future.year -= 1
    lead = d.drop(columns=TRUST).merge(future, on=["gvkey", "year"], how="inner", validate="1:1")
    fake = base.copy()
    rng = np.random.RandomState(123)
    for _, group in base.groupby(["ff12","year"]):
        fake.loc[group.index, TRUST] = rng.permutation(group[TRUST].to_numpy())
    for i, frame in enumerate([lead, fake], 1):
        model = fit(frame)
        audit.add(table, i, dict(Beta=model.params[TRUST], P=model.pvalues[TRUST]))
    for i, dv in enumerate(["delay_dum", "delay_days"], 3):
        model = fit(base, TRUST, [dv])
        audit.add(table, i, dict(Beta=model.params[dv], P=model.pvalues[dv]))
    for i, threshold in enumerate([15, 30, 60, 90], 5):
        model = fit(base.assign(target=base.delay_days.gt(threshold).astype(int)), "target")
        audit.add(table, i, dict(Beta=model.params[TRUST], P=model.pvalues[TRUST]))
    d["cons"] = d.CONSISTENCY.fillna(.5)
    d["cons_repeat"] = d.cons * d.nt_count.gt(1)
    mod = fit(d, features=[TRUST, "cons", "cons_repeat"])
    for i, key in enumerate(["cons", "cons_repeat"]):
        row = dict(Beta=mod.params[key], P=mod.pvalues[key])
        audit.add("consistency_interaction", i, row)
        if i == 1:
            audit.add(table, 9, row)
    for i, features in enumerate([["CREDIBILITY", "INTEGRITY"], ["CREDIBILITY", "TIMELINESS", "INTEGRITY"]]):
        components = d[features]
        avg = ((components-components.min())/(components.max()-components.min())).mean(axis=1)
        model = fit(d.assign(alt=(avg-avg.min())/(avg.max()-avg.min())), features=["alt"])
        row = dict(Beta=model.params["alt"], P=model.pvalues["alt"])
        audit.add(table, i+10, row)
        audit.add("timeliness_sensitivity", i, {**row, "N":model.nobs, "R2":model.rsquared})
    for i, indicator in enumerate([base.ln_at.le(base.ln_at.median()), base.big4.eq(1),
                                   base.first_nt_filer.eq(1), base.ROA1.le(base.ROA1.median())]):
        for k, mask in enumerate([indicator, ~indicator]):
            controls = CONTROLS[:-1] if i == 1 else CONTROLS
            result = term(fit(base[mask], controls=controls))
            audit.add(table, 12+2*i+k, {v:result[v] for v in ["Beta","P","N"]})
            row = dict(beta=result["Beta"], SE=result["SE"], p=result["P"], N=result["N"])
            audit.add("heterogeneity_combined", 2*i+k, row)
            if i >= 2:
                audit.add(["heterogeneity_nt_filer","heterogeneity_distress"][i-2], k, row)


def archived_market(car, audit, out):
    """Read stored aggregates only. No underlying daily abnormal returns are inferred."""
    controls = ["ROA1", "tobQ", "leverage2at", "Cash2at", "capx2at", "LNTA", "big4", "firm_age"]
    trim(car, controls[:3])
    iqr = car[TRUST].quantile(.75) - car[TRUST].quantile(.25)
    table = []
    for i, (weight, width) in enumerate([("v",1), ("v",2), ("v",5), ("v",10), ("e",1), ("e",5)]):
        key = f"car_neg{width}to{width}_{weight}"
        s = car[key].dropna()
        t, p = stats.ttest_1samp(s, 0)
        audit.add("event_study_overall", i, dict(Mean_CAR=s.mean(), N=len(s)), 5)
        audit.add("event_study_overall", i, dict(Mean_CAR_pct=100*s.mean(), t_stat=t), 3)
        audit.add("event_study_overall", i, dict(p_value=p))
        if weight == "v":
            sub = car[[TRUST,key]].dropna()
            groups = pd.qcut(sub[TRUST], 3, labels=False)
            for g in range(3):
                vals = sub.loc[groups.eq(g),key]
                audit.add("event_study_by_tertile", i*3+g, dict(Mean_CAR=vals.mean(), N=len(vals)), 5)
                audit.add("event_study_by_tertile", i*3+g, dict(Mean_CAR_pct=100*vals.mean()), 3)
        fit08 = fit(car, key, controls=controls, fixed=("year",), clustered=False)
        for name in ["event_study_regressions", "TABLE_16_Event_Study"]:
            audit.add(name, i, dict(Beta_Trust=fit08.params[TRUST], SE=fit08.bse[TRUST]), 5)
            audit.add(name, i, dict(p=fit08.pvalues[TRUST], R2=fit08.rsquared, N=fit08.nobs,
                                    IQR_CAR_pct=100*fit08.params[TRUST]*iqr))
    for weight in ["v","e"]:
        for w in range(1,31):
            key = f"car_neg{w}to{w}_{weight}"
            sub = car[[TRUST,key]].dropna()
            groups = pd.qcut(sub[TRUST], 3, labels=False)
            high = sub[TRUST] > car[TRUST].median()
            for name, mask in [("all",sub[key].notna()), ("above_full_median",high), ("at_or_below_full_median",~high),
                               *[(f"tertile_{g+1}",groups.eq(g)) for g in range(3)]]:
                x = sub.loc[mask,key]
                table.append(dict(source=key, weighting=weight, half_window=w, subgroup=name, n=x.size,
                                  mean=x.mean(), naive_se=x.sem()))
    pd.DataFrame(table).to_csv(out / "archived_car_summaries.csv", index=False)


def classification(y, model, x):
    predicted = model.predict(x)
    prob = model.predict_proba(x)[:,1]
    tn,fp,fn,tp = confusion_matrix(y, predicted).ravel()
    return dict(AUC_ROC=roc_auc_score(y,prob), Accuracy=np.mean(y==predicted), Recall=tp/(tp+fn),
                Specificity=tn/(tn+fp), Precision=tp/(tp+fp), NPV=tn/(tn+fn), F1=f1_score(y,predicted))


def archived_ml(d, audit, out):
    """Script 10's contaminated model inputs, random split and fixed branches, for audit only."""
    trim(d, [*FIN, "ln_at"])
    joined = d.dropna(subset=[*FACTORS, *CONTROLS, "year", TRUST, "delay_days"])
    models = [fit(joined, "delay_days", terms, fixed=("year",)) for terms in [[], [TRUST], FACTORS]]
    for i, model in enumerate(models):
        delta = model.rsquared - models[0].rsquared
        audit.add("01_incremental_r2", i, dict(R2=model.rsquared, N=model.nobs, Delta_R2=delta))
        if i:
            k = [0, 1, len(FACTORS)][i]
            f = delta/k * model.df_resid/(1-model.rsquared)
            audit.add("01_incremental_r2", i, {"F":f}, 3)
            audit.add("01_incremental_r2", i, {"P":stats.f.sf(f, k, model.df_resid)})
    for i, key in enumerate(FACTORS):
        model = models[-1]
        audit.add("02_regression_main", i, dict(Coef=model.params[key], SE=model.bse[key], P=model.pvalues[key]))
    pc = PCA(n_components=1, svd_solver="full")
    d["pc"] = pc.fit_transform(d[FACTORS])[:,0]
    s, X = design(d,"delay_days",["pc", *CONTROLS],())
    m = sm.OLS(s.delay_days, X).fit(cov_type="HC1")
    audit.add("10_robustness_pca", 0, dict(Coef=m.params.pc, Pval=m.pvalues.pc, N=m.nobs))
    audit.add("10_robustness_pca", 0, dict(PC1_var_explained=pc.explained_variance_ratio_[0]), 3)
    X = joined[FACTORS + CONTROLS].to_numpy(dtype=float)
    rows = []
    for split in ["median_random", "median_post_2015", "30_random"]:
        y = joined["long_delay_30d" if split == "30_random" else "long_delay"].to_numpy()
        if split == "median_post_2015":
            train = np.where(joined.year.le(2015))[0]
            test = np.where(joined.year.gt(2015))[0]
        else:
            train, test = train_test_split(np.arange(len(y)), test_size=.20, stratify=y, random_state=42)
            # Historical 2015 experiment reuses the random split weight, another leakage channel.
            spw = float((y[train]==0).sum() / (y[train]==1).sum())
        scaled = StandardScaler().fit(X[train]).transform(X)
        models = {"LR":LogisticRegression(random_state=42, max_iter=2000, class_weight="balanced")}
        if split == "median_random":
            models["LASSO"] = LogisticRegressionCV(
                Cs=np.logspace(-3,2,20), cv=StratifiedKFold(5,shuffle=True,random_state=42),
                class_weight="balanced", penalty="l1", solver="saga", max_iter=5000,
                scoring="roc_auc", random_state=42, n_jobs=1)
        else:
            models["RF"] = RandomForestClassifier(n_estimators=500,max_depth=8,class_weight="balanced",
                                                   random_state=42, n_jobs=1)
            models["XGBoost"] = XGBClassifier(n_estimators=300, scale_pos_weight=spw,
                                               eval_metric="logloss", random_state=42, n_jobs=1)
        for i, (name, clf) in enumerate(models.items()):
            values = scaled if name in ("LR","LASSO") else X
            clf.fit(values[train],y[train])
            metrics = classification(y[test], clf, values[test])
            row = dict(split=split, model=name, N_train=len(train), N_test=len(test), **metrics)
            if split == "median_random":
                audit.add("05_performance_specB", i, metrics, 3)
                audit.add("06_performance_rankings", 3-i, metrics, 3)
                row["C"] = clf.C_[0] if name == "LASSO" else clf.C
                audit.add("04_hyperparameters", i, {"C":row["C"]})
            else:
                audit.add("09_time_split_oos", i+(3 if split=="30_random" else 0),
                          dict(N_train=len(train), N_test=len(test), **metrics), 3)
            rows.append(row)
        if split == "median_random":
            for k, key in enumerate(FACTORS):
                # The same unpenalized-by-L1 LR was labeled LR and LASSO in the source.
                for name, clf in [
                    ("LR", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42)),
                    ("RF", RandomForestClassifier(n_estimators=200,class_weight="balanced",random_state=42,n_jobs=1)),
                    ("XGBoost", XGBClassifier(n_estimators=200,scale_pos_weight=spw,eval_metric="logloss",random_state=42,n_jobs=1)),
                ]:
                    values = (scaled if name=="LR" else X)[:,[k]]
                    clf.fit(values[train], y[train])
                    metrics = classification(y[test], clf, values[test])
                    fields = {name:metrics["AUC_ROC"]}
                    if name == "LR":
                        fields["LASSO"] = metrics["AUC_ROC"]
                    audit.add("07_performance_specA", k, fields, 3)
                    rows.append(dict(split=split, model=name, input=key, N_train=len(train), N_test=len(test), **metrics))
    pd.DataFrame(rows).to_csv(out / "script10_historical_metrics.csv", index=False)


def reproduce_tables(score, clean, archive, out, manuscript):
    audit = Comparison(archive / "output/tables")
    d = score.copy()
    d["ln_at"] = np.log(d["at"].where(d["at"].gt(0)))
    descriptives(d, audit)
    archived_ols(d.copy(), audit)
    archived_placebos(d.copy(), audit, out)
    car_path = archive / "data/processed/car_data.csv"
    if car_path.is_file():
        car = pd.read_csv(car_path, low_memory=False)
        linked = car[["gvkey","year"]].merge(clean[["gvkey","year"]], how="left",
                                             validate="m:1", indicator=True)
        if linked._merge.eq("both").all():
            archived_market(car.copy(), audit, out)
        else:
            audit.missing.add("08 unmatched historical CAR records")
    else:
        audit.missing.add("08 car_data.csv")
    archived_ml(d.copy(), audit, out)
    figure_panels(d, out)
    from src.data.manuscript_replay import replay
    replay(d, clean, car if car_path.is_file() and linked._merge.eq("both").all() else None, out, manuscript)
    comparisons = pd.DataFrame(audit.checks)
    comparisons.to_csv(out / "table_cell_checks.csv", index=False)
    comparisons.groupby("table").agrees.agg(["sum","size"]).rename(columns={"sum":"agrees","size":"examined"}).to_csv(
        out / "table_check_summary.csv")
    return dict(tables=int(comparisons.table.nunique()), examined=len(comparisons),
                agreeing=int(comparisons.agrees.sum()), unavailable=sorted(audit.missing))


def figure_panels(d, out):
    """Re-express the numerical content of archived plots with explicit labels."""
    from matplotlib.figure import Figure

    score = d[TRUST]
    bins = d.groupby(pd.qcut(score,q=20,duplicates="drop"), observed=True).agg(
        mean_score=(TRUST,"mean"), mean_log=("ln_delay","mean"), n=(TRUST,"size"))
    bins.to_csv(out / "archived_score_bins.csv")
    deciles = d.assign(short=d.delay_days.le(d.delay_days.median())).groupby(
        pd.qcut(score,q=10,duplicates="drop"), observed=True).agg(
            mean_score=(TRUST,"mean"), short_share=("short","mean"), n=(TRUST,"size"))
    deciles.to_csv(out / "archived_score_deciles.csv")
    fig = Figure(figsize=(11,7), layout="constrained")
    axes = list(fig.subplots(2,2).flat)
    fig.suptitle("Historical diagnostics only  |  Unverified score and reported delays", fontsize=15)
    for j, (values, title) in enumerate([(score,"Stored score"), (d.ln_delay, "Log of one plus delay floored at zero")]):
        axes[j].hist(values,bins=50,color="#29757C")
        axes[j].set(xlabel=title,ylabel="Records")
    for j, (frame, field, title) in enumerate([(bins,"mean_log","Mean transformed delay"),
                                               (deciles,"short_share","Share at or below median delay")],2):
        axes[j].plot(frame.mean_score, frame[field], "o-", color="#8A4A1D")
        axes[j].set(xlabel=f"Mean score in {len(frame)} quantile groups",ylabel=title)
    for ax in axes:
        ax.spines[["right","top"]].set_visible(False)
    fig.savefig(out/"historical_diagnostics.png",dpi=160)
