import io, json, zipfile
from importlib import import_module
import pytest
import pandas as pd
from scripts.public_factors import parse
from src.data.bulk import select, issuer
from test_sec_transport import index, block, ISSUER, SEG, ACC
from test_evidence import records
from scripts.sec_bulk import acquire


def zbytes(d):
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w') as z:
        for name,v in d.items():
            z.writestr(name,v if isinstance(v,str) else json.dumps(v))
    return b.getvalue()


def test_market_series_units():
    x=parse(zbytes({'test.csv':'Source\n,Mkt-RF,SMB,HML,RF\n19270108,0,0,0,0\n20191231,2,-3,0,0.2\n'}))
    assert len(x)==2 and x.market.iloc[1]==pytest.approx(.022) and x.smb.iloc[1]==pytest.approx(-.03)


@pytest.mark.parametrize('row',['20191229,1,2,3,4','20191231,-99.99,2,3,4','20191231,0,0,0,0\n20191231,1,1,1,1'])
def test_bad_factors(row):
    with pytest.raises(ValueError):parse(zbytes({'test.csv':',Mkt-RF,SMB,HML,RF\n'+row}))


def test_sec_bulk_archive_and_missing_history():
    data={'CIK'+ISSUER+'.json':index()}
    with zipfile.ZipFile(io.BytesIO(zbytes(data))) as z:
        items,names,complete=issuer(z,ISSUER,{},[])
        assert not complete and items[0]['history_complete']==False
    data[SEG]=block()
    with zipfile.ZipFile(io.BytesIO(zbytes(data))) as z:
        items,names,complete=issuer(z,ISSUER,{},[])
        assert len(items)==2 and complete and all(x['index_sha256'] for x in items)
        assert len(names)==2


def test_repeated_accession_or_inconsistent_arrays():
    with pytest.raises(ValueError):select(block(),ISSUER,'x','url',{ACC})
    with pytest.raises(ValueError):select(dict(block(),form=[]),ISSUER,'x','url',set())
    assert select(block(form='NT 10-Q'),ISSUER,'x','url',set())==[]


def test_bulk_contact_gate(tmp_path):
    with pytest.raises(ValueError):acquire('submissions','',tmp_path)


def test_vendor_lead_requires_two_filings_and_never_verifies():
    bridge=import_module('scripts.03_bridge')
    e,_,f,_,_,_=records()
    n=f.iloc[:1].assign(name='Synthetic Issuer')
    a=f.iloc[1:]
    u=n.assign(original_accession=a.accession.iloc[0],accepted_utc='2019-04-02T13:00:00Z',original_accepted_utc='2019-04-16T13:00:00Z')
    assert bridge.screen(e,n,a,u).status.iloc[0]=='name_date_only'
    e['provided_actual_date']='2019-04-16'
    assert bridge.screen(e,n,a,u).status.iloc[0]=='two_index_period_clock_lead'
    assert bridge.screen(e,n,a,u.assign(period='1999-12-31')).status.iloc[0]=='period_conflict'
    assert bridge.screen(e,n,pd.concat([a,a]),u).status.iloc[0]=='multiple_pairs'
