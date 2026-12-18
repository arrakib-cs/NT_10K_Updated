"""Synthetic fixtures only. Rule correctness does not imply semantic validity."""
import json
from datetime import date

import pandas as pd
import pytest

from src.features.annotations import FIELDS, LABELS, agreement, check_sheet, prepare_packets, score_annotations
from src.features.legacy_text import legacy_basic
from src.features.narrative import FEATURES, METRICS, clean, date_candidate, extract, load_lm


def analyze(raw):
    return extract(raw, date(2024, 3, 31), {})


def test_clean_retains_material_content_and_does_not_join_paragraphs():
    raw = ('<p>We shall <em>not</em> file&nbsp;before May 3, 2024.</p><p>If the €1,<b>500</b>.25'
           ' &amp; 5% test fails,\u00a0A\u0301 &lt; B.</p><script>fake</script><style>fake</style>')
    assert clean(raw) == "We shall not file before May 3, 2024. If the €1,500.25 & 5% test fails, Á < B."


@pytest.mark.parametrize(("raw","state"), [
    (" \t","missing"), ("<p>123</p>", "no_words"), ("<style>hidden","parse_failure"), ("See attached.", "placeholder")])
def test_unknown_is_not_zero(raw, state):
    row, spans = analyze(raw)
    assert row["narrative_status"] == state and not spans
    assert all(row[name] is None for name in METRICS)
    assert analyze("A short statement.")[0]["reason_audit"] == 0


def test_multilabel_details_and_exact_unicode_offsets():
    row, spans = analyze("<p>Acme LLP’s audit found a material weakness and a $1,234.50 impairment. "
                         "A hurricane disrupted the merger. The audit is substantially complete.</p>")
    assert all(row["reason_"+k] == 1 for k in ["audit","accounting","control","transaction","external"])
    assert row["reason_legal"] == 0
    assert row["detail_count"] == row["organization_count"] == row["milestone_count"] == 1
    assert row["sentence_count"] == 3
    assert all(row["narrative_clean"][start:end] == quote for _, start, end, quote in spans)
    assert [q for name, _, _, q in spans if name == "detail_count"] == ["$1,234.50"]


def test_lm_positive_membership_overlap_and_coverage(tmp_path):
    path = tmp_path / "lm.csv"
    path.write_text("Word,Positive,Negative,Uncertainty,Strong_Modal\n"
                    "GAIN,2009,0,0,0\nLOSS,-2020,2009,2010,0\nWILL,0,0,0,2009\n", encoding="utf8")
    terms = load_lm(path)
    row, _ = extract("GAIN, gain. Will loss follow?", None, terms)
    assert row["word_count"] == 5 and row["words_per_sentence"] == 2.5
    assert row["lm_positive_share"] == .4 and row["lexicon_coverage"] == .8
    assert row["lm_negative_share"] == row["lm_uncertainty_share"] == row["lm_strong_modal_share"] == .2
    assert not set(sum(FEATURES.values(), [])) & {"repeated_text_retrospective", "candidate_filing_date"}


@pytest.mark.parametrize(("raw","status"),[
    ("We do not expect to file by April 15, 2024.", "negated"),
    ("We will file by 2024-04-12 if the audit is complete.", "conditional"),
    ("We plan to file by April 12.", "incomplete_or_invalid"),
    ("We plan to file by 04/31/2024.", "incomplete_or_invalid"),
    ("We intend to file by 03/15/2024.", "past_date"),
    ("We expect to file by April 2, 2024. We expect to file by April 5, 2024.", "multiple_targets"),
    ("We expect to file within 15 calendar days.", "relative_only"),
    ("We plan to file Form 10-Q on April 3, 2024.", "other_report"),
    ("Our year ended on December 31, 2023.", "no_predicate_match"),
    ("We expect to file the report for year ended December 31, 2023.", "no_date_link")])
def test_withhold_ambiguous_or_unlinked_dates(raw, status):
    row, _ = analyze(raw)
    assert row["candidate_date_status"] == status
    assert row["candidate_filing_date"] is None


def test_positive_date_link_is_provisional():
    row, _ = analyze("We anticipate filing the annual report for December 31, 2023 on or before Apr. 15, 2024.")
    assert row["candidate_filing_date"] == "2024-04-15"
    assert row["candidate_date_status"] == "unverified_date" and row["date_count"] == 2
    assert date_candidate("2/29/24") is None
    assert date_candidate("2024-02-29") == date(2024,2,29)
    assert extract("We will file by March 31, 2024.", None, {})[0]["candidate_date_status"] == "unknown_notice"


def test_archive_numerical_conventions_are_separate():
    old = legacy_basic("GAIN! 65%")
    assert old["word_count"] == 2 and old["sentence_count"] == 0 and old["numerical_density"] == 50
    assert analyze("GAIN! 65%")[0]["word_count"] == 1


def test_blind_packets_keep_duplicate_text_and_firms_together(tmp_path):
    raw = pd.DataFrame(dict(source_record_id=["1","2","3"], gvkey=["A","A","B"], FILE_DATE=["3/31/2024"]*3,
                            NARRATIVE_TEXT=["We audit.", "Shared text.", "Shared text."], DelayDays=[5,99,200]))
    f = pd.DataFrame([analyze(t)[0] for t in raw.NARRATIVE_TEXT])
    f["source_record_id"] = raw.source_record_id
    counts = prepare_packets(raw, f, tmp_path, 5)
    assert list(counts.values()) == [3]
    key = pd.read_csv(tmp_path / "nlp_private_key.csv")
    assert key.group.nunique() == 1
    packet = next(tmp_path.glob("nlp_blind_*.jsonl"))
    for line in packet.read_text(encoding="utf8").splitlines():
        assert set(json.loads(line)) == {"notice","raw","clean","blind_id"}


def test_annotation_agreement_abstentions_and_blind_validation(tmp_path):
    scores = agreement(pd.Series(["0","1","U","1"]),pd.Series(["0","0","0","1"]))
    assert scores["scored"] == 3 and scores["kappa"] == pytest.approx(.4)
    assert agreement(pd.Series(["0"]),pd.Series(["0"]))["kappa"] is None
    papers, audit, interim = [tmp_path / name for name in ["data/external/annotations","output/audit","data/interim"]]
    for folder in (papers, audit, interim):
        folder.mkdir(parents=True)
    text = "An audit is pending."
    pd.DataFrame([dict(source_record_id="1",blind_id="xyz",partition="validation")]).to_csv(
        audit/"nlp_private_key.csv", index=False)
    pd.DataFrame([dict(source_record_id="1", **analyze(text)[0])]).to_csv(interim/"07_narrative.csv", index=False)
    for name in ("coder_a","coder_b","adjudicated"):
        sheet = pd.DataFrame([["xyz",name,label,"1","3","8","audit","",""] if label=="reason_audit"
                              else ["xyz",name,label,"0","","","","",""] for label in LABELS], columns=FIELDS)
        sheet.to_csv(papers / f"{name}.csv", index=False)
    result = score_annotations(tmp_path)
    assert result.loc[result.label.eq("reason_audit"),"tp"].eq(1).all()
    sheet.loc[sheet.label.eq("reason_audit"),"start"] = "2"
    with pytest.raises(ValueError, match="offsets"):
        check_sheet(sheet, {"xyz":text})
