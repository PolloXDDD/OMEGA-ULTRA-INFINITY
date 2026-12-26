#!/usr/bin/env python3
"""Validate the Tiny Tapeout package, datasheet and synthesized processor from GitHub."""
from contextlib import contextmanager
import gzip
import json
from pathlib import Path
from zipfile import ZipFile

from check_release import REPORTS, file_sha, load, need, sha

ROOT = REPORTS / 'actions/delivery'
TOP = 'tt_um_polloxddd_omega'
REPO = 'https://github.com/PolloXDDD/OMEGA-ULTRA-INFINITY'


@contextmanager
def archive(entry, name):
    path = ROOT / (name + '.zip')
    need(entry['name'] == name and path.stat().st_size == entry['size_in_bytes'], path)
    need('sha256:' + file_sha(path) == entry['digest'], path)
    need(entry['run_url'].startswith(REPO + '/actions/runs/'), name + ' origin')
    need(entry['url'] == entry['run_url'] + '/artifacts/' + str(entry['id']), name + ' URL')
    with ZipFile(path) as z:
        need(z.testzip() is None and len(set(z.namelist())) == len(z.namelist()), path)
        yield z


def match(z, member, source):
    expected = Path(source).read_bytes()
    if str(source).endswith('.gz'):
        expected = gzip.decompress(expected)
    need(z.read(member) == expected, 'archived ' + member)


def verify():
    idx = load('actions/delivery/index')
    need(len({item['commit'] for item in idx.values()}) == 1, 'common source commit')
    with archive(idx['submission'], 'tt_submission') as tt:
        meta = json.loads(tt.read('tt_submission/commit_id.json'))
        need(meta['commit'] == idx['submission']['commit'] and meta['repo'] == REPO, 'TT source')
        need(meta['workflow_url'] == idx['submission']['run_url'], 'TT workflow')
        need(json.loads(tt.read('tt_submission/pdk.json')) == {'PDK': 'ihp-sg13g2'}, 'TT PDK')
        docs = sorted(p.as_posix() for p in Path('docs').glob('*.md'))
        need(sorted(f for f in tt.namelist() if f.startswith('docs/')) == docs, 'TT guides')
        for name in ('info.yaml', 'LICENSE', *docs):
            match(tt, name, name)
        for ext, source in [('.gds', 'gds/'+TOP+'.gds'), ('.lef', 'lef/'+TOP+'.lef'), ('.v', 'src/project.v')]:
            match(tt, 'tt_submission/'+TOP+ext, source)
        digests = {ext: sha(tt.read('tt_submission/'+TOP+'.'+ext)) for ext in ('gds', 'oas')}
        for stream in load('actions/submission/geometry')['streams']:
            need(stream['sha256'] == digests[stream['path'].split('.')[-1]], 'submission geometry')
        need(digests['oas'] == load('actions/tt_connectivity')['sha256'], 'submitted OASIS connectivity')
        need(digests['oas'] == load('actions/submission/artifacts')['matched_files'][TOP+'.oas'], 'OASIS LVS')

    with archive(idx['datasheet'], 'PDF') as pdf:
        match(pdf, 'datasheet.pdf', 'output/pdf/TT_datasheet.pdf')
        need(pdf.read('datasheet.pdf').startswith(b'%PDF-'), 'datasheet PDF')

    with archive(idx['processor'], 'omega-sg13g2-synthesis') as synth:
        match(synth, 'core.v', 'checkpoints/core.v.gz')
        pairs = {'full': 'full', 'quick': 'quick', 'cones': 'cones', 'bounds/bounds': 'bounds',
                 'tables/tables': 'tables', 'extracted/acquisition': 'acquisition',
                 'extracted/binding': 'lvs_binding', 'extracted/results': 'lvs_results',
                 'extracted/interruptions': 'interruptions'}
        for member, src in pairs.items():
            match(synth, member+'.json', REPORTS/'logic'/(src+'.json'))
        for step in ('rtl', 'mapped', 'routed', 'bounds', 'tables', 'extracted', 'sweep', 'interruptions'):
            need(any(line.startswith(b'PASS ') for line in synth.read(step+'.log').splitlines()), step+' log')
        gates = sha(synth.read('core.v'))

    return dict(commit=meta['commit'], submission_url=meta['workflow_url'],
                submission_sha256=idx['submission']['digest'].split(':')[1],
                layout_sha256=digests, matched_guides=docs, datasheet_url=idx['datasheet']['run_url'],
                processor_url=idx['processor']['run_url'], matching_gate_netlist=gates,
                matching_digital_reports=len(pairs))


if __name__ == '__main__':
    print(json.dumps(verify(), indent=2))
