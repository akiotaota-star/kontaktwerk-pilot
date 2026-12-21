"""Request the provider's rolling Sonnet alias and validate resolved model IDs."""
import os,re
model='sonnet'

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
