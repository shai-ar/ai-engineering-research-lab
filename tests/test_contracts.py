import unittest
from ai_lab.contracts import Request,validate,allow_tool
class ContractTests(unittest.TestCase):
    def test_valid(self):
        r=Request("t","telecom","duplicates",("billing","security"))
        self.assertEqual(validate(r,{"t":{"billing","security"}}),r)
    def test_invalid(self):
        for r in [Request("","telecom","q",("billing",)),Request("t","other","q",("billing",)),Request("t","telecom","x"*1025,("billing",)),Request("t","telecom","q",("billing","billing")),Request("t","telecom","q",("a","b","c","d","e"))]:
            with self.subTest(r=r),self.assertRaises(ValueError): validate(r,{})
    def test_denial(self):
        with self.assertRaises(PermissionError): validate(Request("t","telecom","q",("security",)),{"t":{"billing"}})
    def test_tools(self):
        self.assertTrue(allow_tool("usage.read",{"usage.read"}))
        self.assertFalse(allow_tool("usage.delete",{"usage.delete"}))
        self.assertFalse(allow_tool("usage.read",set()))
