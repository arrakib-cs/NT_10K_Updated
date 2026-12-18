"""Artificial rows only."""
from importlib import import_module
import numpy as np
import pandas as pd
import pytest

s = import_module('scripts.17_selection')


def frames():
    src, archive = [], []
    for i in range(12):
        issuer, stamp = f'F{i%4}', f'2019-01-0{1+i//4}'
        src.append(dict(source_record_id=str(i), gvkey=issuer, FORM_FKEY='NT 10-K', notice_date=stamp,
                        cusip8=issuer, provided_delay='2', repeat_filer='0', word_count='10',
                        notice_year='2019', filing_expectation='1', provided_actual_date='2019-01-04'))
        archive.append(dict(gvkey=issuer, FILE_DATE=stamp, cusip8=issuer, cusip=issuer, delay_days='2',
                            date=stamp, permno=issuer, **{k: str((i-2)/100) for k in s.WINDOWS}))
    return pd.DataFrame(src),pd.DataFrame(archive)


def test_selection_support_and_timing():
    d,a = frames()
    a.loc[0,'car_neg30to30_v']=''
    a.loc[1,'cusip']='wrong'
    a.loc[2,'delay_days']='3'
    a.loc[3,'date']='2019-01-03'
    m = s.matched(d,a)
    assert m.included.sum()==9
    diagnostics, tab = s.analyze(m)
    assert diagnostics.linked_n.eq(9).all() and diagnostics.other_n.eq(3).all()
    assert tab.loc[tab.scope.eq('common'),'n'].eq(8).all()
    assert tab.loc[tab.scope.eq('report_later') & tab.window.eq(s.SHORT),'n'].item()==5
    assert tab.loc[tab.p.notna(),'holm'].ge(tab.p.dropna()).all()


def test_two_way_clusters_and_degenerate_slice():
    d,a = frames()
    m = s.matched(d,a)
    r = s.cluster_mean(m,s.SHORT)
    assert r['mean']==pytest.approx(.035) and r['firms']==4 and r['dates']==3
    v = r['se_date']**2 + r['se_firm']**2 - m[s.SHORT].var()/len(m)
    assert r['se_two_way'] == pytest.approx(np.sqrt(v))
    assert s.cluster_mean(m.iloc[:4],s.SHORT)['p'] is None


def test_inexact_key_or_wrong_form():
    d,a = frames()
    with pytest.raises(ValueError):
        s.matched(d,pd.concat([a,a.iloc[:1]]))
    with pytest.raises(ValueError):
        s.matched(d.assign(FORM_FKEY='NT 10-Q'),a)
    dupe = pd.concat([d,d.iloc[:1].assign(source_record_id='13')])
    assert len(s.matched(dupe,a))==11
