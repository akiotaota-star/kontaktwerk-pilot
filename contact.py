import re
def ref(t,pattern):
    found=re.findall(r'(?m)^\s*'+pattern+r' \[(ref_\d+)\]',t)
    if len(found)!=1:raise ValueError(pattern)
    return found[0]
def click(r):return ['computer',dict(action='left_click',ref=r)]
def read():return ['read_page',{}]
def goto(url):return ['navigate',dict(url=url)]
def field(r,value):return ['form_input',dict(ref=r,value=value)]
def need(ok):
    if not ok:raise ValueError("Check CRM state")
def selection(t,label):
    section=t.split('label "'+label+'"')
    need(len(section)==2)
    return section[1].split('label ',1)[0]
def initial(plan,c,key):
    need(re.fullmatch(r'[a-zA-Z0-9_-]{8,15}',key))
    owner=c['owner']
    manager=str(c['manager_id'])
    email=c['manager_email']
    need(re.fullmatch(r'[1-9]\d{0,8}',manager) and re.fullmatch(r'[\w .-]{2,60}',owner) and re.fullmatch(r'[\w.+-]+@[\w.-]+',email))
    base=c['base']
    need(re.fullmatch(r'https://[A-Za-z0-9.-]+/index\.php\?page=',base))
    s=dict(name='TEST DO NOT SEND '+key,owner=owner,manager=manager,email=email,base=base,
        step=1,phase='Checking Add New Contact',queue=[['tabs_create_mcp',{}],goto(base+'crm-details&id=2'),read()],next=['tabs_context_mcp',{}],stage=0,mode='create',key=key)

    if plan==dict(action='simulate',manager=manager):return s
    from operations import setup
    return setup(s,plan,c)

def current(s,t,url):
    need('tabId '+str(s['tab'])+':' in t and '("'+url+'")' in t.split('tabId '+str(s['tab'])+':')[-1].splitlines()[0])
def create(s,t):
    current(s,t,s['base']+'crm-details&id=2')
    need('heading "Company Informations"' in t and 'textbox "E-mail" [ref_' in t and 'placeholder="E-mail"' in t)
    owner=selection(t,'Account Manager 1')
    follow=selection(t,'Follow Up?')
    company=selection(t,'Company')
    q=s['queue']
    if s['mode']=='create':
        need('combobox "Not Set"' in owner and 'textbox "Company"' in company and 'combobox "Yes"' in follow)
        q.extend([click(ref(owner,'textbox')),read()])
        s.update(mode='pick',phase='Matching the configured manager')
    elif s['mode']=='pick':
        q.extend([click(ref(owner,'generic "'+re.escape(s['email'])+'"')),click(ref(follow,'textbox')),read()])
        s.update(mode='off',phase='Disabling automatic follow-up')
    elif s['mode']=='off':
        need('option "'+s['email']+'" (selected) value="'+s['manager']+'"' in owner)
        select=click(ref(follow,'generic "No"')) if 'generic "No"' in follow else ['javascript_tool',dict(action='javascript_exec',text=OFF)]
        from operations import inputs
        extra=inputs(s,t) if s.get('operation') else []
        q.extend([select,field(ref(company,'textbox "Company"'),s['name']),*extra,read()])
        s.update(mode='check',phase='Checking company and contact fields')
    elif s['mode']=='check':
        need('option "'+s['email']+'" (selected) value="'+s['manager']+'"' in owner)
        need('combobox "No"' in follow and 'option "No" (selected) value="0"' in follow)
        for i in ('2','3'):need('combobox "Not Set"' in selection(t,'Account Manager '+i))
        need(re.search(r'textbox "E-mail" \[ref_\d+\] type="text" placeholder="E-mail"\s*$',selection(t,'E-Mail')))
        s['submit']=ref(t,'button "Save"')
        from operations import check_fields
        if s.get('operation'):q.append(check_fields(s,{'email':'',**s['fields']}))
        else:q.append(['javascript_tool',dict(action='javascript_exec',text=CHECK.replace('NAME',s['name']))])
        s.update(mode='confirm',phase='Verifying company and email')

def advance(s,text):
    if s['next'][0]=='form_input' and s['mode']=='note' and s['next'][1]['value']==note(s,s['stage']+1):
        need(note(s,s['stage']+1) in text)
        s['typed']=note(s,s['stage']+1)
    if s['mode']=='logging' and s['next'][0]=='form_input' and s['next'][1]['value']==s['entry']:
        need(s['entry'] in text)
        s['typed']=s['entry']
    if not s['queue']:
        if s['mode'] in ('create','pick','off','check'):create(s,text)
        elif s.get('operation'):
            from operations import operate
            operate(s,text)
        else:stage(s,text)
    s['next']=s['queue'].pop(0) if s['queue'] else None

statuses=['not contacted (0)','contacted first try (1)','contacted secound try (2)','contacted third try (3)','contacted four try (4)','contacted five try (5)','contacted six try (6)','contacted 7th try (7)','contacted 8th try (8)','contacted 9th try (9)']
def note(s,i):
    return 'TEST ONLY - '+('First' if i==1 else 'Second')+' Contact simulation - NO EMAIL SENT - '+s['key']
def detail(s):
    return s['base']+'crm-details-new&id='+s['crm']
def verify(s,t):
    current(s,t,detail(s))
    n=s['stage']
    label=statuses[n]
    need('heading "'+s['name']+' '+label+'"' in t and 'generic "CRM #'+s['crm']+'"' in t)
    need(re.search(r'generic "· Owner:" \[ref_\d+\]\s+generic "'+re.escape(s['email'])+r'"',t))
    need('generic "Status: '+label+'"' in t and 'generic "No follow-up planned"' in t)
    need('No e-mails in the history yet' in t and 'generic "· ' not in t.split('generic "· Owner:"')[0])
    history=t.split('button "Save note"')[1]
    for i in range(1,3):need(history.count(note(s,i))==int(i<=n))
    s.update(history=str(n)+' / 2 notes',date='Off',status=label)
def stage(s,t):
    q=s['queue']
    if s['mode']=='confirm':
        current(s,t,s['base']+'crm-details&id=2')
        need(t.strip().splitlines()[0]=='READY')
        q.extend([click(s.pop('submit')),read()])
        s.update(step=2,mode='saved',phase='Saving new test contact • No recipient')
        return
    if s['mode']=='saved':
        s.update(mode='detail',step=3,crm=saved_id(s,t),phase='Reloading newly created record')
        q.extend([goto(detail(s)),read()])
        return
    verify(s,t)
    n=s['stage']
    if n==2:
        s.update(step=7,mode='done',phase='First and Second Contact simulations verified')
        return
    title='First' if n==0 else 'Second'
    if s['mode']=='detail':
        need('combobox "Status: keep"' in t and 'combobox "Follow-up: keep"' in t)
        need('option "'+statuses[n+1]+'" value="'+str(n+1)+'"' in t)
        q.extend([field(ref(t,'textbox "Write a note [^"]+"'),note(s,n+1)),field(ref(t,'combobox "Status: keep"'),str(n+1)),read()])
        s.update(phase='Preparing '+title+' Contact simulation',mode='note',step=3+2*n)
    elif s['mode']=='note':
        need(s.get('typed')==note(s,n+1) and 'option "'+statuses[n+1]+'" (selected) value="'+str(n+1)+'"' in t and 'combobox "Follow-up: keep"' in t)
        q.extend([click(ref(t,'button "Save note"')),goto(detail(s)),read()])
        s.update(phase='Saving and rechecking '+title+' Contact',mode='detail',step=4+2*n,stage=n+1)
    else:raise ValueError

OFF="""(()=>{const a=[...document.querySelectorAll('.selectize-dropdown [data-value]')].filter(e=>e.getClientRects().length&&e.textContent.trim()==='No'&&e.closest('.selectize-control')?.previousElementSibling?.options?.[0]?.text==='Yes');if(a.length!==1)throw Error('Missing No');a[0].click();return 'Check follow-up'})()"""

CHECK="""document.querySelector('input[placeholder="Company"]').value==='NAME'&&document.querySelector('input[placeholder="E-mail"]').value===''?'READY':'STOP'"""

def saved_id(s,t):
    match=re.search(r'tabId '+str(s['tab'])+r': .*?\("'+re.escape(s['base'])+r'crm-details(?:-new)?&id=([1-9]\d{2,8})"\)',t)
    need(match)
    return match[1]
