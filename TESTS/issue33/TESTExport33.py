"""TEST v33 offline ABI and build manifest. Read Foundry artifacts. Never connect to a chain."""
from pathlib import Path
from hashlib import sha256
import subprocess as sp
import json,sys
if not __debug__ or len(sys.argv)!=3:raise SystemExit('TESTExport33.py ARTIFACT_DIR NEW_DIR')
root=Path(__file__).resolve().parents[2]
art,out=map(Path,sys.argv[1:])
out.mkdir(mode=0o700)
def sha(b):return sha256(b).hexdigest()
def put(name,obj):
    b=(json.dumps(obj,indent=2,ensure_ascii=False)+'\n').encode()
    (out/name).write_bytes(b)
    return sha(b)
def cmd(*args):return sp.check_output(args,text=True,cwd=root).strip()
def keccak(x):return cmd('cast','keccak',x)
v={'version':33,'source':cmd('git','rev-parse','HEAD'),'tree':cmd('git','rev-parse','HEAD^{tree}'),
   'scope':'TEST v33 build identity only','deployed':False,'viaIR':False,'contracts':{}}
for n in ('TESTNESP33','TESTFixedFeeValidator','MockERC20'):
    path=art/(n+'.sol')/(n+'.json')
    a=json.loads(path.read_bytes())
    m=a['metadata'];s=m['settings']
    assert m['compiler']['version'].startswith('0.8.24+') and s['evmVersion']=='cancun' and s['optimizer']=={'enabled':True,'runs':200}
    assert not s.get('viaIR') and all(keccak((root/f).read_text())==d['keccak256'] for f,d in m['sources'].items())
    byte=a['bytecode']['object'];run=a['deployedBytecode']['object']
    x={'source':s['compilationTarget'],'compiler':m['compiler']['version'],'evm':s['evmVersion'],'optimizer':s['optimizer'],
       'artifact_sha256':sha(path.read_bytes()),'abi_sha256':put(n+'.abi.json',a['abi']),
       'selectors':a['methodIdentifiers'],'events':{},'immutableReferences':a['deployedBytecode'].get('immutableReferences',{})}
    for e in a['abi']:
        if e['type']=='event':
            sig=e['name']+'('+','.join(i['type'] for i in e['inputs'])+')'
            x['events'][sig]=keccak(sig)
    for k,obj in [('creation',byte),('runtime',run)]:
        raw=bytes.fromhex(obj[2:])
        x[k+'_bytes']=len(raw);x[k+'_sha256']=sha(raw);x[k+'_keccak256']=keccak(obj)
        (out/(n+'.'+k+'.hex')).write_text(obj+'\n')
    (out/path.name).write_bytes(path.read_bytes())
    v['contracts'][n]=x
put('TEST-manifest.json',v)
(out/'TEST-SHA256SUMS').write_text(''.join(sha(f.read_bytes())+'  '+f.name+'\n' for f in sorted(out.iterdir())))
print(v['contracts']['TESTNESP33']['runtime_keccak256'])
