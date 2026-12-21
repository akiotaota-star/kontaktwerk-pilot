"""Atomic status file for the local monitor. No addresses, body or credentials."""
import json,os,time,uuid
from pathlib import Path
from settings import config
def report(kind,owner,crm,phase,**values):
    if not config.get('guide'):return
    folder=Path(config['workspace'])/'work/desktop18'
    data=dict(kind=kind,owner=owner,crm=crm,phase=phase,at=time.time(),**values)
    tmp=folder/('update-'+uuid.uuid4().hex)
    with tmp.open('x') as out:json.dump(data,out)
    tmp.replace(folder/'activity.json')
