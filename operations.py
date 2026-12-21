"""Opt-in operations for reviewed publisher records, separate from simulations."""
import json,re
from contact import click,current,detail,field,goto,need,read,ref,selection,statuses

FIELDS={'first':'Firstname','last':'Lastname','app':'app_name','website':'URL','phone':'Phone','city':'City','country':'Country','email':'E-mail','visits':'Simliar Web Visits','global_rank':'Simliar Global','local_rank':'Simliar Local'}
def clean(v):
    return isinstance(v,str) and re.fullmatch(r"[\w .@()+,:/_&'-]{1,120}",v)
def setup(s,p,c):
    need(c.get('contact_writes') is True and p['manager']==s['manager'] and p['reviewed'] is True)
    kind=p['action']
    need(clean(p['company']) and len(p['company'])<=32 and not p['company'].upper().startswith('TEST'))
    common={'manager','action','company','reviewed'}
    s.update(operation=kind,name=p['company'])
    if kind=='create':
        need(set(p)==common|{'deduplicated','fields'} and p['deduplicated'] is True)
    else:
        crm=p['crm']
        need(re.fullmatch(r'[1-9]\d{2,8}',crm))
        s.update(crm=crm,mode='inspect',phase='Checking publisher and owner')
        s['queue'][1]=goto(detail(s) if kind=='log' else classic(s))
    if kind=='log':
        need(set(p)==common|{'crm','previous','evidence','note','confirmed'})
        need(p['confirmed'] is True and type(p['previous']) is int and 0<=p['previous']<9)
        need(clean(p['evidence']) and clean(p['note']) and len(p['evidence'])>=6)
        s.update(stage=p['previous'],entry=p['note']+' / Evidence '+p['evidence'])
    else:
        fields=p['fields']
        need(0<len(fields)<=8 and all(k in FIELDS and clean(v) for k,v in fields.items()))
        if 'email' in fields:need(re.fullmatch(r'[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}',fields['email']))
        if 'website' in fields:need(fields['website'].startswith('https://'))
        for k in ('visits','global_rank','local_rank'):
            if k in fields:need(fields[k].isdigit())
        if kind!='create':
            need(kind=='edit' and set(p)==common|{'crm','before','fields'})
            need(set(p['before'])==set(fields) and all(v=='' or clean(v) for v in p['before'].values()))
            s['before']=p['before']
        s['fields']=fields
    return s

def classic(s):return s['base']+'crm-details&id='+s['crm']
def check_fields(s,expected):
    values={'Company':s['name'],**{FIELDS[k]:v for k,v in expected.items()}}
    js="""Object.entries("""+json.dumps(values,ensure_ascii=False)+""").every(([k,v])=>{const a=[...document.querySelectorAll('input[placeholder]')].filter(e=>e.placeholder===k);return a.length===1&&a[0].value===v})?'READY':'STOP'"""
    return ['javascript_tool',dict(action='javascript_exec',text=js)]
def inputs(s,t):
    return [field(ref(t,'textbox "'+re.escape(FIELDS[k])+'"'),v) for k,v in s['fields'].items()]
def operate(s,t):
    if s['operation']=='log':return log(s,t)
    mode=s['mode']
    q=s['queue']
    if mode=='saved':
        if s['operation']=='create':
            from contact import saved_id
            s['crm']=saved_id(s,t)
        s.update(mode='reload',phase='Checking saved publisher',step=5)
        q.extend([goto(classic(s)),read()])
        return
    url=classic(s) if 'crm' in s else s['base']+'crm-details&id=2'
    current(s,t,url)
    if mode in ('inspect','reload','edited'):
        need('heading "Profile '+s['name']+'"' in t)
        need('option "'+s['email']+'" (selected) value="'+s['manager']+'"' in selection(t,'Account Manager 1'))
        if mode=='inspect':
            s.update(mode='before',changes=inputs(s,t))
            q.append(check_fields(s,s['before']))
        else:
            if mode=='edited':s['submit']=ref(t,'button "Save"')
            s['mode']='verified' if mode=='reload' else 'confirm'
            q.append(check_fields(s,s['fields']))
        return
    need(t.splitlines()[0]=='READY')
    if mode=='before':
        q.extend(s.pop('changes')+[read()])
        s.update(mode='edited',phase='Checking approved changes')
    elif mode=='confirm':
        q.extend([click(s.pop('submit')),read()])
        s.update(mode='saved',step=2,phase='Saving approved fields')
    elif mode=='verified':
        s.update(mode='done',step=7,phase='Contact fields verified',history='Unchanged',status='Fields verified')
    else:raise ValueError

def log(s,t):
    current(s,t,detail(s))
    n=s['stage']
    label=statuses[n]
    need('heading "'+s['name']+' '+label+'"' in t and 'generic "CRM #'+s['crm']+'"' in t)
    need(re.search(r'generic "· Owner:" \[ref_\d+\]\s+generic "'+re.escape(s['email'])+r'"',t))
    need('generic "Status: '+label+'"' in t)
    history=t.split('button "Save note"')[1].split('button "Show older entries"')[0]
    q=s['queue']
    s['status']=label
    if s['mode']=='reload':
        need(history.count(s['entry'])==1 and 'crm_details-edit-log&id=' in history)
        s.update(mode='done',step=7,phase='Contact log verified',history='1 new note')
        return
    need(s['entry'].split(' / Evidence ')[-1] not in history and 'combobox "Follow-up: keep"' in t)
    if s['mode']=='inspect':
        need('combobox "Status: keep"' in t and 'option "'+statuses[n+1]+'" value="'+str(n+1)+'"' in t)
        q.extend([field(ref(t,'textbox "Write a note [^"]+"'),s['entry']),field(ref(t,'combobox "Status: keep"'),str(n+1)),read()])
        s.update(mode='logging',phase='Checking confirmed contact',step=3)
    elif s['mode']=='logging':
        need(s.get('typed')==s['entry'] and 'option "'+statuses[n+1]+'" (selected) value="'+str(n+1)+'"' in t)
        q.extend([click(ref(t,'button "Save note"')),goto(detail(s)),read()])
        s.update(mode='reload',stage=n+1,phase='Verifying history',step=4)
    else:raise ValueError
