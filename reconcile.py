"""Offline evidence-linked reconciliation prototype: two explicit CSV exports, no OCR."""
import argparse,csv,hashlib,io,json,re
from pathlib import Path
from datetime import date
from decimal import Decimal
from collections import defaultdict
HEADER=['order_id','vendor_id','date','quantity','total_usd']
MAX=2*1024*1024
def sha(b):return hashlib.sha256(b).hexdigest()
def encode(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def parse(raw,source):
    if len(raw)>MAX:raise ValueError('file exceeds cap')
    lines=raw.splitlines(keepends=True)
    if not lines:raise ValueError('empty CSV')
    def fields(line):
        # Contract: one physical line per record, strict UTF-8; no multiline fields.
        return next(csv.reader([line.decode('utf-8').rstrip('\r\n')],strict=True))
    if fields(lines[0])!=HEADER:raise ValueError('unsupported header')
    rows=[];exceptions=[]
    for i,line in enumerate(lines[1:],2):
        ref={'source':source,'line':i,'line_sha256':sha(line),'file_sha256':sha(raw)}
        try:
            values=fields(line)
            if len(values)!=len(HEADER):raise ValueError('wrong field count')
            r=dict(zip(HEADER,values))
            if not re.fullmatch(r'ORD-[0-9]{4,12}',r['order_id']):raise ValueError('invalid order ID')
            if not re.fullmatch(r'V-[0-9]{3,8}',r['vendor_id']):raise ValueError('invalid vendor ID')
            if not re.fullmatch(r'\d{4}-\d{2}-\d{2}',r['date']):raise ValueError('invalid date format')
            date.fromisoformat(r['date'])
            if not re.fullmatch(r'[1-9][0-9]{0,5}',r['quantity']):raise ValueError('invalid quantity')
            if not re.fullmatch(r'(?:0|[1-9][0-9]{0,8})\.[0-9]{2}',r['total_usd']):raise ValueError('invalid total')
            rows.append({'fields':r,'ref':ref})
        except (ValueError,UnicodeError,csv.Error,StopIteration) as e:
            exceptions.append({'reason':str(e),'ref':ref})
    return rows,exceptions,len(lines)-1
def run(orders,invoices):
    a,ae,an=parse(orders,'orders.csv');b,be,bn=parse(invoices,'invoices.csv')
    left=defaultdict(list);right=defaultdict(list)
    for r in a:left[r['fields']['order_id']].append(r)
    for r in b:right[r['fields']['order_id']].append(r)
    results=[]
    for ident in sorted(set(left)|set(right)):
        x=left[ident];y=right[ident];dif=[]
        if len(x)>1 or len(y)>1:status='duplicate_review'
        elif not x:status='invoice_without_valid_order'
        elif not y:status='order_without_valid_invoice'
        else:
            dif=[k for k in ('vendor_id','quantity','total_usd') if x[0]['fields'][k]!=y[0]['fields'][k]]
            status='mismatch' if dif else 'match'
        results.append({'order_id':ident,'status':status,'differences':dif,'orders':x,'invoices':y})
    exceptions=ae+be
    # Each valid row is retained even in duplicate/missing groups; malformed rows separately.
    assert sum(len(r['orders'])+len(r['invoices']) for r in results)+len(exceptions)==an+bn
    matched=sum((Decimal(r['orders'][0]['fields']['total_usd']) for r in results if r['status']=='match'),Decimal('0.00'))
    return {'scope':'Exact order ID, vendor, quantity and total; dates validated but not compared. Source values unverified. One line per record. No automatic payment approval.',
        'input_rows':an+bn,'valid_rows':len(a)+len(b),'rejected_rows':len(exceptions),
        'matched_total_usd':format(matched,'.2f'),'groups':results,'exceptions':exceptions}
def build(orders,invoices):
    report=run(orders,invoices)
    out=io.StringIO(newline='')
    w=csv.writer(out,lineterminator='\n');w.writerow(['order_id','status','different_fields','order_lines','invoice_lines'])
    for r in report['groups']:
        w.writerow([r['order_id'],r['status'],';'.join(r['differences']),';'.join(str(x['ref']['line']) for x in r['orders']),';'.join(str(x['ref']['line']) for x in r['invoices'])])
    files={'orders.csv':orders,'invoices.csv':invoices,'report.json':encode(report),'reconciliation.csv':out.getvalue().encode()}
    files['manifest.json']=encode({n:sha(b) for n,b in files.items()})
    return files
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('orders',type=Path);a.add_argument('invoices',type=Path);a.add_argument('output',type=Path);x=a.parse_args()
    def read(p):
        with p.open('rb') as f:return f.read(MAX+1)
    files=build(read(x.orders),read(x.invoices))
    x.output.mkdir(exist_ok=False)
    for n,b in files.items():(x.output/n).write_bytes(b)
    print(json.dumps({'manifest_sha256':sha(files['manifest.json']), 'report':json.loads(files['report.json'])},indent=2))
if __name__=='__main__':main()
