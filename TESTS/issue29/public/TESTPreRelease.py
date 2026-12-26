"""TEST fail before any signing job if the isolated journey fails the receipt-only rule."""
import json
from pathlib import Path
import sys
from TESTFinal import coverage
from TESTTransport import require


def verify(run, evidence):
    evidence.mkdir(parents=True, exist_ok=False)
    replay=run/"TEST-replay.json"
    doc=json.loads(replay.read_bytes())
    require(doc["rehearsal"] is True and doc["chainId"]==84532, "offline rehearsal required")
    summary=coverage(replay,evidence)
    print("TEST receipt-only missing branches:", summary["missingFromReceipts"],flush=True)
    require(summary["receiptOnlyPass"], "receipt-only gate remains closed before funding and deployment")


if __name__=="__main__":
    verify(Path(sys.argv[1]),Path(sys.argv[2]))
