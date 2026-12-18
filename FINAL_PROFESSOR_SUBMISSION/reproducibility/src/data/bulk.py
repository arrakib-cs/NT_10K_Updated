"""Enrich the offline index intake with a hash-locked EDGAR nightly snapshot."""
import csv
import json
import zipfile
import re
from hashlib import sha256
from collections import Counter
from pathlib import Path
from datetime import date

from src.data.sec_stage import TABLES, names, normalized
from src.data.sec_transport import Target, cik, ACCESSION, fingerprint
from src.utils.core import digest, require, save
from scripts.sec_bulk import URLS

FORMS={'10-K','10-K405','10KSB','10KSB40','10-KT','10-KT405','10KT405','NT 10-K'}
EVIDENCE=FORMS|{x+'/A' for x in FORMS}


def select(data,identifier,source,location,seen):
    fields=['form','accessionNumber','filingDate','reportDate','acceptanceDateTime','primaryDocument']
    require(all(isinstance(data[k],list) for k in fields) and len({len(data[k]) for k in fields})==1,
            'Unequal arrays')
    selected=[]
    for form,acc,day,period,stamp,primary in zip(*(data[f] for f in fields),strict=True):
        require(acc not in seen and re.fullmatch(ACCESSION,acc),'Duplicate or invalid accession')
        seen.add(acc)
        kind=normalized(form)
        if kind not in EVIDENCE:continue
        date.fromisoformat(day)
        if period:date.fromisoformat(period)
        doc=Target('document',identifier+'/'+acc)
        selected.append(dict(cik=identifier,form=kind,accession=acc,period=period or '',filed=day,
             accepted_raw=stamp or '',primary_document=primary or '',source_sha256=source,
             source_url=location,document_url=doc.url,document_status='missing'))
    return selected


def member(z,name):
    info=z.getinfo(name)
    require(info.file_size<128*1024**2,'Member too large')
    data=z.read(info)
    return json.loads(data),sha256(data).hexdigest(),URLS['submissions']+'#'+name


def issuer(z,identifier,docs,issues):
    root='CIK'+identifier+'.json'
    index,sha,url=member(z,root)
    require(cik(index['cik'])==identifier,'Wrong issuer')
    aliases=list(names(index,Target('issuer',identifier),sha,issues))
    blocks=index['filings']
    seen=set()
    records=select(blocks['recent'],identifier,sha,url,seen)
    complete='files' in blocks
    for desc in blocks.get('files',[]):
        key=desc['name']
        try:
            require(Target('segment',key).key[3:13]==identifier,'Invalid segment')
            part,h,u=member(z,key)
            require(len(part['form'])==int(desc['filingCount']) and
                all(desc['filingFrom']<=d<=desc['filingTo'] for d in part['filingDate']),'Segment mismatch')
            records.extend(select(part,identifier,h,u,seen))
        except (KeyError,TypeError,ValueError,zipfile.BadZipFile) as e:
            complete=False
            issues.append(('segment',key,str(e),sha))
    for record in records:
        record.update(history_complete=complete,index_sha256=sha)
        original=docs.get((identifier,record['accession']))
        if original:
            record.update(document_period=original['period'],document_accepted_raw=original['accepted_raw'])
            if all(record[k] and record[k]==original[k] for k in ('form','period','filed','primary_document')):
                record.update(document_status='matched',document_sha256=original['source_sha256'],document_path=original['path'])
            else:
                record.update(document_status='conflict_or_incomplete')
    return records,aliases,complete


def read(out,stem):
    with (out/(stem+'.csv')).open(encoding='utf8',newline='') as f:
        yield from csv.DictReader(f)


def supplement(root):
    out=root/'output/audit/sec'
    path=root/'data/external/public/edgar/submissions.zip'
    summary=json.loads((out/'summary.json').read_text())
    stats=dict(issuers=0,annual_family_rows=0,complete=0,review=0,source='absent')
    if path.is_file():
        m=json.loads(path.with_suffix('.json').read_text())
        require(m['url']==URLS['submissions'] and m['sha256']==digest(path),'Invalid bulk snapshot')
        stats.update(source=m['sha256'],retrieved=m['end'])
        # Single-company sources take precedence, never mix two issuer histories.
        standalone={r['key'] for r in read(out,'sources') if r['kind']=='issuer' and r['selected']=='True'}
        ids={r['cik'] for r in read(out,'universe')}-standalone
        docs={(r['cik'],r['accession']):r for r in read(out,'documents')}
        issues=[]
        from contextlib import ExitStack
        with ExitStack() as stack:
            z=stack.enter_context(zipfile.ZipFile(path))
            files={k:csv.DictWriter(stack.enter_context((out/(k+'.csv')).open('a',encoding='utf8',newline='')),
                                      fieldnames=TABLES[k].split()) for k in ('filings','names','exceptions')}
            for identifier in sorted(ids):
                try:
                    rows,aliases,complete=issuer(z,identifier,docs,issues)
                except (KeyError,TypeError,ValueError,zipfile.BadZipFile,AttributeError) as e:
                    issues.append(('bulk',identifier,str(e),m['sha256']))
                    continue
                files['filings'].writerows(rows)
                files['names'].writerows(aliases)
                stats['issuers']+=1
                stats['annual_family_rows']+=len(rows)
                stats['complete']+=int(complete)
                summary['names']+=len(aliases)
                summary['documents_matched']+=sum(r['document_status']=='matched' for r in rows)
            files['exceptions'].writerows(dict(zip(TABLES['exceptions'].split(),i)) for i in issues)
        stats['review']=len(issues)
        stats['attempted']=len(ids)
        summary['history_complete_ciks']+=stats['complete']
        summary['filings']+=stats['annual_family_rows']
        summary['exceptions']+=len(issues)
        # Reconcile only after all single-filer and bulk histories are present.
        old=[r for r in read(out,'exceptions') if r['kind']!='reconciliation']
        indexed={(r['cik'],r['accession'],r['filed']):r['source_sha256'] for r in read(out,'universe')}
        reported={}
        annual=[]
        periods=set()
        for r in read(out,'filings'):
            key=(r['cik'],r['accession'],r['filed'])
            if r['form']=='NT 10-K' and '2000'<=r['filed'][:4]<='2024':
                reported[key]=r['source_sha256']
                if r['period']:periods.add((r['cik'],r['period']))
            if r['form'] in FORMS-{'NT 10-K'} and r['period']:
                annual.append((r['cik'],r['accession'],r['period']))
        for left,right,message in [(indexed,reported,'No same-date submissions notice'),(reported,indexed,'No same-date master notice')]:
            for key in sorted(left.keys()-right.keys()):
                old.append(dict(kind='reconciliation',reference='/'.join(key),reason=message,source_sha256=left[key]))
        with (out/'exceptions.csv').open('w',encoding='utf8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=TABLES['exceptions'].split())
            w.writeheader()
            w.writerows(old)
        summary['exceptions']=len(old)
        stats['index_submission_agreement']=len(indexed.keys()&reported.keys())
        stats['absent_in_submissions']=len(indexed.keys()-reported.keys())
        stats['absent_in_index']=len(reported.keys()-indexed.keys())
        needed={(c,a) for c,a,_ in set(indexed)|set(reported)}
        needed.update((c,a) for c,a,p in annual if (c,p) in periods)
        issuer_set={r['cik'] for r in read(out,'filings')}
        for kind,plan in [('issuer',[Target('issuer',i) for i in sorted(ids-issuer_set)]),
                          ('document',[Target('document',c+'/'+a) for c,a in sorted(needed-set(docs))])]:
            with (out/(kind+'_requests.csv')).open('w',encoding='utf8',newline='') as f:
                w=csv.DictWriter(f,fieldnames=['kind','key','url','max_bytes'])
                w.writeheader()
                w.writerows(t.record() for t in plan)
            summary['requests'][kind]={'count':len(plan),'sha256':fingerprint(plan)}
    summary['bulk']=stats
    save(summary,out/'summary.json')
    return summary
