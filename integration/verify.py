import pathlib,hashlib,json,sys
def snapshot():
    result={}
    for folder in ('BuyIt','trial1'):
        for f in pathlib.Path(folder).rglob('*'):
            s=f.stat()
            result[str(f)]=[s.st_mtime_ns,hashlib.file_digest(f.open('rb'),'sha256').hexdigest() if f.is_file() else None]
    return result
a=snapshot()
p=pathlib.Path('integration/baseline.json')
if not p.exists(): p.write_text(json.dumps(a))
b=json.loads(p.read_text())
print(len(a),[k for k in a.keys() | b.keys() if a.get(k)!=b.get(k)][:20])
