"""Synthetic invariants only. Separate from reader judgments."""
from .language import *
BASE='The controller completed inventory testing.'
PLAN='We expect to file our annual report by May 4, 2022.'
CASES=[
('tax','We expect to file the tax return by May 4, 2022.','no filing'),
('auditor','We expect to file our annual report. The auditor will submit its review by May 4, 2022.','undated'),
('meeting','The auditor attended a meeting, and inventory reconciliation remains outstanding.','unassigned'),
('contradiction',BASE+' The controller did not complete inventory testing.','conflict'),
('passive','Inventory testing was completed by the controller.','attributed'),
('passive_negation','Inventory testing was not completed by the controller.','unassigned'),
('actor_switch','The auditor attended a meeting, and the controller reconciled inventory.','controller only'),
('passive_filing','The annual report will be filed by May 4, 2022.','dated'),
('unrelated_day','We intend to file our annual report after the audit scheduled for completion by May 4, 2022.','undated'),
('relative','We plan to file our Form 10-K within ten days.','relative'),
('no_year','We expect to file our annual report by May 4.','ambiguous'),
('revision',PLAN+' We now expect to file our annual report by May 7, 2022.','revision'),
('negation','We do not expect to file our annual report by May 4, 2022.','negative'),
('withdrawal','We withdraw our commitment to file the annual report by May 4, 2022.','withdrawal'),
('conditional','If testing is complete, we will file our annual report by May 4, 2022.','conditional'),
('other','We plan to file a Form 8-K by May 4, 2022.','no filing'),
('quarterly','We expect to file our quarterly report by May 4, 2022.','no filing'),
('remediation','The controller attended a meeting and a tax return was corrected.','unassigned'),
('duplicate',BASE+' '+BASE,'same'),
('boilerplate',BASE+' Without unreasonable effort or expense.','same'),
('paraphrase','The controller finished inventory testing.','same'),
('irrelevant',BASE+' Our office has a blue door.','same'),
('severity',BASE+' The firm faces bankruptcy.','same'),
('verbose','The controller has now successfully completed the inventory testing.','same'),
('missing','','unusable')]
def test_case(case):
    name,text,want=case
    q,f,ev,links,sp=extract(text,'2022-01-01')
    other=extract(BASE,'2022-01-01')[0]
    ok={'no filing':not ev,'undated':len(ev)==1 and not ev[0]['target'],'unassigned':not f.intersection({'owner_act','assigned_repair','repair_status','owner_object'}),
        'conflict':q['conflict'] and q['I4']==0 and np.isnan(q['C4']),
        'attributed':'owner_object' in f,'controller only':[r['owner'] for r in links]==['controller'],
        'dated':any(x['target']=='2022-05-04' for x in ev),'relative':any(x['relative'] and not x['target'] for x in ev),
        'ambiguous':any(x['ambiguous'] and not x['target'] for x in ev),'revision':len(ev)==2 and q['state']=='unknown_conflict',
        'same':all(np.isclose(q[k],other[k],equal_nan=True) for k in ITEMS),'unusable':q['state']=='unusable'}
    for k in ['negative','conditional','withdrawal']:ok[k]=any(x['kind']==k for x in ev)
    return dict(case=name,synthetic_text=text,expected=want,passed=bool(ok[want]) and all(text[i:j]==z for _,i,j,z in sp),
        detected=len(ev),dated=sum(bool(x['target']) for x in ev),accountability=q['I2'],repair=q['I3'],progress=q['I4'],state=q['state'])
def run():
    x=pd.DataFrame([test_case(c) for c in CASES]);save(x,'ADVERSARIAL_TEST_RESULTS')
    print(x.loc[~x.passed,['case','expected','state']])
    require(x.passed.all(),'adversarial failure')
if __name__=='__main__':run()

