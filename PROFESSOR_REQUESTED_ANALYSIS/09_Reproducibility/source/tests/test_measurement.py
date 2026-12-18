"""Fabricated notices for software validation only. No dependencies on the study extract."""
import numpy as np
import pandas as pd
import pytest

from src.features.measurement import (ITEMS, compare_weights, extra_spans, history, map_evidence,
                                      raw_map, shingles)
from src.features.measurement_validation import design, evaluation, metrics, planning
from src.features.narrative import REASONS, clean


def event(key, firm="a", day="2019-03-01", period="2018-12-31", text="Annual sales growth was three percent",
          issuer="a", **override):
    fields = dict(source_record_id=key, gvkey=firm, notice_date=day, report_period=period,
                  narrative_status="ok", narrative_clean=text, verified_cik=issuer, notice_accession=key,
                  statutory_delay="", regulatory_breach="", commitment_breach="", legal_available_date="",
                  commitment_available_date="", outcome_available_date="", **{k:"0" for k in REASONS})
    return {**fields, **override}


def test_raw_offsets_and_trace():
    raw = "<p>Audit\n\t $5 &amp; <i>tax</i></p><script>ignore</script> + &#86;AT"
    clean_text = clean(raw)
    offsets = raw_map(raw, clean_text)
    for s, expected in [("&", "&amp;"), ("tax", "tax"), ("VAT", "&#86;AT")]:
        p = clean_text.index(s)
        assert raw[offsets[p][0]:offsets[p+len(s)-1][1]] == expected
    assert raw_map(raw, clean_text + " wrong") is None
    source = pd.DataFrame([event("a", text=clean_text, NARRATIVE_TEXT=raw)])
    hits = pd.DataFrame([dict(source_record_id="a",variable="topic",start=0,end=5,quote="Audit")])
    review = hits.iloc[:0].rename(columns={"variable":"measure"})
    ledger, _ = map_evidence(source, hits, review)
    assert raw[ledger.iloc[0].raw_start:ledger.iloc[0].raw_end]=="Audit"
    with pytest.raises(ValueError,match="offset"):
        map_evidence(source, hits.assign(start=1), review)


def test_filing_scope():
    text = "We may need financing. Our management will file within 15 calendar days."
    hits = list(extra_spans(text))
    assert all(text[a:b] == word for _,a,b,word in hits)
    assert {v[0] for v in hits} == {"accountability", "categorical_plan", "plan_with_rule_language"}
    assert shingles("a 2017 filing has been completed") == shingles("a 2024 filing has been completed")
    assert not shingles("additional time to audit")


def test_text_time_and_prior_clocks():
    rows = [event("i", statutory_delay="23", outcome_available_date="2020-04-01", regulatory_breach="1",
                  legal_available_date="2020-03-01", commitment_breach="0", commitment_available_date="2019-06-01"),
            event("k", day="2020-03-01", period="2019-12-31", reason_audit="1"),
            event("j", firm="b", issuer="b"),
            event("l", day="2021-03-01", period="2020-12-31")]
    f = history(pd.DataFrame(rows)).set_index("source_record_id")
    assert pd.isna(f.loc["i","cross_firm_share"]) and pd.isna(f.loc["j","cross_firm_share"])
    assert f.loc["k","previous_jaccard"]==1 and f.loc["k","cross_firm_share"]==1
    assert f.loc["k","changed_topics"]==1 and f.loc["k","new_topics"]==1
    assert f.loc["k","legal_n_all"]==0 and f.loc["k","delay_n_all"]==0
    assert f.loc["k","commitment_n_all"]==1 and f.loc["k","commitment_mean_all"]==0
    assert f.loc["l","legal_mean_all"]==1 and f.loc["l","delay_decay_365"]==pytest.approx(23)
    assert f.loc["l","delay_n_365"]==0 and f.loc["l","delay_n_1095"]==1
    past = history(pd.DataFrame(rows[:-1])).set_index("source_record_id")
    pd.testing.assert_frame_equal(past.fillna(""), f.loc[past.index].fillna(""), check_dtype=False)


def test_same_period_duplicates_and_cik_changes():
    a = event("a", commitment_available_date="2019-03-02", commitment_breach="0")
    b = event("b", day="2020-01-01",period="2019-12-31",issuer="b")
    r = history(pd.DataFrame([a, b])).iloc[-1]
    assert r.commitment_n_all==0 and pd.isna(r.commitment_mean_all)
    r = history(pd.DataFrame([a, event("c"),{**b, "verified_cik":"a"}])).iloc[-1]
    assert r.ambiguous_periods==1 and r.commitment_n_all==0 and pd.isna(r.previous_jaccard)
    assert history(pd.DataFrame([a,{**b, "report_period":a["report_period"]}])).iloc[-1].prior_periods==0


def sampling_frame():
    return pd.DataFrame([dict(source_record_id=str(i), blind_id=str(i), group=str(i//2),
                              partition="pilot" if i<20 else "validation",
                              notice_date="2010-01-01" if i<20 else "2021-01-01", word_count="50",
                              pit_log_assets="", repeat_filer=str(i%2), ff12="synthetic",
                              narrative_status="ok", filing_expectation="1", filing_negation="0",
                              filing_dated="0", filing_conditional="0", filing_relative="0", boilerplate_count="0",
                              **{k:"0" for k in REASONS}, **{k: (i>>j)%2 for j,k in enumerate(ITEMS)})
                         for i in range(60)])


def test_pre_cutoff_fit_and_missing():
    d = sampling_frame()
    d.loc[21, ITEMS] = np.nan
    d.loc[21, "narrative_status"] = "missing"
    result, comparisons, pca = compare_weights(d)
    assert pca["training_n"]==20 and pca["comparison_n"]==39
    assert result.loc[21].drop(labels=["source_record_id"]).isna().all()
    assert result.cue_fraction[3]==.5 and result.domain_fraction[3]==.5
    assert len(comparisons)==6
    d.loc[22:, ITEMS] = 0
    assert pca == compare_weights(d)[2]
    with pytest.raises(ValueError,match="Cross-component"):
        compare_weights(d.assign(group="overlap"))


def test_validation_draw_and_probabilities():
    d = sampling_frame()
    calibration = pd.DataFrame({"blind_id":["0"]})
    selected, overview, strata = design(d, calibration, 41, 10)
    assert len(selected)==10 and selected.group.nunique()==10
    assert selected.weight.eq(4).all() and selected.pi.eq(.25).all()
    assert overview.proposed.sum()==10 and set(selected.blind_id).isdisjoint(d.blind_id[:20])
    assert strata.loc[strata.dimension=="size","stratum"].tolist()==["unverified"]
    pd.testing.assert_frame_equal(selected,design(d.iloc[::-1], calibration,41,10)[0])
    assert evaluation(d, selected, {"validated_n":0},pd.DataFrame(),41)[0].empty
    with pytest.raises(ValueError):
        design(d, pd.DataFrame({"blind_id":["33"]}), 41, 10)


def test_weighted_abstention_precision_and_power():
    x = np.array(["1","1","0","0","U"])
    y = np.array(["1","0","1","0","1"])
    weights = np.array([[1.,2.,1.,1.,5.]])
    stats = metrics(x,y,weights)
    assert stats["precision"]==pytest.approx(1/3) and stats["recall"]==.5
    assert stats["assessable"]==.5 and stats["agreement"]==.4
    assert np.isnan(metrics(np.array(["U"]),np.array(["1"]), np.ones((1,1)))["f1"])
    with pytest.raises(ValueError):
        metrics(x,y,-weights)
    size,power = planning(385,1000)
    assert size.loc[size.half_width.eq(.05),"independent_denominator"].eq(385).all()
    assert (power.attained_size<=power.alpha+1e-12).all() and (power.attained_power>=.8).all()
