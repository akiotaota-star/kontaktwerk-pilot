import unittest
from followup import listed,detail
class Team(unittest.TestCase):
    def test_exact_membership(self):
        tree='heading "Follow-ups"\n option "Demo" (selected) value="1"\n link href="index.php?page=crm-details-new&id=104"'
        self.assertTrue(listed(tree,'1','104'))
        self.assertFalse(listed(tree,'2','104'))
        self.assertFalse(listed(tree,'1','10'))
    def test_contact(self):
        t='Demo Ltd\nnot contacted (0)\nCRM #104\n· Owner: m@example.invalid\n✉ Send e-mail\nFollow-up 2026-01-01 today\nStatus: not contacted (0)\nHistory\n'
        r=detail(t,'104','m@example.invalid')
        self.assertFalse(r['addressInHeader'])
        self.assertTrue(r['decision'].startswith('HOLD'))
        self.assertTrue(detail(t.replace('· Owner','· contact@example.invalid\n· Owner'),'104','m@example.invalid')['addressInHeader'])
        for case,owner in [('10','m@example.invalid'),('104','other@example.invalid')]:
            with self.assertRaises(ValueError):detail(t,case,owner)
if __name__=='__main__':unittest.main()
