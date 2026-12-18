"""Filing resolution from the notice date under verified follow-up only."""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from statsmodels.duration.hazard_regression import PHReg
from statsmodels.duration.survfunc import SurvfuncRight
from statsmodels.tools.sm_exceptions import ConvergenceWarning

from src.utils.core import AUDIT, CONFIG, EVENTS, TABLES, require, save

COLUMNS = ["FORM_FKEY", "gvkey", "event_id", "eligible_survival", "notice_date", "observation_end",
           "right_censored", "actual_filing_date", "verified_cik", "notice_accession", "annual_accession",
           "repeat_filer"]


def _binary(series):
    return series.astype("string").str.lower().map({"true": 1, "false": 0, "1": 1, "0": 0})


def risk_cohort(events):
    """Structural gates supplement, but cannot replace, verified linkage and complete coverage."""
    require(events.FORM_FKEY.str.strip().str.upper().eq("NT 10-K").fillna(False).all(), "Wrong notice type")
    eligible = _binary(events.eligible_survival)
    require(eligible.notna().all(), "Unknown survival eligibility")
    d = events.loc[eligible.eq(1), COLUMNS].copy().reset_index(drop=True)
    if d.empty:
        return d
    for name in ["event_id", "gvkey", "verified_cik", "notice_accession"]:
        require(d[name].fillna("").str.strip().ne("").all(), f"Missing {name}")
    require(d.event_id.is_unique and d.notice_accession.is_unique, "Duplicate notice or event")
    require(d.verified_cik.str.fullmatch(r"\d{1,10}").all() and d.verified_cik.astype(int).gt(0).all(),
            "Invalid CIK syntax")
    if "competing_event" in events:
        competing = _binary(events.loc[eligible.eq(1), "competing_event"])
        require(competing.eq(0).all(), "Competing event or unknown status requires a reviewed competing-risk design")
    censored = _binary(d.right_censored)
    require(censored.notna().all(), "Unknown censoring status")
    observed = censored.eq(0)
    actual_present = d.actual_filing_date.fillna("").str.strip().ne("")
    annual_present = d.annual_accession.fillna("").str.strip().ne("")
    require((actual_present == observed).all() and (annual_present == observed).all(),
            "Filing date or annual accession contradicts censoring")
    require(pd.concat([d.notice_accession, d.loc[observed, "annual_accession"]]).is_unique,
            "Reused accession")
    for field in ["notice_date", "observation_end", "actual_filing_date"]:
        d[field] = pd.to_datetime(d[field], format="%Y-%m-%d", errors="coerce")
    require(d.notice_date.notna().all() and d.observation_end.notna().all()
            and d.actual_filing_date.notna().eq(observed).all(), "Missing or invalid observation date")
    last = d.actual_filing_date.where(observed, d.observation_end)
    require(((d.notice_date <= last) & (last <= d.observation_end)).all(), "Invalid observation window")
    d["day"] = (last - d.notice_date).dt.days
    d["event"] = observed.astype(int)
    return d


def kaplan_meier(cohort):
    """Beginning-of-day risk sets. File before removing same-day censored cases."""
    require(not cohort.empty and cohort.day.ge(0).all() and cohort.event.isin([0,1]).all(),
            "Invalid risk data")
    risk = cohort.groupby("day", sort=True).event.agg(exits="size", filings="sum").reset_index()
    risk["censored"] = risk.exits - risk.filings
    risk["at_risk"] = len(cohort) - risk.exits.cumsum() + risk.exits
    risk["unresolved"] = (1 - risk.filings / risk.at_risk).cumprod()
    require((risk.exits <= risk.at_risk).all() and risk.exits.sum() == len(cohort), "Invalid risk set")
    if risk.filings.sum():
        reference = SurvfuncRight(cohort.day.to_numpy(), cohort.event.to_numpy())
        fail = risk.loc[risk.filings.gt(0)]
        require(np.array_equal(reference.surv_times, fail.day)
                and np.allclose(reference.surv_prob, fail.unresolved, atol=1e-12, rtol=0),
                "Kaplan-Meier calculation disagrees with statsmodels")
    return risk


def clustered_intervals(cohort, risk, seed, draws=999):
    """Firm bootstrap, all notices per sampled firm. No extension beyond observed support."""
    group = pd.factorize(cohort.gvkey)[0]
    nfirm = len(np.unique(group))
    require(nfirm >= 2, "Multiple firms required for clustered intervals")
    times = np.searchsorted(risk.day.to_numpy(), cohort.day.to_numpy())
    events = cohort.event.to_numpy()
    rng = np.random.default_rng(seed)
    samples = np.full((draws, len(risk)), np.nan)
    for i in range(draws):
        freq = np.bincount(rng.integers(0, nfirm, nfirm), minlength=nfirm)
        w = freq[group]
        n = np.bincount(times, weights=w)[::-1].cumsum()[::-1]
        d = np.bincount(times, weights=w * events)
        positive = n > 0
        samples[i, positive] = np.cumprod(1 - d[positive] / n[positive])
    supported = np.isfinite(samples).sum(axis=0)
    # Withhold intervals where some resamples lack any follow-up.
    risk = risk.assign(bootstrap_supported=supported, low_95=np.nan, high_95=np.nan)
    ok = supported == draws
    if ok.any():
        risk.loc[ok, ["low_95", "high_95"]] = np.quantile(samples[:, ok], [.025, .975], axis=0).T
    return risk


def repeat_cox(cohort):
    """Exploratory association of previously observed NT status with filing hazard."""
    event_days = cohort.loc[cohort.event.eq(1), "day"]
    require(event_days.nunique() >= 2, "Insufficient distinct observed filing times")
    # Censored cases leaving before the first filing cannot enter any partial likelihood term.
    d = cohort.loc[cohort.day.ge(event_days.min())].copy()
    x = _binary(d.repeat_filer)
    require(x.notna().all() and x[d.event.eq(1)].nunique() == 2 and d.gvkey.nunique() > 1,
            "Repeat-filing contrast or firm clusters unavailable")
    model = PHReg(d.day.to_numpy(), x.to_numpy(dtype=float)[:, None],
                  status=d.event.to_numpy(), ties="breslow", missing="raise")
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        with np.errstate(over="raise", invalid="raise", divide="raise"):
            fit = model.fit(groups=d.gvkey.to_numpy(), disp=False)
            beta, se = fit.params[0], fit.bse[0]
            hr, lower, upper = np.exp([beta, *fit.conf_int()[0]])
    require(np.isfinite([beta, se, hr, lower, upper, fit.pvalues[0]]).all() and se > 0,
            "Non-finite or degenerate hazard fit")
    residuals = d.loc[d.event.eq(1), ["event_id", "day", "gvkey"]].copy()
    residuals["schoenfeld_repeat"] = fit.schoenfeld_residuals[d.event.eq(1).to_numpy(), 0]
    require(np.isfinite(residuals.schoenfeld_repeat).all(), "Undefined event residual")
    trend = residuals.schoenfeld_repeat.corr(np.log1p(residuals.day))
    result = dict(term="repeat_filer", ties="Breslow", n=len(d), before_first_filing=len(cohort)-len(d),
                  firms=d.gvkey.nunique(), observed=len(event_days), log_hazard_ratio=beta, firm_cluster_se=se,
                  hazard_ratio=hr, hr_low_95=lower, hr_high_95=upper, p_value=fit.pvalues[0],
                  residual_logday_correlation=trend)
    return pd.DataFrame([result]), residuals


def run():
    from src.data.validated import VERIFIED
    from src.utils.core import digest
    import json
    lineage=json.loads((AUDIT/'10_validated.json').read_text())
    require(lineage['source_sha256']==digest(EVENTS) and lineage['panel_sha256']==digest(VERIFIED),
            'Rebuild the validated panel for this freeze')
    events = pd.read_csv(VERIFIED, dtype=str, keep_default_na=False,
                         usecols=lambda field: field in COLUMNS + ["competing_event"])
    cohort = risk_cohort(events)
    report = dict(competing_exits= lineage['competing'], candidate_rows=len(events), eligible=len(cohort),
                  missing_observation_end=int(events.observation_end.eq("").sum()),
                  unknown_censoring=int(_binary(events.right_censored).isna().sum()),
                  verified_actual_dates_populated=int(events.actual_filing_date.ne("").sum()),
                  outputs=[])
    if cohort.empty:
        report.update(status="BLOCKED_DATA_REQUIRED",
                      reason="No verified follow-up cohort. Need linked filings or documented observation "
                             "through censoring, including unresolved cases and competing-event review.",
                      km="not estimated", cox="not estimated")
    else:
        risk = kaplan_meier(cohort)
        report.update(status="EXPLORATORY", firms=cohort.gvkey.nunique(),
                      observed=int(cohort.event.sum()), censored=int((1-cohort.event).sum()),
                      km="cross-checked at filing times" if cohort.event.any() else "no observed filing")
        if report["firms"] > 1:
            risk = clustered_intervals(cohort, risk, CONFIG["seed"])
            report.update(seed=CONFIG["seed"], bootstrap_draws=999)
        save(risk, TABLES / "13_km.csv")
        report["outputs"].append("output/tables/13_km.csv")
        try:
            fit, residuals = repeat_cox(cohort)
        except (ValueError, FloatingPointError, np.linalg.LinAlgError, ConvergenceWarning) as exc:
            report.update(cox="not estimable", cox_reason=str(exc))
        else:
            save(fit, TABLES / "13_cox.csv")
            save(residuals, AUDIT / "13_schoenfeld.csv")
            report["outputs"].extend(["output/tables/13_cox.csv", "output/audit/13_schoenfeld.csv"])
            report.update(cox="exploratory, residual and censoring review required")
    save(report, AUDIT / "13_survival.json")
    print(report)
