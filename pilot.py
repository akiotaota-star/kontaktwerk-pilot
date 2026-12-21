"""One foreground run. The controller reads the tool stream emitted by the CLI."""
import json,sys,os,re,subprocess,time
from pathlib import Path
base=Path.cwd()
from settings import config
prefix=config['base']
def policy(stream,tool,args,cfg,lock):
    if (base/"STOP").exists():return "Stopped by operator"
    if not tool.startswith("mcp__claude-in-chrome__"):return "Wrong tool"
    op=tool.split("__")[-1]
    if op in ("tabs_context_mcp","tabs_create_mcp"):return ""
    tab=args.get("tabId")
    if not tab:return "No tab"
    steps=[];actions={};current=None;tree="";created=False
    for event in stream:
        if event.get("type") not in ("assistant","user"):continue
        for b in event["message"]["content"]:
            if b.get("type")=="tool_use":actions[b["id"]]=(b["name"].split("__")[-1],b["input"])
            if b.get("type")!="tool_result" or b.get("is_error"):continue
            call,a=actions.get(b["tool_use_id"],("",{}))
            value="\n".join(p.get("text","") for p in b["content"] if isinstance(p,dict))
            if call=="tabs_create_mcp" and re.search(r"Tab ID: "+str(tab)+r"\b",value):created=True
            if a.get("tabId")!=tab:continue
            steps.append((call,a,value))
            if call=="navigate":
                current=a["url"] if "Navigated to "+a["url"] in value else None
                tree=""
            if call=="read_page" and not a.get("ref_id"):tree=value
    if not created:return "Use tabs_create_mcp first, only your own new tab"
    if op=="navigate" and lock.exists():return "No navigation after save"
    if op=="navigate":
        return "" if args["url"] in [prefix+s for s in cfg["routes"]] else "URL outside scope"
    if op=="computer" and args.get("action")=="scroll":return ""
    if op in ("read_page","get_page_text","find") or op=="computer" and args.get("action")=="screenshot":return ""
    if lock.exists() or not cfg["write"]:return "Read-only mode"
    if current!=prefix+"crm-drafts&new="+cfg["case"] or not tree:return "Read full draft page first"
    if not (base/"fresh").exists() or not (base/"clear").exists():return "Read case and draft list first"
    if cfg.get("mode")=="editor":
        from editor import decision
        return decision(steps,op,args,tree,lock,cfg)
    ref=args.get("ref")
    if not ref or not re.fullmatch("ref_[0-9]+",ref):return "Only named references allowed"
    matches=[line.strip() for line in tree.splitlines() if "["+ref+"]" in line]
    if len(matches)!=1:return "Reference unclear. Read full page."
    line=matches[0]
    if op=="form_input":
        for name,value in cfg["fields"].items():
            if line.startswith(name+" [") and args["value"]==value:return ""
        return "Only approved subject, body and unchanged follow-up fields"
    if op=="computer" and args.get("action")=="left_click" and not set(args)-{"tabId","ref","action","action_summary"}:
        if not re.match(r'^button "Save draft" \[ref_\d+\]',line):return "Only Save draft"
        if not all(t in tree for t in cfg["confirm"]):return "Read full form to verify contents before save"
        with lock.open("x") as f:f.write(str(time.time()))
        return ""
    return "Action prohibited"
def hook(name):
    event=json.load(sys.stdin)
    cfg=json.loads((base/(name+".cfg")).read_text())
    stream=[json.loads(line) for line in (base/(name+".jsonl")).read_text().splitlines() if line.endswith("}")]
    from sonnet import verify_actions
    verify_actions(stream)
    why=policy(stream,event["tool_name"],event["tool_input"],cfg,Path(cfg["lock"]))
    with (base/(name+".audit")).open("a")as f:
        f.write(json.dumps([time.time(),event["tool_name"].split("__")[-1],event["tool_input"].get("action"),why])+"\n")
    if why:print(why,file=sys.stderr);sys.exit(2)
if __name__=="__main__":
    try: hook(sys.argv[1])
    except Exception as e: print("Blocked: "+type(e).__name__,file=sys.stderr);sys.exit(2)
