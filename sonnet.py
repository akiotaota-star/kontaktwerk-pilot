"""Resolve stable Sonnet IDs independently of the rolling alias."""
import json,os,re,subprocess,time,tempfile
from pathlib import Path
model='claude-sonnet-5-6'
source='https://platform.claude.com/docs/en/models/overview.md'

def version(name):
    match=re.fullmatch(r'claude-sonnet-([1-9]\d?)(?:-(\d{1,2}))?',name)
    if not match:raise ValueError('Expected stable Sonnet ID')
    return int(match[1]),int(match[2] or 0)

def published(doc):
    row=next(line for line in doc.splitlines() if line.startswith('| Claude API ID |'))
    names=re.findall(r'\x60(claude-sonnet-\d{1,2}(?:-\d{1,2})?)\x60',row)
    if len(names)!=1:raise ValueError('Ambiguous model catalog')
    return names[0]

def probe(cli,folder,candidate):
    args=[cli,'--model',candidate,'--tools','','--strict-mcp-config','--setting-sources','project',
          '--disable-slash-commands','--no-session-persistence','--system-prompt','Reply only OK.',
          '-p','OK','--output-format','json']
    result=json.loads(subprocess.check_output(args,cwd=folder,env=session_env(),timeout=30,stderr=subprocess.DEVNULL))
    name,usage=measured(result)
    return name==candidate==usage.get('canonicalModel') and result.get('result','').strip()=='OK'

def atomic(path,data):
    with tempfile.NamedTemporaryFile(mode='w',dir=path.parent,delete=False) as f:
        json.dump(data,f)
    os.replace(f.name,path)

def resolve():
    from settings import config,check_storage
    import fcntl
    check_storage()
    root=Path(config['workspace'])
    folder=root/'work/desktop18'
    cache=folder/'sonnet-version.json'
    chosen=model
    with (folder/'sonnet-version.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        try:
            state=json.loads(cache.read_text())
            if version(state['id'])>=version(model):
                chosen=state['id']
                if 0<=time.time()-state['at']<state.get('ttl',0)<=86400:return chosen
        except (OSError,ValueError,TypeError,KeyError):pass
        previous=chosen
        ttl=3600
        try:
            doc=subprocess.check_output(['/usr/bin/curl','-q','-fsSL','--proto','=https','--proto-redir','=https',
                 '--max-time','6','--max-filesize','1000000',source],stderr=subprocess.DEVNULL,timeout=8,text=True)
            candidate=published(doc)
            if version(candidate)>version(chosen):
                if not probe(config['claude'],folder,candidate):raise ValueError('Not available')
                chosen=candidate
            ttl=86400
        except (OSError,subprocess.SubprocessError,ValueError,KeyError,StopIteration,TypeError):pass
        guide=root/'Kontaktwerk Guide/.claude/settings.json'
        if not guide.exists() and Path(__file__).parent.name=='Resources':
            guide=Path(__file__).resolve().parents[3]/'Kontaktwerk Guide/.claude/settings.json'
        if guide.is_file() and guide.resolve()==guide and guide.is_relative_to(root):
            current=json.loads(guide.read_text())
            if current.get('model')!=chosen and current.get('model') in ('sonnet',model,previous):
                atomic(guide,dict(current,model=chosen))
        atomic(cache,dict(id=chosen,at=time.time(),ttl=ttl))
    return chosen



def session_env():
    env=os.environ.copy()
    # Do not let inherited personal pins change the project's model family.
    for key in ('ANTHROPIC_MODEL','ANTHROPIC_DEFAULT_SONNET_MODEL','CLAUDE_CODE_FALLBACK_MODEL'):
        env.pop(key,None)
    env['CLAUDE_CODE_SUBAGENT_MODEL']=model
    return env

def require_sonnet(name):
    if not isinstance(name,str) or not re.fullmatch(r'claude-sonnet-[0-9]+(?:[.-][0-9]+)*(?:\[1m\])?',name):
        raise ValueError('Sonnet model not confirmed. No fallback allowed.')
    stable=re.sub(r'(?:-\d{8})?(?:\[1m\])?$','',name)
    if version(stable)<version(model):raise ValueError('Outdated Sonnet')
    return name

def measured(result):
    models=result.get('modelUsage')
    if not isinstance(models,dict) or len(models)!=1 or result.get('is_error'):
        raise ValueError('Expected one successful Sonnet model')
    name=require_sonnet(next(iter(models)))
    if 'canonicalModel' in models[name]:require_sonnet(models[name]['canonicalModel'])
    return name,models[name]

def verify_actions(stream):
    seen=set()
    for entry in stream:
        if entry.get('type')=='assistant':
            seen.add(require_sonnet(entry['message'].get('model')))
    if len(seen)!=1:raise ValueError('No single Sonnet model for browser actions')
