"""Exact file inventory verification. Excludes no files."""
import hashlib,json,sys
from pathlib import Path

def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def inventory(root):
    root=Path(root)
    if not root.is_dir(): raise ValueError('not a directory')
    result={p.relative_to(root).as_posix():sha(p) for p in sorted(root.rglob('*')) if p.is_file()}
    if not result:raise ValueError('empty inventory')
    return result

def verify(root,expected):
    actual=inventory(root)
    if actual!=expected:raise ValueError('inventory mismatch')
    return actual

if __name__=='__main__':
    if sys.argv[1]=='snapshot':
        Path(sys.argv[3]).write_text(json.dumps(inventory(sys.argv[2]),sort_keys=True,indent=2)+'\n',encoding='utf-8')
    else:
        verify(sys.argv[1],inventory(sys.argv[2]))
        print('PASS: byte-identical file inventory')
