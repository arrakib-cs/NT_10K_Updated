"""Independent calculations. No production estimation, prediction or metrics imports."""
import numpy as np
import pandas as pd
from scipy import sparse
from scipy.sparse.linalg import splu
from scipy.special import expit, stdtr, stdtrit
from scipy.stats import rankdata

from src.utils.core import require, KEY, EVENTS, TABLES, AUDIT

CUE = "filing_expectation"
BASE = [CUE, "reason_accounting", "reason_audit", "log_words", "repeat_filer"]
Y = "provisional_over_15"


def prepare():
    d = pd.read_csv(EVENTS, dtype={"gvkey":str},low_memory=False)
    require(d[KEY].is_unique and d.FORM_FKEY.str.upper().str.strip().eq("NT 10-K").all(),"Candidate keys or forms")
    def parse(key):
        return pd.to_datetime(d[key],format="%m/%d/%Y" if key=="FILE_DATE" else "%d-%b-%y")
    d["nt"],d["report"],d["actual"],d["due"] = map(parse,["FILE_DATE","PE_DATE_NUM","AC_FILE_DATE","StatDeadline"])
    d["notice_year"] = d.nt.dt.year
    delay = (d.actual-d.due).dt.days
    form = d.AC_FORM_FKEY.str.upper().str.strip()
    valid = (~d.duplicated(["gvkey","report"],False) & ~d.duplicated(["gvkey","actual"],False)
             & d.gvkey.notna() & form.isin(["10-K","10KSB","10-K405","10KSB40"]) &
             (d.nt>=d.report) & (d.actual>=d.nt) & (delay>=0) & delay.eq(d.DelayDays))
    forecast = valid & d.actual.gt(d.nt) & (d.nt-d.due).dt.days.le(15)
    require(valid.eq(d.eligible_econometrics).all() and forecast.eq(d.eligible_prediction).all(),
            "Independent eligibility disagrees")
    require(d.loc[valid,Y].eq(delay[valid].gt(15)).all(),"Proxy differs from dates")
    d[Y] = delay.gt(15).astype(float).where(valid)
    d["provided_delay"] = delay
    d["log_words"] = np.log1p(d.word_count)
    d["expect_x_repeat"] = d[CUE]*d.repeat_filer
    d["over30"] = delay.gt(30).astype(int)
    d["log_delay"] = np.log1p(delay.where(valid))
    d["provisional_resolution_days"] = (d.actual-d.nt).dt.days
    d["missing_text"] = d.narrative_status.ne("ok").astype(int)
    due = np.busday_offset(d.due.to_numpy(dtype="datetime64[D]"),0,roll="forward")
    extended = np.busday_offset(due+np.timedelta64(15,"D"),0,roll="forward")
    d["weekend_adjusted_proxy"] = d.actual.gt(extended).astype(int)
    return d


def design(d, terms, effects):
    """Change coding reference. Include explicit sparse firm indicators when requested."""
    blocks = [sparse.csr_matrix(d[terms].to_numpy(float)),sparse.csr_matrix(np.ones((len(d),1)))]
    for col in effects:
        require(d[col].notna().all(),"Missing fixed effect")
        levels,idx = np.unique(d[col],return_inverse=True)
        dummy = sparse.csr_matrix((np.ones(len(d)),(np.arange(len(d)),idx)),shape=(len(d),len(levels)))
        blocks.append(dummy[:,:-1])
    return sparse.hstack(blocks,format="csr")


def solve(x,y,method):
    """Newton score equations, returning the information factorization and residual."""
    if method not in ("logit","PPML"):
        h = splu((x.T@x).tocsc())
        b = h.solve(x.T@y)
        return b,h,y-x@b
    b = np.zeros(x.shape[1])
    if method=="PPML":
        b[:] = splu((x.T@x).tocsc()).solve(x.T@np.full(len(y),np.log(y.mean())))
    for _ in range(100):
        eta = x@b
        mu = expit(eta) if method=="logit" else np.exp(eta)
        w = mu*(1-mu) if method=="logit" else mu
        h = splu((x.T@x.multiply(w[:,None])).tocsc())
        delta = h.solve(x.T@(y-mu))
        if max(abs(delta))<1e-10:
            return b,h,y-mu
        b += delta/max(1.,np.max(abs(x@delta))/2)
    raise ValueError("Independent GLM failed to converge")


def variance(influence,labels,k):
    _,groups = np.unique(labels,return_inverse=True,axis=0)
    totals = np.bincount(groups,weights=influence)
    n,g = len(groups),len(totals)
    require(n>k and g>1,"Invalid residual or cluster degrees of freedom")
    return float(totals@totals*g/(g-1)*(n-1)/(n-k))


def probability_change(x,b):
    # Evaluate both extreme settings of the first binary cue, on the observed covariate mix.
    baseline = x[:,1:]@b[1:]
    return np.mean(expit(baseline+b[0])-expit(baseline))


def report(d,terms,effects,method,outcome,requested):
    x = design(d,terms,effects)
    y = d[outcome].to_numpy(float)
    b,h,res = solve(x,y,method)
    firm = pd.factorize(d.gvkey)[0]
    year = d.notice_year.to_numpy(int)
    df = d.gvkey.nunique()-1 if method!="two_way" else min(d.gvkey.nunique(),d.notice_year.nunique())-1
    rows = []
    for key in requested:
        v = np.zeros(len(b))
        if key=="average_probability_contrast":
            require(terms[0]==CUE, "Expectation must be first")
            est = probability_change(x,b)
            for j in range(len(b)):
                step = np.zeros(len(b))
                step[j] = 1e-5
                v[j] = (probability_change(x,b+step)-probability_change(x,b-step))/2e-5
        else:
            for item in ([CUE,"expect_x_repeat"] if key=="expectation_repeat_total" else [key]):
                v[terms.index(item)] = 1.
            est = v@b
        influence = (x@h.solve(v))*res
        var = variance(influence,firm,len(b))
        if method=="two_way":
            var += variance(influence,year,len(b))-variance(influence,np.c_[firm,year],len(b))
        se = np.sqrt(var) if var>0 else np.nan
        p = 2*stdtr(df,-abs(est/se))
        width = stdtrit(df,.975)*se
        rows.append(dict(term=key,n=len(d),firms=d.gvkey.nunique(),df=df,estimate=est,se=se,
            lower=est-width,upper=est+width,p=p,stars="*"*sum(p<t for t in [.10,.05,.01])))
    return rows


def holm(p):
    valid = p.dropna().sort_values()
    return (valid*np.arange(len(valid),0,-1)).cummax().clip(upper=1).reindex(p.index)


def reproduce(d):
    ref = pd.read_csv(TABLES/"12_estimates.csv",keep_default_na=False)
    ledger = pd.read_csv(AUDIT/"12_estimation_ids.csv")
    valid = d[d.eligible_econometrics==1].copy()
    restrictions = dict(within_year_delay=valid.provided_delay.le(365),
        ordinary_only=valid.annual_class.eq("ordinary"), historical_only=valid.annual_class.eq("historical"),
        exclude_crises=~valid.notice_year.isin([2008,2009,2020,2021]),
        pre_acceleration=valid.report<"2003-12-15",
        phase_in=valid.report.between("2003-12-15","2006-12-14"),
        later_period=valid.report>="2006-12-15",forecast_eligible=valid.eligible_prediction.eq(1))
    rows = []
    for name, group in ref.groupby("spec",sort=False):
        first = group.iloc[0]
        terms = first.design.split(" + ")
        effects = first.fixed_effects.split("+")
        sub = valid.loc[restrictions[name]].copy() if name in restrictions else valid.copy()
        if name=="missing_indicator":
            sub.loc[sub.missing_text==1,BASE[:-1]] = 0.
        sub = sub.dropna(subset=terms+[first.outcome,"gvkey","notice_year"])
        if name=="firm_year":
            sub = sub[sub.groupby("gvkey")[KEY].transform("size")>1]
        expected = ledger.loc[ledger.spec.eq(name),KEY]
        require(len(expected)==len(sub) and set(expected)==set(sub[KEY]),f"Sample differs: {name}")
        for values in report(sub,terms,effects,first.model,first.outcome,group.term):
            rows.append(dict(spec=name,**values))
    out = pd.DataFrame(rows)
    out["p_holm"] = holm(out.p)
    for col in ["term","spec","n","firms","df","stars"]:
        require(out[col].equals(ref[col]),"Reference mismatch for "+col)
    for col in ["estimate","se","lower","upper","p","p_holm"]:
        expected = pd.to_numeric(ref[col].replace("",np.nan))
        out[col+"_error"] = abs(out[col]-expected)
        require(np.allclose(out[col],expected,atol=1e-7,rtol=1e-8,equal_nan=True),f"Replication mismatch in {col}")
    return out


def metrics(y,p):
    """Compute both PR integrals by exact threshold group, and AUC by ranks."""
    pos = y==1
    sizes = np.bincount(y,minlength=2)
    n0,n1 = sizes
    require(min(sizes)>0 and np.isfinite(p).all() and ((0<=p)&(p<=1)).all(),"Invalid evaluation sample")
    rank = (rankdata(p)[pos].sum()-n1*(n1+1)/2)/(n1*n0)
    _,ix = np.unique(-p,return_inverse=True)
    hits = np.bincount(ix,weights=y)
    precision = hits.cumsum()/np.bincount(ix).cumsum()
    pr_auc = hits@((precision+np.r_[1,precision[:-1]])/2)/n1
    ap = hits@precision/n1
    tn,fp,fn,tp = np.bincount(y*2+(p>=.5),minlength=4)
    q = np.clip(p,np.finfo(float).eps,1-np.finfo(float).eps)
    return dict(roc_auc=rank,pr_auc=pr_auc,average_precision=ap,n=len(y),prevalence=n1/len(y),
        balanced_accuracy=(tn/n0+tp/n1)/2,accuracy=(tn+tp)/len(y),precision=tp/max(tp+fp,1),
        specificity=tn/n0,recall=tp/n1,f1=2*tp/(2*tp+fp+fn),brier=np.mean((y-p)**2),
        log_loss=-np.mean(np.log(np.where(pos,q,1-q))),tn=tn,fp=fp,fn=fn,tp=tp)


def audit_forecasts(d):
    rows = []
    frame = d[d.eligible_prediction.eq(1)]
    for label, start in [("",2020),("earlier_",2016),("unseen_",2020)]:
        folder = TABLES/"ml"
        pred = pd.read_csv(folder/("earlier_predictions.csv" if start==2016 else "predictions.csv"),
                           dtype={"gvkey":str},float_precision="round_trip")
        train = frame[(frame.nt.dt.year<start)&(frame.actual.dt.year<start)]
        test = frame[frame.nt.dt.year>=start]
        if start==2016:
            test = test[(test.notice_year<2020)&(test.actual.dt.year<2020)]
        if label=="unseen_":
            test = test[~test.gvkey.isin(train.gvkey)]
            pred = pred[~pred.gvkey.isin(train.gvkey)]
        require(pred[KEY].is_unique and set(test[KEY])==set(pred[KEY]),"Holdout IDs differ")
        expected = test.set_index(KEY).loc[pred[KEY]]
        require((expected[Y].values==pred[Y].values).all() and (expected.gvkey.values==pred.gvkey.values).all(),
                "Prediction key mismatch")
        require(np.allclose(train[Y].mean(),pred.Prior_Constant,atol=1e-12,rtol=0),"Maturity filter differs")
        reported = pd.read_csv(folder/(label+"metrics.csv"))
        for row in reported.itertuples():
            check = metrics(pred[Y].to_numpy(int),pred[row.model].to_numpy(float))
            check["firms"] = pred.gvkey.nunique()
            error = max(abs(x-getattr(row,k)) for k,x in check.items())
            require(error<1e-10,"Forecast metrics disagree")
            rows.append(dict(model=row.model,period=row.period,max_error=error,**check))
    return pd.DataFrame(rows)



def label_bounds(weights,y):
    """Exact fixed-design coefficient range under at most k binary outcome errors."""
    delta = weights*(1-2*y)
    point = float(weights@y)
    changes = np.sort(delta)
    return (point+np.r_[0,np.minimum(changes,0).cumsum()],
            point+np.r_[0,np.maximum(changes[::-1],0).cumsum()])


def sensitivity(d):
    observed = d.dropna(subset=BASE)
    base = observed[observed.eligible_econometrics.eq(1)].copy()
    scenarios = pd.read_csv(AUDIT/"deadlines/scenarios.csv").set_index(KEY,verify_integrity=True).loc[base[KEY]]
    require((scenarios.supplied_actual.values==base.provided_actual_date.values).all(),"Calendar input mismatch")
    base["calendar"] = base.actual.gt(pd.to_datetime(scenarios.scenario_extension_if_eligible).values).astype(int)
    base["calendar_changed"] = base.calendar.ne(base[Y])
    base["resolution15"] = base.provisional_resolution_days.gt(15).astype(int)
    base["calendar_quarter"] = base.nt.dt.to_period("Q").astype(str)
    def scenario(frame,label,outcome=Y,effects=("notice_year","ff12"),method="OLS"):
        row = report(frame,BASE,effects,method,outcome,[CUE])[0]
        return dict(scenario=label,prevalence=frame[outcome].mean(),**row)
    rows = [
        scenario(base,"Supplied threshold"),
        scenario(base,"Firm and year clusters",method="two_way"),
        scenario(base,"Quarter fixed effects",effects=("calendar_quarter","ff12")),
        scenario(base,"Calendar screen","calendar"),
        scenario(base,"After notice >15 days","resolution15"),
        scenario(base[base.eligible_prediction.eq(1)&base.nt.lt(base.provisional_cutoff)],"Before cutoff, filing later"),
        scenario(base[base.provided_delay.le(365)],"Within one year"),
    ]
    for flag,label in [(0,"First observed"),(1,"Repeat")]:
        sample=base[base.repeat_filer.eq(flag)]
        row=report(sample,BASE[:-1],["notice_year","ff12"],"OLS",Y,[CUE])[0]
        rows.append(dict(scenario=label,prevalence=sample[Y].mean(),**row))
    omit = [dict(omitted_year=int(year),**scenario(base[base.notice_year.ne(year)],"Omit year"))
            for year in sorted(base.notice_year.unique())]
    selection = []
    for (cue,repeat), group in observed.groupby([CUE,"repeat_filer"]):
        n, known = len(group), group[Y].count()
        positives = group[Y].sum()
        selection.append(dict(cue=int(cue),repeat=int(repeat),n=n,linked=known,
            held_out=n-known,selected_fraction=known/n,observed_positive=positives/known,
            lower=positives/n,upper=(positives+n-known)/n))
    groups = [observed[observed[CUE].eq(i)] for i in (0,1)]
    low = [g[Y].sum()/len(g) for g in groups]
    high = [x+g[Y].isna().mean() for x,g in zip(low,groups)]
    stats = dict(unadjusted_selection_gap_bounds=[low[1]-high[0],high[1]-low[0]],
        n_observed_text=len(observed),n_complete=len(base),calendar_changes=int(base.calendar_changed.sum()))
    stress = []
    for scenario_name,frame,outcome in [("Supplied threshold",base,Y),("Calendar screen",base,"calendar")]:
        x = design(frame,BASE,["notice_year","ff12"]).toarray()
        y = frame[outcome].to_numpy()
        weights = np.linalg.solve(x.T@x,x.T)
        for j,term in enumerate(BASE[:3]):
            minimum, maximum = label_bounds(weights[j],y)
            crossing = np.flatnonzero((minimum<=0)&(maximum>=0))
            for rate in [0,.005,.01,.025,.05,.10]:
                k = int(rate*len(y))
                stress.append(dict(scenario=scenario_name,term=term,max_error_rate=rate,k=k,
                    estimate=minimum[0],low=minimum[k],high=maximum[k],
                    first_zero_crossing=int(crossing[0]) if len(crossing) else None))
    return dict(sensitivity=pd.DataFrame(rows),omit_year=pd.DataFrame(omit),selection=pd.DataFrame(selection),
                misclassification=pd.DataFrame(stress)),stats