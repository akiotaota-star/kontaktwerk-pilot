from sonnet import resolve
from engine import *
home=root/'work/auto18'
def fingerprint(s):
    if '\nHistory\n' not in s:return ''
    # Relative timestamps, counters and task badges change while the editor is open.
    t=s.split('\nHistory\n',1)[1].split('Save note\n')[-1][:1200]
    h=s.split('CRM #',1)[-1].split('In 3 days')[0]
    return hashlib.sha256(re.sub(r'\d+ (?:minutes?|hours?|days?) ago| in \d+ days','',h+t).encode()).hexdigest()
def usage(d):
    _,stats=measured(d)
    return sum(stats[k]for k in ['inputTokens','cacheReadInputTokens','cacheCreationInputTokens','outputTokens'])
def create(owner,case):
    if home.resolve()!=home or home.stat().st_dev!=work.stat().st_dev:raise ValueError('Check project')
    cfg=json.loads((home/'profiles.json').read_text()).get(case) if (home/'profiles.json').exists() else None
    if not cfg or owner!=config['owner'] or owner!=cfg['owner']:raise ValueError('No reviewed case template for this record')
    lock=home/('once-'+case)
    if lock.exists():raise ValueError('Save attempt exists. Check in CPX first.')
    if not 0<=time.time()-cfg['at']<=86400:raise ValueError('Contact check older than 24 hours')
    if not cfg.get("hash") or not re.fullmatch(r"[a-f0-9]{64}",cfg["hash"]):raise ValueError("Case check missing")
    if any(not cfg[k].strip() or not cfg[k].isprintable() for k in ("topic","first","company","email")):raise ValueError("Check case profile")
    stage=cfg.get('status','Register Follow Up (51)')
    if stage not in ('Register Follow Up (51)','in contact (10)'):raise ValueError('Unsupported stage')
    dr=home/('test-'+str(time.time_ns()));dr.mkdir();os.chdir(dr)
    os.environ.update(C=cli,CLAUDE_CODE_TMPDIR=str(work/'tmp'))
    proc=None
    def stop(*unused):
        Path('STOP').touch()
        if proc and proc.poll() is None:os.killpg(proc.pid,signal.SIGTERM)
        sys.exit(130)
    signal.signal(signal.SIGTERM,stop)
    def progress(label):
        report('Draft creation',owner,case,label)
        emit(label)
    def launch(args,out):
        nonlocal proc
        with open(out,'x') as f,open(out+'.err','x')as err:
            proc=subprocess.Popen(args,env=session_env(),stdin=subprocess.DEVNULL,stdout=f,stderr=err,start_new_session=True)
            count=0;begin=time.time()
            while proc.poll() is None:
                if time.time()-begin>180:stop()
                if Path('edit.audit').exists():
                    lines=Path('edit.audit').read_text().splitlines()
                    for l in lines[count:]:
                        _,op,a,why=json.loads(l)
                        progress('Action blocked' if why else 'Check save' if lock.exists() else 'Match CRM fields' if op=='read_page' else 'Insert text and appointment' if op in ('computer','form_input') else 'Check record and duplicates')
                    count=len(lines)
                time.sleep(.25)
    progress('Sonnet is writing the draft')
    launch([cli,'-p','--model',resolve(),'--effort','low','--setting-sources','project','--strict-mcp-config','--disable-slash-commands','--no-session-persistence','--permission-mode','dontAsk','--tools','','--output-format','json','--system-prompt','Write a short English partnership follow-up. Plain ASCII. Exactly two lines: subject containing CPX Research, then a short paragraph ending in one friendly question. Start the subject directly with CPX Research, no Subject: label. No greeting, person names, sign-off, links, numbers or promises. Use product or event name as requested. Keep under 45 words. No assumptions. Do not claim testing or current integration status.',cfg['brief']],'compose.json')
    d=json.loads(Path('compose.json').read_text());tokens=usage(d)
    lines=[x.strip() for x in d['result'].splitlines() if x.strip()]
    if len(lines)!=2:raise ValueError('Check text structure')
    subject,para=lines
    if not ('CPX Research' in subject and len(subject)<85 and len(para)<360 and para.endswith('?') and para.count('?')==1 and cfg['topic'].lower() in (subject+para).lower() and not re.search(r'[\d@{}<>]|https?|subject:|guarantee|on behalf|unsubscribe|%|proxy',subject+para,re.I)):raise ValueError('Text check required')
    body='Hi '+cfg['first']+',\n\nI’m '+config['sender']+' from '+config['company']+'. '+para+'\n\n'+config['contact']+' is your contact for this at '+config['company']+'.\n\nBest regards,\n'+config['signature']+'\n'+config['company']
    base=config['base']
    routes=['crm-details-new&id='+case,'crm-drafts&tab=open','crm-drafts&new='+case]
    prompt=f'''One UNSENT CPX draft. Sequential only, no browser_batch. Never send/apply. Stop on mismatch/login/errors. tabs_context_mcp createIfEmpty true, tabs_create_mcp. In NEW tab navigate {base+routes[0]} then get_page_text only. Next navigate {base+routes[1]} then get_page_text only. Require both checks OK.
Navigate {base+routes[2]}, read_page filter interactive max_chars 48000. Require one Remove {cfg['email']}. If no template / own text is already selected leave it untouched, else set template via form_input 0. Set Subject textbox via form_input exactly: {subject}
Take screenshot. Confirm correct company {cfg['company']}, recipient CONTACT, subject, own text, no CRM signature. Click [290,480] ONLY if visually inside editable mail body. computer key cmd+a then computer type exact body below once. Screenshot check exact body without leftover template. Scroll down 650. read_page interactive. form_input follow-up keep. read_page interactive verify keep status {stage}, keep as it is, tags untouched and notes empty. Use the confirmed settings from read_page. Click Save draft by ref ONCE. Never click any other button. get_page_text once to confirm, screenshot to visually verify saved text. Report draft number. No retries.
Body until end:
{body}'''
    cfg.update(base=base,case=case,mode='editor',routes=routes,write=True,prompt=prompt,subject=subject,body=body,lock=str(lock))
    Path('edit.cfg').write_text(json.dumps(cfg,ensure_ascii=False))
    launch([sys.executable,'-B',str(src/'run.py'),'edit'],'browser')
    result=json.loads(Path('edit.jsonl').read_text().splitlines()[-1])
    tokens+=usage(result)
    if not Path('saved').exists():raise ValueError('Save unconfirmed. Check CPX.' if lock.exists() else 'No save click. Check case and browser.')
    t=Path('saved').read_text()
    n=re.search(r'Mail draft #(\d+) Open',t)[1]
    facts=extract(t,n)
    if not lock.exists() or cfg['email'] not in t.split('Use template\nTo\n',1)[1].split('\nSubject')[0] or facts['date']!=cfg['date'] or facts['status']!=stage:raise ValueError('Check draft in CRM')
    if not (facts['ownerMatches'] and facts['owner']==owner and facts['crm']==case and facts['contactMatches']):raise ValueError('Record match failed')
    from receipt import store_result
    store_result(facts,n,tokens,d['duration_ms']+result['duration_ms'])
    report('Draft creation',owner,case,'Open draft verified',done=True,model=measured(result)[0],draft=n,followup=facts['date'],status=facts['status'],tokens=tokens,ms=d['duration_ms']+result['duration_ms'],decision='Saved without sending')
    emit('DRAFT|'+n)
    finish(facts,n,owner,case,tokens,d['duration_ms']+result['duration_ms'],'Live')
