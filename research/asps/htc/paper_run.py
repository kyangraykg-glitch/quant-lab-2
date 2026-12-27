"""One daily command for the approved paper observation: integrity checks, then HTC-A, then the HTC-B comparison record.

  python ../data_expansion/fetch_paper.py     (fetch first; keys from the environment, never printed)
  python paper_run.py YYYY-MM-DD              (the latest completed session)

paper_observe.py is unchanged. If a check fails, neither record is written. No order is ever placed."""
import json
import sys

import paper_integrity as PI
import paper_observe as PO
import paper_observe_b as PB


def run(asof):
    revisions = PI.preflight(asof, json.loads(PO.CFG.read_text()))
    PO.run(asof)
    PB.run(asof)
    if revisions:
        print(f"WARNING: {len(revisions)} unresolved provider revision(s): {', '.join(revisions[:5])}")


if __name__ == "__main__":
    run(sys.argv[1])
