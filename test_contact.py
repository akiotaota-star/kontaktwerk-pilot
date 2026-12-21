import unittest
from contact import initial,advance,detail,note,statuses,verify,ref
C=dict(owner="Demo Manager",manager_id="42",manager_email="manager@example.invalid",base="https://example.invalid/index.php?page=")
def test_case():
    s=initial(dict(action="simulate",manager="42"),C,'Demo1234')
    s.update(crm='12345',tab='8',mode='detail',queue=[])
    return s
def page(s,n):
    status=statuses[n]
    return f'''heading "{s['name']} {status}" [ref_1]
generic "CRM #12345" [ref_2]
generic "· Owner:" [ref_3]
generic "{C['manager_email']}" [ref_4]
generic "Status: {status}" [ref_5]
generic "No follow-up planned" [ref_6]
generic "No e-mails in the history yet" [ref_7]
textbox "Write a note … (Ctrl+Enter saves)" [ref_8]
combobox "Status: keep" [ref_9]
option "{statuses[n+1]}" value="{n+1}"
combobox "Follow-up: keep" [ref_10]
button "Save note" [ref_11]
'''+'\n'.join('generic "'+note(s,k)+'"' for k in range(1,n+1))+f'\ntabId 8: "CRM" ("{detail(s)}")'
class Contact(unittest.TestCase):
    def test_scoped_plan(self):
        for p in (dict(action='simulate',manager='41'),dict(action='simulate',manager='42',email='bad'),dict(action='send',manager='42')):
            with self.assertRaises(ValueError):initial(p,C,'Demo1234')
    def test_form_controls(self):
        for t in ('button "Send with Gmail" [ref_1]','button "Save note" [ref_1]\nbutton "Save note" [ref_2]'):
            with self.assertRaises(ValueError):ref(t,'button "Save note"')
    def test_wrong_record(self):
        s=test_case()
        for value in (s['email'],s['name'],'#12345','No follow-up planned','No e-mails in the history yet',detail(s),statuses[0]):
            with self.assertRaises(ValueError):verify(s,page(s,0).replace(value,'malformed'))
    def test_no_skipping(self):
        s=test_case()
        for n in (1,2):
            with self.assertRaises(ValueError):verify(s,page(s,n))
    def test_both_notes(self):
        s=test_case()
        s['stage']=2
        for n in (1,2):
            for value in ('',note(s,n)*2):
                with self.assertRaises(ValueError):verify(s,page(s,2).replace(note(s,n),value))
        advance(s,page(s,2))
        self.assertEqual((s['step'],s['next']),(7,None))
    def test_steps(self):
        s=test_case()
        for n in (0,1):
            t=page(s,n)
            advance(s,t)
            self.assertEqual(s['next'][1]['value'],note(s,n+1))
            self.assertEqual(s['queue'][0][1]['value'],str(n+1))
            s['queue']=[]
            with self.assertRaises(ValueError):advance(s,t)
            s["typed"]=note(s,n+1)
            t=t.replace('textbox "Write','textbox "'+note(s,n+1)+'" [ref_55]\ntextbox "Write').replace(' value=', ' (selected) value=')
            advance(s,t)
            self.assertEqual(s['next'],['computer',dict(action='left_click',ref='ref_11')])
            self.assertEqual(s['queue'][0][1]['url'],detail(s))
            s['queue']=[]
        advance(s,page(s,2))
        self.assertEqual(s['mode'],'done')
    def test_manager_profiles(self):
        for name,mid in [('Team North','5'),('Team South','6'),('営業担当','7')]:
            s=initial(dict(action="simulate",manager=mid),dict(C,owner=name,manager_id=mid),'Demo12345678')
            self.assertEqual(s['owner'],name)
            self.assertLessEqual(len(s['name']),32)
            self.assertTrue(s['name'].startswith('TEST DO NOT SEND'))
    def test_disabled_default(self):
        p=dict(action='create',manager='42',company='Demo',reviewed=True,deduplicated=True,fields={'first':'Demo'})
        with self.assertRaises(ValueError):initial(p,C,'Demo1234')
        enabled=dict(C,contact_writes=True)
        self.assertEqual(initial(p,enabled,'Demo1234')['operation'],'create')
        for change in (dict(deduplicated=False),dict(reviewed=False),dict(manager='55'),dict(fields={'owner':'New'}),dict(fields={'email':'bad'})):
            with self.assertRaises(ValueError):initial(dict(p,**change),enabled,'Demo1234')
    def test_no_contact_from_draft(self):
        p=dict(action='log',manager='42',company='Demo',reviewed=True,crm='12345',confirmed=True,previous=1,evidence='Meeting-123',note='Confirmed conversation')
        enabled=dict(C,contact_writes=True)
        self.assertEqual(initial(p,enabled,'Demo1234')['stage'],1)
        for change in (dict(confirmed=False),dict(previous=9),dict(evidence=''),dict(crm='2')):
            with self.assertRaises(ValueError):initial(dict(p,**change),enabled,'Demo1234')
    def test_changed_profile(self):
        p=dict(action='edit',manager='42',company='Demo',reviewed=True,crm='12345',fields={'first':'Demo'},before={'first':''})
        enabled=dict(C,contact_writes=True)
        s=initial(p,enabled,'Demo1234')
        self.assertEqual(s['mode'],'inspect')
        with self.assertRaises(ValueError):initial(dict(p,before={}),enabled,'Demo1234')

class Resume(unittest.TestCase):
    def test_receipt_scope(self):
        import json,tempfile
        from pathlib import Path
        from lifecycle import resume_test
        s=test_case()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            old=root/('contact-'+s['key'])
            old.mkdir()
            (old/'commit-2').touch()
            (old/'state.json').write_text(json.dumps(s))
            approval=dict(action='resume_test',original=s['key'],crm=s['crm'],stage=1)
            resumed=resume_test(root,C,approval)
            self.assertEqual(resumed['mode'],'detail')
            self.assertEqual(resumed['queue'][1][1]['url'],detail(s))
            for change in (dict(crm='12346'),dict(stage=3),dict(original='../bad')):
                with self.assertRaises(ValueError):resume_test(root,C,dict(approval,**change))
            with self.assertRaises(ValueError):resume_test(root,dict(C,manager_id='77'),approval)
