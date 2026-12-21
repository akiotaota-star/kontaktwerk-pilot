"""Offline suite. No browser, model calls or account access."""
import unittest
from pathlib import Path
import engine, pilot, editor
from auto import fingerprint,usage

sample=Path(__file__).with_name("example.txt").read_text()
class Offline(unittest.TestCase):
    def test_example(self):
        f=engine.extract(sample,'901')
        self.assertTrue(f['contactMatches'] and f['ownerMatches'])
        self.assertEqual(f['crm'],'90001')
        self.assertNotIn('@',str(f))
    def test_wrong_chip(self):
        for s in [sample.replace('CONTACT',''),sample.replace('office@','other@',1),sample.replace('CONTACT','CONTACT another@example.invalid')]:
            self.assertFalse(engine.extract(s,'901')['contactMatches'])
    def test_wrong_owner(self):
        self.assertFalse(engine.extract(sample.replace('for Demo','for Other'),'901')['ownerMatches'])
    def test_no_follow_up(self):
        page=sample.replace('2027-01-12','off').replace('Register Follow Up (51)','in contact (10)')
        f=engine.extract(page,'901')
        self.assertEqual((f['date'],f['status']),('off','in contact (10)'))
    def test_bad_pages(self):
        for s in ['Sign in',sample.replace(' Open',' Sent'),sample.replace('2027-01-12','2027-02-31')]:
            with self.assertRaises(ValueError):engine.extract(s,'901')
    def test_denied_actions(self):
        for op in ['javascript_tool','form_input','computer','navigate']:
            self.assertTrue(pilot.policy([], 'mcp__claude-in-chrome__'+op,{'tabId':1},{},Path('no-write')))
        a={'action':'left_click','ref':'ref_1','tabId':2}
        for label in ('Send with Gmail','Apply without sending','Discard','Save draft'):
            self.assertTrue(editor.decision([],'computer',a,'button "'+label+'" [ref_1]',Path('no-write'),{'body':'demo'}))
    def test_history(self):
        self.assertFalse(fingerprint('unsupported'))
        self.assertNotEqual(fingerprint('CRM #1\nHistory\nA'),fingerprint('CRM #1\nHistory\nB'))
    def test_model(self):
        with self.assertRaises(ValueError):usage({'modelUsage':{'other':{}}})
        self.assertEqual(usage({'modelUsage':{'claude-sonnet-5-5':dict(inputTokens=2,outputTokens=3,cacheCreationInputTokens=4,cacheReadInputTokens=5)}}),14)
    def test_sonnet_rollover(self):
        import sonnet
        self.assertEqual(sonnet.model,'sonnet')
        for name in ('claude-sonnet-5-5','claude-sonnet-6','claude-sonnet-7-2-20300101'):
            self.assertEqual(sonnet.measured({'modelUsage':{name:{}}})[0],name)
            sonnet.verify_actions([{'type':'assistant','message':{'model':name}}])
    def test_no_other_family(self):
        import sonnet
        for name in ('claude-haiku-5','claude-opus-5-5','sonnet','claude-sonnet-5-opus',None):
            with self.assertRaises(ValueError):sonnet.measured({'modelUsage':{name:{}}})
            with self.assertRaises(ValueError):sonnet.verify_actions([{'type':'assistant','message':{'model':name}}])
        with self.assertRaises(ValueError):sonnet.measured({'modelUsage':{'claude-sonnet-6':{},'claude-haiku-5':{}}})
        with self.assertRaises(ValueError):sonnet.verify_actions([])
        with self.assertRaises(ValueError):sonnet.measured({'modelUsage':{'claude-sonnet-6':{'canonicalModel':'claude-opus-6'}}})
    def test_no_default_connection(self):
        self.assertFalse(engine.config['browser'] or engine.config['drafts'])
    def test_read_scope(self):
        import narrow
        args=narrow.options()
        self.assertEqual(args[1],args[3])
        self.assertEqual(set(args[1].split(',')),{narrow.PREFIX+t for t in ('tabs_context_mcp','tabs_create_mcp','navigate','get_page_text')})
        self.assertIn(narrow.PREFIX+'computer',args[5].split(','))
    def test_edit_scope(self):
        import narrow
        args=narrow.options(edit=True)
        allowed,denied=[set(args[i].split(',')) for i in (1,5)]
        self.assertEqual(len(allowed),7)
        self.assertFalse(allowed & denied)
        self.assertEqual(allowed|denied,{narrow.PREFIX+t for t in narrow.CATALOG})
        for tool in ('javascript_tool','browser_batch','file_upload'):
            self.assertIn(narrow.PREFIX+tool,denied)
if __name__=='__main__':unittest.main()
