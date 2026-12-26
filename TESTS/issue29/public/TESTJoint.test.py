"""TEST negative controls against the actual offline coverage report."""
import copy
import json
import sys
from pathlib import Path
from TESTJoint import CORE, ZERO, FUTURE, verify_joint

data=json.loads(Path(sys.argv[1]).read_bytes())
assert verify_joint(data)['passed']
def reject(fn):
    broken=copy.deepcopy(data)
    fn(broken)
    try:
        verify_joint(broken)
    except ValueError:
        return
    raise AssertionError("Invalid coverage accepted")
def remove(layer,key):
    return lambda obj:obj['branches'][layer].__setitem__(key,False)
other=next(k for k,v in data['branches']['receipts'].items() if v)
reject(remove("receipts",other))
reject(remove("zeroOnly",ZERO))
reject(remove("future",FUTURE))
reject(remove("union",ZERO))
reject(lambda obj:obj['branches']['receipts'].pop(ZERO))
reject(lambda obj:obj['source'].update({CORE:'0'*64}))
reject(lambda obj:obj['rows']['receipts'].update({CORE:obj['rows']['receipts'][CORE].replace('265/267','264/267')}))
reject(lambda obj:obj.update(receiptOnlyPass=True))
print("TEST joint report and eight rejection controls passed")
