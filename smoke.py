"""Private-install smoke test. Never opens a CRM page."""
import asyncio, json, sys
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here/'deps'))
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
async def check():
    project=here.parents[1]/'Kontaktwerk Guide'
    spec=json.loads((project/'.mcp.json').read_text())['mcpServers']['pilot-guide']
    async with stdio_client(StdioServerParameters(**spec)) as streams:
        async with ClientSession(*streams) as s:
            await s.initialize()
            assert sorted(t.name for t in (await s.list_tools()).tools)==['freefall_observe','pilot_contact','pilot_followup','pilot_refresh']
            r=await s.call_tool('freefall_observe',{})
            assert not r.isError and r.content[1].mimeType=='image/jpeg'
            assert (await s.call_tool('freefall_act',{'lines':[]})).isError
            r=await s.call_tool('pilot_followup',{'crm':'../bad'})
            assert 'hold' in r.content[0].text
            assert 'hold' in (await s.call_tool('pilot_contact',{'key':'../bad'})).content[0].text
            print('Tools verified. Invalid case, contact plan and action rejected.')
if __name__=='__main__':asyncio.run(check())
