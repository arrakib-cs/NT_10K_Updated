from .common import *
import pytest,openpyxl,math
from collections import defaultdict
from functools import lru_cache
from itertools import zip_longest
@lru_cache(None)
def models():return {r['model']:r for r in read(FILES[0])}
def test_pinned_originals():pinned()
@pytest.mark.parametrize('k',FILES)
def test_preserve_csv(k):
    with zipfile.ZipFile(input_path(PROF)) as z:original=rows(z.read(k))
    corrected=read(k)
    for a,b in zip(original,corrected,strict=True):
        d=dict(b)
        assert 'threshold' not in d
        if 'policy' in a:
            assert d.pop(SEL)==models()[a['model']][SEL]
            d['threshold']=d.pop(ACT)
        else:
            assert d.pop(ACT)=='0.5'
            if 'threshold' in a:d['threshold']=d.pop(SEL)
        assert d==a
def test_threshold_counts():
    d=read(FILES[2]);m=models()
    assert len(m)==500 and len(d)==1000
    assert {(r['model'],r['policy']) for r in d}=={(k,j) for k in m for j in ['development','default']}
    for r in d:
        s=m[r['model']]
        assert r[ACT]==('0.5' if r['policy']=='default' else s[SEL])
        if r['policy']=='default':
            for k in 'tp tn fn fp'.split():assert int(s[k])==int(r[k])
def close(x,y):
    assert math.isclose(float(x),float(y),abs_tol=1e-10,rel_tol=1e-10),(x,y)
def check_predictions(row,data,threshold):
    counts=[0,0,0,0]
    for y,p in data:counts[2*y+int(p>=threshold)]+=1
    tn,fp,fn,tp=counts
    assert counts==[int(row[k]) for k in ['tn','fp','fn','tp']]
    close(row['recall'],tp/(tp+fn));close(row['specificity'],tn/(tn+fp))
    close(row['balanced_accuracy'],(tp/(tp+fn)+tn/(tn+fp))/2)
    close(row['accuracy'],(tn+tp)/len(data));close(row['f1'],2*tp/(2*tp+fp+fn))
    den=math.sqrt((tn+fn)*(tp+fp)*(tp+fn)*(tn+fp))
    if 'mcc' in row:close(row['mcc'],(tp*tn-fp*fn)/den if den else 0)
    if 'npv' in row and tn+fn:close(row['npv'],tn/(tn+fn))
    if tp+fp:close(row['precision'],tp/(tp+fp))
    else:assert row['precision'] in ('','0.0')
def test_both_rules_from_frozen_predictions():
    d=defaultdict(list)
    with (UP/'private/Final_Model_Predictions.csv').open(encoding='utf8') as f:
        for r in csv.DictReader(f):d[r['model']].append((int(r['y']),float(r['p'])))
    assert d.keys()==models().keys()
    for r in read(FILES[2])+read(FILES[0]):check_predictions(r,d[r['model']],float(r[ACT]))
def test_default_validation_from_frozen_folds():
    d=defaultdict(list)
    with (UP/'private/fold_predictions.csv').open(encoding='utf8') as f:
        for r in csv.DictReader(f):
            i=int(r['fold'])
            if i<3:d[r['model'],[2010,2013,2016][i]].append((int(r['y']),float(r['p'])))
    checked=0
    for row in read(FILES[3]):
        key=row['model'],int(row['origin'])
        if key in d:check_predictions(row,d[key],float(row[ACT]));checked+=1
        else:assert row['scope'] in ('cal','stack','V2full','current_common','newtext')
    assert checked==len(d)
    print(checked,'saved development vectors')
def test_all_excel_cells():
    checks={(r['workbook'],r['worksheet']):r for r in read(AU+'workbook_checks.csv')}
    assert len(checks)==95
    changed={(r['workbook'],r['sheet']) for r in read(AU+'threshold_worksheets.csv')}
    tested=set();total=0
    with zipfile.ZipFile(input_path(PROF)) as z:
        for k in z.namelist():
            if not k.endswith('.xlsx'):continue
            book=Path(k).name
            old=openpyxl.load_workbook(io.BytesIO(z.read(k)),read_only=True,data_only=True)
            new=openpyxl.load_workbook(OUT/k,read_only=True,data_only=True)
            assert old.sheetnames==new.sheetnames
            for name in new.sheetnames:
                key=book,name
                orig=old[name].iter_rows(min_row=4,values_only=True)
                fresh=new[name].iter_rows(min_row=4,values_only=True)
                h=next(orig);t=next(fresh)
                assert len(h)==len(set(h)) and len(t)==len(set(t))
                assert 'threshold' not in t
                if 'accuracy' in h or 'threshold' in h:tested.add(key)
                if 'accuracy' in h:assert ACT in t
                if 'threshold' in h:assert SEL in t
                n=0
                for v,w in zip(orig,fresh,strict=True):
                    n+=1
                    # Excel omits trailing empty cells in the worksheet XML.
                    assert len(v)<=len(h) and len(w)<=len(t)
                    a=dict(zip(h,v+(None,)*(len(h)-len(v)),strict=True));b=dict(zip(t,w+(None,)*(len(t)-len(w)),strict=True))
                    if 'policy' in a:
                        close(b.pop(SEL),models()[a['model']][SEL]);b['threshold']=b.pop(ACT)
                    else:
                        if 'accuracy' in a:assert b.pop(ACT)==.5
                        if 'threshold' in a:b['threshold']=b.pop(SEL)
                    assert a==b,(key,n)
                assert int(checks[key]['rows'])==n and int(checks[key]['cells'])==n*len(t)
                total+=n*len(t)
            old.close();new.close()
    assert tested==changed
    print(total,'corrected workbook cells')
def test_documents():
    with zipfile.ZipFile(input_path(PROF)) as z:
        for r in read(AU+'documents.csv'):
            k=next(k for k in z.namelist() if k.endswith('/'+r['file']))
            assert digest(OUT/k)==r['sha256']
            def tables(data):
                doc=ET.fromstring(parts(data)['word/document.xml'])
                return [[n.text for n in t.findall('.//{*}t')] for t in doc.findall('.//{*}tbl')],''.join(doc.itertext())
            orig,_=tables(z.read(k));now,text=tables((OUT/k).read_bytes())
            for t in orig:assert t in now
            if r['file'][:2] in ('01','02','08','09','11'):
                assert 'default threshold of 0.5' in text and 'development-selected' in text
            if r['file'][:2] in ('02','08'):
                assert any('0.286814' in t and '34.85%' in t and '70.27%' in t and '63.06%' in t for t in now)
def test_figure_values():
    for r in read(AU+'figures.csv'):
        for ext in ('png','svg'):assert digest(OUT/'14_Figures'/(r['figure']+'.'+ext))==r[ext]
    t=' '.join(ET.parse(OUT/'14_Figures/14_decisions.svg').getroot().itertext())
    assert all(s in t for s in ['Development-selected','0.286814','34.85%','0.5','Default','0.00%'])
def test_unchanged_research():
    changed=set(FILES+[AU+k+'.csv' for k in ['workbook_checks','figures','documents','word_checks']])
    with zipfile.ZipFile(input_path(PROF)) as z:
        for k in z.namelist():
            if k in changed or k in ['verify.py','START_HERE.md',REP+'Evidence_guide.md','INVENTORY.csv','SHA256.json','14_Figures/14_decisions.svg','14_Figures/14_decisions.png'] or k.endswith(('.xlsx','.docx')):continue
            assert (OUT/k).read_bytes()==z.read(k),k
