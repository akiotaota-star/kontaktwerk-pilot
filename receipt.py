from auto import *
def store_result(f,n,total,ms):
    data=dict(crm=f['crm'],draft=n,owner=f['owner'],date=f['date'],tokens=str(total),seconds=f'{ms/1000:.1f} s',stamp=time.strftime('%d.%m.%Y'),status=f['status'],signature='Absender im Text signiert.' if f['signatureMissing'] else 'Signatur prüfen.')
    p=home/('result-'+f['crm']+'.json')
    with p.open('x')as file:json.dump(data,file)
    temp=home/('latest-'+uuid.uuid4().hex)
    temp.write_text(json.dumps(data));temp.replace(home/'latest.json')
