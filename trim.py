import json,re,sys
from pathlib import Path
d=json.load(sys.stdin);raw=d["tool_response"]
s='\n'.join(x.get('text','')for x in raw if isinstance(x,dict))
cfg=json.loads(Path('edit.cfg').read_text())
if d['tool_name'].endswith('get_page_text'):
    from auto import fingerprint
    if fingerprint(s)==cfg['hash'] and 'URL: '+cfg['base']+cfg['routes'][0]+'\n' in s:
        Path('fresh').touch();s='Verified unchanged contact, owner, prior email, partner and follow-up. No draft on contact.'
    elif 'URL: '+cfg['base']+'crm-drafts&tab=open\n' in s and 'Problems 0' in s and not any(k.lower() in s.lower()for k in [cfg['company'],cfg['email'],cfg['case'],cfg['email'].split('@')[1],cfg['topic'],*cfg.get('aliases',[])]) and re.search(r'All open (\d+)',s) and int(re.search(r'All open (\d+)',s)[1])==len(re.findall(r'^#\d+ ',s,re.M)):
        Path('clear').touch();s='Open list clear, zero Problems.'
    elif Path(cfg['lock']).exists() and 'Mail draft #' in s:
        Path('saved').write_text(s);s=s[s.index('Mail draft #'):][:190]
    else:s='STOP. Unexpected page, stale contact or draft conflict.'
else:
    s='\n'.join(l.strip()for l in s.splitlines() if re.match(r'\s*(combobox|textbox|button "Remove |button "Save draft|option ".*(own text|keep as it is))',l) and 'Search …' not in l)
print(json.dumps({"hookSpecificOutput":{"hookEventName":"PostToolUse","updatedMCPToolOutput":[dict(type='text',text=s)]}}))
