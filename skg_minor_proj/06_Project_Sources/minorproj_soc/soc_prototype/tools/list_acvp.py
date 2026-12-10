#!/usr/bin/env python3
"""List per-case firmware builds; keep unsupported interfaces visibly skipped."""
from common import *
for kind in ['keyGen','sigGen','sigVer']:
    data=json.loads((MLDSA/f'tests/vectors/ML-DSA-{kind}-FIPS204.json').read_text())
    for g in data['testGroups']:
        supported=kind=='keyGen' or (not g.get('externalMu',False) and
            (g['signatureInterface']=='internal' or g['preHash']=='pure'))
        for t in g['tests']:
            print(f'{kind},{g["tgId"]},{t["tcId"]},{"SUPPORTED" if supported else "SKIP_OUTSIDE_API"}')
