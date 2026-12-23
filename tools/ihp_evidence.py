#!/usr/bin/env python3
"""Verify the stored Actions artifacts independently of runner availability.

--replay expands only the known LVS input members and reruns the six logic
tests and the 64-acquisition sweep using the local SG13G2 digital library.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from check_release import need, load, sha, file_sha, REPORTS

ROOT=REPORTS/'actions/ihp'
TOP='tt_um_polloxddd_omega'
EXPECTED={'macro-maximal','study-maximal','macro-antenna','study-drc','study-density','study-lvs','compressed-lvs'}

def check_db(z,rule,ref):
    tree=ET.fromstring(z.read(rule+'.lyrdb'))
    need(tree.findtext('top-cell')==TOP,rule)
    cats={node.findtext('name') for node in tree.findall('.//category') if node.find('name') is not None}
    records=Counter(x.findtext('category').strip("'") for x in tree.findall('.//item'))
    need(len(cats)>0,rule+' categories')
    n=sum(records.values())
    if ref:
        origin=ET.parse(REPORTS/ref)
        expected={node.findtext('name') for node in origin.findall('.//category') if node.find('name') is not None}
        need(cats==expected and n==0 and not origin.findall('.//item'),ref)
    need('Markers: '+str(n)+' ' in z.read('status.txt').decode(),rule+' status')
    result=dict(categories=len(cats),markers=n,rules=dict(sorted(records.items())))
    if rule=='maximal':
        log=z.read('maximal.log').decode()
        passes=re.findall(r'(?m)^Rule (.+?): ([0-9]+) error',log)
        need(len(passes)==292 and len(cats)==272 and n==0,'maximal coverage')
        need('Number of DRC errors for maximum rule set: 0' in log and
             'DRC run for maximum ruleSet completed in' in log, 'maximal completion')
        need(all(int(v)==0 for _,v in passes) and
             {k for k,v in passes if k.startswith('LU.')}=={'LU.a','LU.c','LU.c1','LU.d','LU.d1'},'latch-up')
        result['logged_rule_results']=len(passes)
        result['latchup_checks']=5
    return result

def replay_lvs(z,index,key):
    folder=Path('build/remote')/str(index['run'])/('ihp-'+key)
    folder.mkdir(parents=True,exist_ok=True)
    dest=folder/'lvs.extracted.cir'
    dest.write_bytes(z.read('lvs.extracted.cir'))
    subprocess.run(['bash','sim/extracted.sh',str(dest)],check=True)
    subprocess.run([sys.executable,'sim/acquire_test.py'],check=True)
    subprocess.run([sys.executable,'sim/interruptions.py'],check=True)
    for item in ['binding','results','acquisition','interruptions']:
        current=(Path('build/extracted')/(item+'.json')).read_bytes()
        need(current==(ROOT/key/(item+'.json')).read_bytes(),f'replay {key} {item}')

def check_lvs(z,index,key,replay):
    raw=z.read('lvs.extracted.cir')
    log=z.read('lvs.log').decode()
    need('Netlists match.' in log and 'strict port mode' in log,key)
    need(z.getinfo('lvs.lvsdb.zst').file_size>0,key+' database')
    binding=load('actions/ihp/'+key+'/binding')
    results=load('actions/ihp/'+key+'/results')
    sweep=load('actions/ihp/'+key+'/acquisition')
    need(binding['source_sha256']==sweep.pop('source_sha256')==sha(raw),key+' circuit')
    baseline=load('logic/lvs_binding')
    for field in ('instances','masters','all_supply_pairs_checked','mesh_terminals',
                  'selected_bank_sizes','distinct_receivers','verilog_library_sha256'):
        need(binding[field]==baseline[field],key+' '+field)
    need(results==load('logic/lvs_results'),key+' logic')
    original=load('logic/acquisition')
    original.pop('source_sha256')
    need(sweep==original,key+' digital sweep')
    aborts=load('actions/ihp/'+key+'/interruptions')
    ref=load('logic/interruptions')
    need(aborts.pop('input_sha256')==sha(raw),key+' aborts source')
    ref.pop('input_sha256')
    need(aborts==ref,key+' interrupted programs')
    if key=='compressed-lvs':
        masks=json.loads(z.read('oasis_masks.json'))
        previous=load('actions/submission/masks')
        for data in (masks,previous):
            for row in data['inputs']:
                row.pop('path')
        need(masks==previous,'compressed TT mask comparison')
    if replay:
        replay_lvs(z,index,key)
    return dict(strict_lvs_match=True,extracted_sha256=sha(raw),cells=binding['instances'],
                mesh_terminals=binding['mesh_terminals'],digital_test_cycles=results['cycles'],
                interrupted_cases=len(aborts['interruptions']),digital_sweep_bits=sweep['bits_read'],digital_sweep_mismatches=sweep['mismatches'])

def verify(replay=False):
    index=load('actions/ihp/index')
    versions=Path('config/versions.env').read_text()
    pdk=re.search('(?m)^export IHP_LAYOUT_REV=([a-f0-9]{40})$',versions)[1]
    cdl=Path('netlist')/(TOP+'.cdl')
    sources={'macro':file_sha('gds/'+TOP+'.gds'),
             'study':file_sha('study/omega_fill_study.oas'),
             'compressed':load('actions/submission/artifacts')['matched_files'][TOP+'.oas']}
    refs={'macro-antenna':'physical/antenna.lyrdb','study-density':'fill/density.lyrdb',
          'study-drc':'physical/drc.lyrdb'}
    data={}
    need(EXPECTED==set(index['items']),'IHP job set')
    for key,item in sorted(index['items'].items()):
        stream,rule=key.split('-')
        path=ROOT/(key+'.zip')
        need(item['digest']=='sha256:'+file_sha(path) and item['size_in_bytes']==path.stat().st_size,path)
        need(item['url'].endswith(f"/runs/{index['run']}/job/{item['job']}"),key)
        with ZipFile(path) as z:
            need(len(z.namelist())==len(set(z.namelist())) and z.testzip() is None,key+' archive')
            need(z.read('pdk_revision.txt').decode().strip()==pdk,key+' PDK')
            inputs=z.read('inputs.sha256').decode().splitlines()
            need(len(inputs)==2 and inputs[0].split()[0]==sources[stream],key+' stream')
            need(inputs[1].split()==[file_sha(cdl),str(cdl)],key+' reference')
            if rule=='maximal':
                directory=REPORTS/('physical' if stream=='macro' else 'fill')
                for extension in ('log','lyrdb'):
                    member='maximal.'+extension
                    need((directory/member).read_bytes()==z.read(member),key+' '+extension)
            result=(check_lvs(z,index,key,replay) if rule=='lvs' else check_db(z,rule,refs.get(key)))
            need(item['conclusion']==('failure' if result.get('markers') else 'success'),key+' conclusion')
            data[key]=dict(job=item['job'],input_sha256=sources[stream],**result)
    return dict(workflow_run=index['run'],pdk_revision=pdk,checks=data)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--replay',action='store_true')
    opt=parser.parse_args()
    print(json.dumps(verify(opt.replay),indent=2))
