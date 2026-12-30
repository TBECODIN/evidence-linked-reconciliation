"""Verify bytes and row pointers against independently retained manifest digest.
Does not attest source truth, completeness outside provided files, or correctness of business policy."""
import argparse,hashlib,json,pathlib
def sha(b):return hashlib.sha256(b).hexdigest()
def verify(p,pin):
    try:
        raw=(p/'manifest.json').read_bytes()
        if sha(raw)!=pin:return False
        m=json.loads(raw)
        if set(m)!={'orders.csv','invoices.csv','report.json','reconciliation.csv'}:return False
        files={n:(p/n).read_bytes() for n in m}
        if any(sha(b)!=m[n] for n,b in files.items()):return False
        r=json.loads(files['report.json']);refs=[]
        for g in r['groups']:
            refs.extend(x['ref'] for x in g['orders']+g['invoices'])
        refs.extend(x['ref'] for x in r['exceptions'])
        seen=set()
        for ref in refs:
            name=ref['source'];i=ref['line'];b=files[name]
            if name not in ('orders.csv','invoices.csv') or type(i)!=int or i<2 or (name,i) in seen:return False
            if sha(b)!=ref['file_sha256'] or sha(b.splitlines(keepends=True)[i-1])!=ref['line_sha256']:return False
            seen.add((name,i))
        expected={(n,i) for n in ('orders.csv','invoices.csv') for i in range(2,len(files[n].splitlines(keepends=True))+1)}
        return seen==expected and len(seen)==r['input_rows']
    except (OSError,ValueError,KeyError,IndexError,TypeError):return False
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('package',type=pathlib.Path);a.add_argument('--pin',required=True);x=a.parse_args()
    ok=verify(x.package,x.pin);print(json.dumps({'byte_integrity_and_row_coverage':ok}));raise SystemExit(0 if ok else 1)
