import re
def decision(steps,op,a,tree,lock,cfg):
    ref=a.get("ref","")
    line=next((x.strip()for x in tree.splitlines() if "["+ref+"]" in x),"") if re.fullmatch("ref_[0-9]+",ref) else ""
    inputs=[p.get("value")for t,p,v in steps if t=="form_input"]
    interactions=[p for t,p,v in steps if t=="computer" and p.get("action")!="screenshot"]
    act=a.get("action")
    if op=="form_input":
        val=a["value"]
        if val in [0,"0","— no template / own text —"] and line.startswith('combobox "') and "(#" in line and "Add recipient" in tree:return ""
        if val==cfg["subject"] and re.match(r'^textbox( "[^"]*"|" Subject"|"Subject")? \[ref_\d+\] type="text"',line) and "Add recipient" in tree and tree.index("Add recipient")<tree.index(line) and tree.count('button "Remove ')==1 and "Remove "+cfg["email"] in tree:return ""
        if val in ["keep","keep as it is"] and line.startswith('combobox "in … days after sending"'):return ""
    if op!="computer":return "No other edits"
    last=interactions[-1] if interactions else {}
    if act=="left_click" and not ref and not interactions and cfg["subject"] in inputs and tree.count('button "Remove ')==1 and "Remove "+cfg["email"] in tree and any(t=="computer" and p.get("action")=="screenshot" for t,p,v in steps):
        x,y=a["coordinate"]
        if 160<=x<=600 and 445<=y<=515 and set(a)<={"coordinate","action","action_summary","tabId"}:return ""
    if act=="key" and set(a)<={"tabId","text","action","action_summary"} and last.get("action")=="left_click" and "coordinate" in last and a.get("text","").lower() in ["cmd+a","super+a","meta+a"]:return ""
    if act=="type" and set(a)<={"tabId","text","action","action_summary"} and last.get("action")=="key" and a.get("text")==cfg["body"]:return ""
    if act=="left_click" and line.startswith('button "Save draft" [') and set(a)<={"ref","action","action_summary","tabId"}:
        if not any(t=="type" and p.get("text")==cfg["body"] for t,p in [(x.get("action"),x)for x in interactions]):return "No approved body"
        stage=cfg.get('status','Register Follow Up (51)')
        if stage not in ('Register Follow Up (51)','in contact (10)'):return 'Unsupported stage'
        if 'combobox "keep as it is"' not in tree or ('combobox "keep (now: '+stage+')"') not in tree:return "Verify keep choices via interactive read_page"
        own=any('combobox "— no template / own text —"' in v and 'Remove '+cfg['email'] in v for t,p,v in steps if t=='read_page')
        if not (cfg["subject"] in inputs and (own or any(v in inputs for v in (0,"0","— no template / own text —")))):return "Missing subject or template"
        if not any(t=="computer" and p.get("action")=="screenshot" for t,p,v in steps[next(i for i,(t,p,v) in enumerate(steps) if t=="computer" and p.get("action")=="type")+1:]):return "Screenshot needed"
        with lock.open("x")as f:f.write("Save attempted. Confirm in CPX before any further work.")
        return ""
    return "Not an approved editor action. Stop and report."
