"""Private Freefall MCP adapter. Scoped browser access through Pilot."""
import asyncio,io,json,time,os,sys,re
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parents[1]
os.umask(0o077)
os.environ.update(HOME=str(here/'home'),TMPDIR=str(here/'tmp'),TMP=str(here/'tmp'),TEMP=str(here/'tmp'),XDG_CACHE_HOME=str(here/'cache'))
sys.path.insert(0,str(here))
sys.path.insert(0,str(root/'Kontaktwerk Pilot.app/Contents/Resources'))
from settings import check_storage,config
check_storage()
if not config.get('guide') or root!=Path(config['workspace']):raise SystemExit('Guide is disabled')
sys.path[:0]=[str(here/'deps'),str(here/'upstream/src')]
from freefall.mcp import build
from freefall.types import Frame
from freefall.capture.ring import FrameRing
from PIL import Image,ImageDraw,ImageFont
state=root/'work/desktop18/guide-state.json'
def observe(p):
 try:
  if p.is_symlink() or p.stat().st_size>2048:raise ValueError
  o=json.loads(p.read_bytes())
  age=time.time()-o['checked']
  if not 0<=age<300 or o['source']!='Pilot live check' or o['open'] is not True or o['contactMatches'] is not True:raise ValueError
  for k,pattern in {'draft':'[1-9][0-9]{0,8}','crm':'[1-9][0-9]{0,8}','owner':r'[\w .-]{1,60}','date':r'off|\d{4}-\d{2}-\d{2}','status':r'[\w .()/+-]{1,65}'}.items():
   if not re.fullmatch(pattern,o[k]):raise ValueError
  if type(o['signatureMissing'])!=bool or type(o['tokens'])!=int:raise ValueError
  return dict(mode='guide',age_seconds=int(age),model=o.get('model','unknown'),**{k:o[k] for k in ('draft','crm','owner','date','status','contactMatches','signatureMissing','tokens','open')})
 except (OSError,ValueError,TypeError,KeyError):
  return dict(mode='guide',hold='No fresh check. In Kontaktwerk Pilot select Live in CPX and run Freefall Guide.')
class Pilot:
 def __init__(self):self.frames=FrameRing(1)
 async def close(self):pass
 async def call(self,op,**kw):
  if op!='observe' or kw:raise PermissionError
  data=observe(state)
  img=Image.new('RGB',(480,116),'#102536');draw=ImageDraw.Draw(img)
  title='Refresh required' if 'hold' in data else f"Draft #{data['draft']}   /   CRM {data['crm']}"
  for y,line in [(10,'KONTAKTWERK   /   FREEFALL GUIDE'),(44,title),(81,'Read only    •    No send approval')]:
   draw.text((16,y),line,font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',21 if y==44 else 15),fill='white' if y==44 else '#75e0ce')
  buf=io.BytesIO();img.save(buf,'JPEG',quality=86)
  frame=self.frames.push(Frame(buf.getvalue(),480,116,time.monotonic()))
  return dict(data,seq=frame.seq,jpeg=frame.b64())
async def refresh(draft,crm,owner):
 import fcntl,pwd
 check_storage()
 if not re.fullmatch('[1-9][0-9]{0,8}',draft) or not re.fullmatch('[1-9][0-9]{0,8}',crm) or not re.fullmatch(r'[\w .-]{1,60}',owner):
  return {'hold':'Invalid request'}
 receipt=root/'work/auto18'/('result-'+crm+'.json')
 if receipt.is_symlink() or not receipt.is_file():return {'hold':'Requires a Pilot draft receipt'}
 saved=json.loads(receipt.read_bytes())
 if (saved['draft'],saved['owner'],saved['crm'])!=(draft,owner,crm):return {'hold':'Check draft and owner'}
 with (here/'refresh.lock').open('a') as lock:
  try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:return {'hold':'Refresh already running'}
  start=time.time()
  env={k:os.environ[k] for k in ('TMPDIR','TMP','TEMP','XDG_CACHE_HOME','USER','LANG') if k in os.environ}
  env.update(PATH='/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin',HOME=pwd.getpwuid(os.getuid()).pw_dir)
  proc=await asyncio.create_subprocess_exec('/usr/bin/python3','-E','-s','-B',str(root/'Kontaktwerk Pilot.app/Contents/Resources/engine.py'),'live',draft,owner,crm,cwd=state.parent,env=env,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.DEVNULL)
  try:
   out,_=await asyncio.wait_for(proc.communicate(),90)
  except asyncio.TimeoutError:
   return {'hold':'Timed out'}
  finally:
   if proc.returncode is None:
    proc.terminate()
    await proc.wait()
  if proc.returncode or b'OK|Live|' not in out:return {'hold':'Live check failed. Check Claude and CPX login.'}
  result=observe(state)
  if (result.get('draft'),result.get('crm'),result.get('owner'))!=(draft,crm,owner) or state.stat().st_mtime<start-1:return {'hold':'Check superseded'}
  return result


async def review(crm):
 import fcntl,pwd
 check_storage()
 if not re.fullmatch('[1-9][0-9]{0,8}',crm) or not config.get('browser'):
  return {'hold':'Check case and browser settings'}
 with (here/'refresh.lock').open('a') as lock:
  try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BlockingIOError:return {'hold':'Refresh already running'}
  env={k:os.environ[k] for k in ('TMPDIR','TMP','TEMP','XDG_CACHE_HOME','USER','LANG') if k in os.environ}
  env.update(PATH='/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin',HOME=pwd.getpwuid(os.getuid()).pw_dir)
  proc=await asyncio.create_subprocess_exec('/usr/bin/python3','-E','-s','-B',str(here/'followup.py'),crm,cwd=here,env=env,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.DEVNULL)
  out,_=await proc.communicate()
  if proc.returncode:return {'hold':'Review failed'}
  return json.loads(out)

async def serve():
 server=build(Pilot())
 for t in await server.list_tools():
  if t.name!='freefall_observe':server.remove_tool(t.name)
 if [t.name for t in await server.list_tools()]!=['freefall_observe']:raise SystemExit(2)
 @server.tool()
 async def pilot_refresh(draft:str,crm:str,owner:str)->dict:
  """Run one read-only Sonnet browser check for a Pilot-saved draft on explicit request. Never send or edit. Pass IDs as strings."""
  return await refresh(draft,crm,owner)
 @server.tool()
 async def pilot_followup(crm:str)->dict:
  """Read one visible entry in the configured manager's follow-up list and verify the owner. Pass a numeric CRM ID as a string. No edits or sends."""
  return await review(crm)
 @server.tool()
 async def pilot_contact(key:str)->dict:
  """Run one locally approved contact plan. Requires explicit permission. No sending. No automatic retries."""
  import pwd
  check_storage()
  if not re.fullmatch('[a-zA-Z0-9_-]{8,15}',key):return {'hold':'Invalid approval key'}
  env={k:os.environ[k] for k in ('TMPDIR','TMP','TEMP','XDG_CACHE_HOME','USER','LANG') if k in os.environ}
  env.update(PATH='/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin',HOME=pwd.getpwuid(os.getuid()).pw_dir)
  script=root/'Kontaktwerk Pilot.app/Contents/Resources/lifecycle.py'
  proc=await asyncio.create_subprocess_exec('/usr/bin/python3','-E','-s','-B',str(script),key,cwd=here,env=env,stdout=asyncio.subprocess.PIPE,stderr=asyncio.subprocess.DEVNULL)
  out,_=await proc.communicate()
  if proc.returncode:return {'hold':'Check approval, monitor and saved CRM state before retrying'}
  return json.loads(out)
 await server.run_stdio_async()
if __name__=='__main__':asyncio.run(serve())
