"""Read-only, standard-library audit. python verify.py <zip>"""
from pathlib import Path
from zipfile import ZipFile
import collections,io,csv,json,hashlib,math,sys
from xml.etree import ElementTree as ET
def check(ok,why):
    if not ok:raise ValueError(why)
def verify(path):
    with ZipFile(path) as z:
        files=z.namelist()
        check(len({k.casefold() for k in files})==len(files) and z.testzip() is None,'duplicate or CRC')
        manifest=json.loads(z.read('SHA256.json'))
        check(set(files)==set(manifest)|{'SHA256.json'},'inventory')
        def rows(key):
            return list(csv.DictReader(io.StringIO(z.read(key).decode('utf-8-sig'))))
        for k,h in manifest.items():
            check(not k.startswith('/') and not any(j in k for j in ('..',':','\\','/private/','__pycache__')),'path')
            b=z.read(k);check(hashlib.sha256(b).hexdigest()==h,k)
            if k.endswith(('.xlsx','.docx')):
                with ZipFile(io.BytesIO(b)) as w:
                    check(w.testzip() is None,k)
                    for p in w.namelist():
                        if p.endswith('.xml'):ET.fromstring(w.read(p))
        for r in rows('INVENTORY.csv'):check(manifest[r['file']]==r['sha256'] and z.getinfo(r['file']).file_size==int(r['bytes']),'index')
        def same(a,b):check(math.isclose(float(a),float(b),abs_tol=1e-9),'recompute')
        m=rows('10_Machine_Learning/models.csv')
        models={r['model']:r for r in m};check(len(m)==len(models),'model identifiers')
        act='classification_metrics_threshold'
        sel='development_selected_threshold'
        seen=set()
        def metric_check(row):
            tn,fp,fn,tp=[int(row[k]) for k in ('tn','fp','fn','tp')]
            n=tn+fp+fn+tp
            check(tn+fp>0 and tp+fn>0,'class denominators')
            same(row['accuracy'],(tp+tn)/n)
            same(row['recall'],tp/(tp+fn))
            same(row['specificity'],tn/(tn+fp))
            same(row['balanced_accuracy'],(tp/(tp+fn)+tn/(tn+fp))/2)
            same(row['f1'],2*tp/(2*tp+fn+fp))
            if tp+fp or row['precision']:same(row['precision'],tp/(tp+fp) if tp+fp else 0)
            if 'mcc' in row:
                den=math.sqrt((tp+fp)*(tp+fn)*(tn+fp)*(tn+fn))
                same(row['mcc'],(tp*tn-fp*fn)/den if den else 0)
        for file in ('10_Machine_Learning/models.csv','10_Machine_Learning/selection.csv','10_Machine_Learning/validation.csv','17_Independent_Audit/archive_replay.csv'):
            for row in rows(file):
                check('threshold' not in row and row[act]=='0.5','default classification threshold')
                if file.endswith(('models.csv','selection.csv')):
                    check(0<=float(row[sel])<=1 and row[sel]==models[row['model']][sel],'development-selected threshold')
                metric_check(row)
        for row in rows('10_Machine_Learning/decisions.csv'):
            k=row['model'];policy=row['policy'];ref=models[k]
            check((k,policy) not in seen and policy in ('default','development'),'duplicate or invalid policy')
            seen.add((k,policy))
            check('threshold' not in row and row[sel]==ref[sel] and row[act]==('0.5' if policy=='default' else ref[sel]),'decision threshold')
            metric_check(row)
            same(int(row['tp'])+int(row['fn']),ref['positive'])
            same(int(row['tn'])+int(row['fp']),ref['negative'])
            if policy=='default':
                for key in ('tn','fp','fn','tp','recall','specificity','accuracy','balanced_accuracy','mcc','f1'):same(row[key],ref[key])
                same(row['precision'] or 0,ref['precision'])
        check(len(seen)==2*len(m),'missing decision rows')
        sums=collections.defaultdict(list)
        for v in rows('17_Independent_Audit/proof.csv'):sums[v['model']].append(v)
        for name,r in models.items():
            pos=neg=wins=ll=bs=0
            for j,v in enumerate(sums[name]):
                p=int(v['pos']);n=int(v['n']);check(n>=20 and 0<=p<=n and int(v['bin'])==j,'grouping')
                wins+=neg*p+float(v['within']);pos+=p;neg+=n-p
                ll+=float(v['log_loss']);bs+=float(v['brier'])
            tn,fp,fn,tp=[int(r[k]) for k in ('tn','fp','fn','tp')]
            for key,x in dict(n=pos+neg,positive=pos,negative=neg,roc_auc=wins/pos/neg,log_loss=ll/(pos+neg),brier=bs/(pos+neg),accuracy=(tn+tp)/(pos+neg),recall=tp/pos,specificity=tn/neg).items():same(r[key],x)
            check(tn+fp==neg and tp+fn==pos,'confusion')
        # Inspect the embedded Office files rather than trusting external workbook logs.
        expected={(r['workbook'],r['sheet']):int(r['rows']) for r in rows('17_Independent_Audit/threshold_worksheets.csv')}
        checked=set()
        touched=set()
        words=set()
        reg={r['file']:r['sha256'] for r in rows('17_Independent_Audit/documents.csv')}
        decisions={(v['model'],v['policy']):v for v in rows('10_Machine_Learning/decisions.csv')}
        def value(c):
            return c.findtext('.//{*}t') if c.get('t')=='inlineStr' else c.findtext('{*}v')
        def unpack(r):
            return {c.get('r').rstrip('0123456789'):value(c) for c in r}
        for path_in_zip in files:
            short=path_in_zip.rsplit('/',1)[-1]
            if path_in_zip.endswith('.docx'):
                data=z.read(path_in_zip)
                check(hashlib.sha256(data).hexdigest()==reg[short],short)
                if short[:2] in ('01','02','08','09','11'):
                    with ZipFile(io.BytesIO(data)) as doc:
                        content=' '.join(ET.fromstring(doc.read('word/document.xml')).itertext())
                        check(all(s in content for s in ('REPORTING V2','default threshold of 0.5','development-selected')),short)
                        if short[:2] in ('02','08'):
                            check(all(s in content for s in ('0.286814','34.85%','63.06%','70.27%')),short)
                        words.add(short)
            if not path_in_zip.endswith('.xlsx'):continue
            with ZipFile(io.BytesIO(z.read(path_in_zip))) as x:
                titles=ET.fromstring(x.read('xl/workbook.xml')).findall('.//{*}sheet')
                for j,sheet in enumerate(titles,1):
                    key=short,sheet.get('name')
                    xml=x.read('xl/worksheets/sheet%d.xml'%j)
                    check(b'<t>threshold</t>' not in xml,'ambiguous worksheet '+str(key))
                    if key not in expected:
                        check(b'<t>accuracy</t>' not in xml,'unlisted metric worksheet')
                        continue
                    block=ET.fromstring(xml).find('{*}sheetData')
                    fields={v:k for k,v in unpack(block[3]).items()}
                    check('Reporting V2' in unpack(block[0])['A'] and len(block)-4==expected[key],str(key))
                    check('0.5' in unpack(block[1])['A'] or 'Calibration' in unpack(block[1])['A'],'caption')
                    for line in list(block)[4:]:
                        vals=unpack(line)
                        if sel in fields:
                            model=vals[fields['model']]
                            same(vals[fields[sel]],models[model][sel])
                        if 'accuracy' in fields:
                            policy=vals.get(fields.get('policy'),'default')
                            cutoff=0.5 if policy=='default' else float(models[model][sel])
                            same(vals[fields[act]],cutoff)
                            if sel in fields:
                                reference=decisions[model,policy]
                                for field in ('tn','fp','fn','tp','accuracy','recall','specificity','f1','mcc'):
                                    same(vals[fields[field]],reference[field])
                    checked.add(key);touched.add(short)
        check(checked==set(expected) and len(checked)==23 and len(touched)==12 and len(words)==5,'V2 Office coverage')
        check('REPORTING V2' in z.read('START_HERE.md').decode().upper(),'version marker')
        check('default' in z.read('14_Figures/14_decisions.svg').decode().lower() and 'Development-selected' in z.read('14_Figures/14_decisions.svg').decode(),'figure labels')
        check(len(rows('INVENTORY.csv'))==len(manifest)-1,'inventory coverage')

        diffs=rows('12_Statistical_Tests/pairs.csv')
        for r in diffs:
            a,b=models[r['model']],models[r['reference']]
            check(all(a[k]==b[k] for k in ['train_hash','test_hash','positive','test']),'sample')
            same(float(a[r['metric']])-float(b[r['metric']]),r['delta'])
            check(int(r['valid'])>=2000 and float(r['lower'])<=float(r['upper']),'interval')
        tests=rows('17_Independent_Audit/tests.csv');check(all(v['status']=='passed' for v in tests),'tests')
        check(len(rows('17_Independent_Audit/issues.csv'))>=74,'audit')
        checks=rows('17_Independent_Audit/reporting_tests.csv')
        check(checks and all(t['status']=='passed' for t in checks),'reporting checks')
        return dict(workbooks=len(touched),worksheets=len(checked),reports=len(words),reporting_checks=len(checks),decisions=len(seen),file=path.name,bytes=path.stat().st_size,files=len(files),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),models=len(m),paired=len(diffs),archived_tests=len(tests))
if __name__=='__main__':print(verify(Path(sys.argv[1])))


