import unittest,tempfile,pathlib,json
from reconcile import run,build,sha
from verify_package import verify
H=b'order_id,vendor_id,date,quantity,total_usd\n'
def row(i='1001',v='001',d='2026-12-09',q='2',t='19.95'):
    return f'ORD-{i},V-{v},{d},{q},{t}\n'.encode()
class Tests(unittest.TestCase):
    def result(self,a,b):return run(H+a,H+b)
    def test_match(self):self.assertEqual(self.result(row(),row())['groups'][0]['status'],'match')
    def test_amount(self):self.assertEqual(self.result(row(),row(t='20.00'))['groups'][0]['differences'],['total_usd'])
    def test_vendor(self):self.assertEqual(self.result(row(),row(v='002'))['groups'][0]['differences'],['vendor_id'])
    def test_qty(self):self.assertEqual(self.result(row(),row(q='3'))['groups'][0]['differences'],['quantity'])
    def test_missing(self):self.assertEqual(self.result(row(),b'')['groups'][0]['status'],'order_without_valid_invoice')
    def test_extra(self):self.assertEqual(self.result(b'',row())['groups'][0]['status'],'invoice_without_valid_order')
    def test_duplicate(self):self.assertEqual(self.result(row()+row(),row())['groups'][0]['status'],'duplicate_review')
    def test_invalid_date(self):self.assertEqual(self.result(row(d='2026-02-30'),row())['rejected_rows'],1)
    def test_invalid_amount(self):self.assertEqual(self.result(row(t='NaN'),row())['rejected_rows'],1)
    def test_formula(self):self.assertEqual(self.result(row(t='=1+1'),row())['rejected_rows'],1)
    def test_coverage(self):
        r=self.result(row()+row(i='1002',q='0'),row()+row(i='1003'))
        self.assertEqual((r['input_rows'],r['valid_rows'],r['rejected_rows']),(4,3,1))
    def test_wrong_header(self):
        with self.assertRaises(ValueError):run(b'wrong\n',H+row())
    def test_tamper(self):
        with tempfile.TemporaryDirectory() as t:
            p=pathlib.Path(t);files=build(H+row(),H+row())
            for n,b in files.items():(p/n).write_bytes(b)
            pin=sha(files['manifest.json'])
            self.assertTrue(verify(p,pin));self.assertFalse(verify(p,'0'*64))
            (p/'orders.csv').write_bytes(H+row(t='20.00'));self.assertFalse(verify(p,pin))
    def test_report_tamper(self):
        with tempfile.TemporaryDirectory() as t:
            p=pathlib.Path(t);files=build(H+row(),H+row())
            for n,b in files.items():(p/n).write_bytes(b)
            (p/'report.json').write_bytes(b'{}')
            self.assertFalse(verify(p,sha(files['manifest.json'])))
if __name__=='__main__':unittest.main()
