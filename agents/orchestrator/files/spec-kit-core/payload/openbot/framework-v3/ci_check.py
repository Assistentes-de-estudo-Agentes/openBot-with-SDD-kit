#!/usr/bin/env python3
"""Independent CI entrypoint. Run a trusted copy, not the candidate's copy."""
import argparse, json, subprocess, sys
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__); p.add_argument('--project',required=True);p.add_argument('--feature',required=True);p.add_argument('--approved-policy-sha256',required=True);p.add_argument('--run',required=True);a=p.parse_args()
gate=Path(__file__).resolve().parent.parent/'quality-tools'/'gate.py'
base=[sys.executable,str(gate)]
args=['--project',a.project,'--feature',a.feature,'--approved-policy-sha256',a.approved_policy_sha256]
# Existing independent audits/TDD are required, then rerun the technical checks in CI.
for action,tail in [('verify',['--run',a.run]),('run',[]),('verify',['--run',a.run])]:
    r=subprocess.run(base+[action]+args+tail)
    if r.returncode: sys.exit(r.returncode)
print('CI technical rerun PASS; prior audit receipt verified against unchanged snapshot.')
