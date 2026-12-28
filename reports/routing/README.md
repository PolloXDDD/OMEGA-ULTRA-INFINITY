# First routed 6 × 4 test chip

[GitHub Actions run 52193307421](https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY/actions/runs/52193307421) routed the digital core, extracted its RC network, assembled the full 1,000 × 1,000 passive grid and checked both layout streams. This archive preserves the reference version with a 230 nm discharge channel. **Keep this engineering sample out of the submission directory.** The analog interface can change independently of the routed core.

- [Original physical build ZIP](omega-physical-build.zip) contains GDSII, OASIS, LEF, CDL and both independent readouts.
- [Artifact identities](index.json), [source hashes](route.inputs), [digital output hashes](route.outputs) and [router log](route.log) identify the exact clock tree, constraints, core routing and parasitic extraction.
- [GDSII and OASIS geometry](evidence/geometry.json), [binary GDSII read](evidence/raw_gds.json) and [zero-tolerance comparison](evidence/streams.json) cover all 1,000,000 distinct Via4 intersections. The 16 drive connections are counted separately.
- The [conductor audit](evidence/gds/connectivity.json) traced the metal to 1,000 individual registers with no intervening buffer. The [GDSII](evidence/gds/taps.csv) and [OASIS](evidence/oas/taps.csv) sampling maps are identical. The grid stays isolated from both supplies.

OpenROAD reported 12,879, 6,270, 5,494, 264 and finally zero routing violations. The final router count applies to the core. It does not cover full-layout process rules, density, circuit equivalence or electrical behavior.

## Check the archive

Run from this directory with Python 3.12 and GNU coreutils. The ZIP retains its upstream digest and file names.

```bash
python3 - <<'PY'
from pathlib import Path
import hashlib, json, zipfile
meta = json.loads(Path('index.json').read_text())
item = next(a for a in meta['artifacts'] if a['name'] == 'omega-physical-build')
path = Path('omega-physical-build.zip')
assert item['digest'] == 'sha256:' + hashlib.sha256(path.read_bytes()).hexdigest()
with zipfile.ZipFile(path) as archive:
    assert archive.testzip() is None
    for line in archive.read('build/evidence/streams.sha256').decode().splitlines():
        digest, name = line.split()
        assert hashlib.sha256(archive.read(name)).hexdigest() == digest
    for path in Path('evidence').rglob('*'):
        if path.is_file():
            assert path.read_bytes() == archive.read('build/' + str(path))
PY
cmp evidence/gds/taps.csv evidence/oas/taps.csv
```
