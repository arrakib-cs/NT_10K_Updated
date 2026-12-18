"""Content-addressed, human-reviewed local evidence. No lookup by name or ticker."""
import json
import re
from datetime import date, datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
from src.utils.core import ROOT, digest, require, strings, save, AUDIT

BASE=ROOT/'data/external/validated/records'
SCHEMAS={
 'identity':'gvkey cik valid_from valid_to source_name sec_name proof_kind proof_sha256 name_proof_sha256 reviewer',
 'decisions':'source_record_id notice_accession annual_accession decision notice_sha256 annual_sha256 proof_sha256 reviewer',
 'deadlines':'source_record_id notice_accession filer period_end eligible relief_due statutory_due effective_due extended_due status_sha256 calendar_sha256 eligibility_sha256 relief_sha256 reviewer',
 'observation':'source_record_id notice_accession observed_through competing_type competing_date complete_since_notice proof_sha256 reviewer',
 'commitments':'source_record_id notice_accession blind_id commitment_date disclosed_at revision_status proof_sha256 reviewer',
 'securities':'gvkey cik security_id valid_from valid_to proof_sha256 reviewer',
 'market_events':'source_record_id notice_accession security_id public_at session proof_sha256 reviewer',
 'sessions':'session open_utc close_utc',
 'returns':'security_id session total_return',
 'factors':'session market rf mkt_rf smb hml'
}
FORMS={'10-K','10KSB','10-K405','10KSB40'}
HEX=re.compile('[0-9a-f]{64}')
ACC=re.compile(r'[0-9]{10}-[0-9]{2}-[0-9]{6}')


def day(s):
    require(isinstance(s,str) and re.fullmatch('[0-9]{4}-[0-9]{2}-[0-9]{2}',s), 'Expected ISO day')
    return date.fromisoformat(s)


def instant(s):
    require(isinstance(s,str) and re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:\d\d)',s),
            'Expected zoned ISO timestamp')
    stamp=datetime.fromisoformat(s)
    return stamp.astimezone(timezone.utc)


def cik(s):
    require(isinstance(s,str) and re.fullmatch('[0-9]{1,10}',s) and int(s)>0, 'Invalid CIK')
    return s.zfill(10)


def bundle(folder=BASE):
    """Every input table has an attestation and frozen hash; every citation resolves locally."""
    data={k:pd.DataFrame(columns=v.split()) for k,v in SCHEMAS.items()}
    if not folder.exists() or not any(folder.iterdir()):
        return data
    manifest=json.loads((folder/'manifest.json').read_text(encoding='utf-8-sig'))
    require(manifest.get('version')==1 and manifest.get('reviewed') is True and
            str(manifest.get('reviewer') or '').strip(), 'Unsigned records manifest')
    asof=instant(manifest['reviewed_at'])
    require(asof<=datetime.now(timezone.utc),'Future review timestamp')
    local_day=asof.astimezone(ZoneInfo('America/New_York')).date()
    expected=manifest['files']
    require(set(expected)=={p.name for p in folder.iterdir() if p.name not in {'manifest.json','evidence'}},
            'Unlisted or missing records file')
    checked=set()
    for file,meta in expected.items():
        key=Path(file).stem
        require(key in SCHEMAS and file==key+'.csv' and str(meta.get('source') or '').strip() and
                digest(folder/file)==meta['sha256'], 'Unknown or changed evidence table')
        frame=strings(folder/file)
        require(list(frame)==SCHEMAS[key].split(),f'Schema drift: {key}')
        if 'source_record_id' in frame:
            require(frame.source_record_id.is_unique and frame.source_record_id.str.fullmatch('[1-9][0-9]*').all(),key+' duplicate or blank ID')
        for field in frame:
            if field in {'annual_accession','annual_sha256','competing_date','relief_due','extended_due'}:
                continue
            require(frame[field].str.strip().ne('').all(),f'Incomplete evidence: {key}.{field}')
        for field in [k for k in frame if k.endswith('_sha256') and k not in {'annual_sha256','notice_sha256'}]:
            for h in set(frame[field])-checked:
                require(HEX.fullmatch(h) and digest(folder/'evidence'/h)==h,'Missing or invalid proof fingerprint')
                checked.add(h)
        if 'cik' in frame:
            frame['cik']=frame.cik.map(cik)
        for field in ['valid_from','valid_to','period_end','session','observed_through','statutory_due','effective_due']:
            if field in frame:
                frame[field].map(day)
        if 'valid_to' in frame:
            require(frame.valid_from.le(frame.valid_to).all(),'Inverted mapping interval')
        if 'notice_accession' in frame:
            require(frame.notice_accession.str.fullmatch(ACC).all() and frame.notice_accession.is_unique,
                    'Malformed or repeated notice accession')
        if 'observed_through' in frame:
            require(frame.observed_through.map(day).lt(local_day).all(),'Follow-up exceeds last fully reviewed day')
        if 'session' in frame:
            require(frame.session.map(day).le(local_day).all(),'Session after review')
        for field in ('public_at','disclosed_at','close_utc'):
            if field in frame:
                require(frame[field].map(instant).le(asof).all(),'Timestamp after review')
        frame.attrs['reviewed_at']=asof
        data[key]=frame
    return data


def templates():
    for k,v in SCHEMAS.items():
        save(pd.DataFrame(columns=v.split()),AUDIT/'contracts'/f'{k}.csv')
    save(dict(version=1,reviewed=False,reviewer='',reviewed_at='',files={k+'.csv':dict(sha256='',source='') for k in SCHEMAS}),
         AUDIT/'contracts/manifest.example.json')
