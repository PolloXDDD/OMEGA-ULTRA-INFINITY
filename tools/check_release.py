#!/usr/bin/env python3
"""Cross-check the files and evidence of this specific revision, without a PDK.

This is an integrity check, not a replacement for DRC, LVS, simulation, or make audit.
With --record, write a fresh summary of the measured results. By default require an
exact match to the archived summary. Designed to work on a downloaded zip.
"""
from collections import Counter
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

REPORTS = Path("reports")
DEST = REPORTS / "validation.json"

def need(condition, context):
    if not condition:
        raise ValueError("Evidence mismatch: " + str(context))

def sha(data):
    return hashlib.sha256(data).hexdigest()

def file_sha(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def load(name):
    return json.loads((REPORTS/(name+'.json')).read_text())

def log(name):
    return (REPORTS/(name+'.log')).read_text()

def db(file):
    categories = 0
    markers = Counter()
    top = None
    with (gzip.open(file, 'rb') if str(file).endswith('.gz') else Path(file).open('rb')) as src:
        for _, elem in ET.iterparse(src):
            if elem.tag == 'item':
                markers[elem.findtext('category').strip("'")] += 1
                elem.clear()
            elif elem.tag == 'category' and elem.find('name') is not None:
                categories += 1
            elif elem.tag == 'top-cell':
                top = elem.text
    need(top == 'tt_um_polloxddd_omega' and categories > 0, file)
    return dict(categories=categories, markers=sum(markers.values()), rules=dict(sorted(markers.items())))

def density(folder):
    data = re.findall(r'(\w+)\s+Density % =\s+([0-9.]+)%', log(folder+'/density'))
    need(len(data)==10, folder)
    return {k:float(v) for k,v in data}

def streams():
    files = load('streams')
    need(files['identical'] and files['cells']==74 and files['tolerance_nm']==0, 'stream comparison')
    measurements = load('geometry')['streams']
    need(len(measurements)==len(files['files'])==2, 'stream count')
    for a,b in zip(measurements, files['files']):
        need(a['path']==b['path'] and a['sha256']==b['sha256']==file_sha(a['path']), a['path'])
        need(a['bbox_nm']==[[0,0],[1724160,710640]], 'macro')
        need(a['rows_M4']==a['columns_M5']==1000 and a['unique_pairs']==a['joints_V4']==1000000, 'array')
        need(a['missing']==a['duplicate']==0 and a['injection_V4']==16, 'cuts')
        need(a['grid_hash_sorted_nm']==measurements[0]['grid_hash_sorted_nm'], 'geometry')
    gds, oas = [a['sha256'] for a in measurements]
    grid = measurements[0]['grid_hash_sorted_nm']
    for folder,digest in [('',gds),('oasis/',oas)]:
        con = load(folder+'connectivity')
        need(con['sha256']==digest and con['distinct_PD_and_grid'] and not con['mesh_on_external_pin'], 'conductors')
        need(con['exciter_count']==1 and con['connected_feed_vias']==16 and con['external_pin_count']==45, 'drive')
        need(con['bank_nets']==21 and con['connected_gate_crossings']==2000, 'gates')
        need(con['unique_row_receiver_paths']==con['distinct_Y']==con['protected_taps']==con['verified_distinct_sampling_flops']==1000, 'capture')
    with (REPORTS/'taps.csv').open() as f:
        taps=list(csv.DictReader(f))
    need(len(taps)==len({row['ff'] for row in taps})==1000, 'register count')
    for i,row in enumerate(taps):
        need(int(row['row'])==i and int(row['M4_y_nm'])==41895+630*i and int(row['bank'])==i//48, row)
    need(file_sha(REPORTS/'taps.csv')==file_sha(REPORTS/'oasis/taps.csv'), 'taps')
    controls = load('negative_controls')
    need(controls['original_sha256']==gds and len(controls['controls'])==3 and
         all(c['rejected'] and c['mutated_sha256']!=gds for c in controls['controls']), 'negative controls')
    check = load('glb')
    need(check['input_sha256']==gds and check['models'][1]['counts']=={'50':1000,'66':1000000,'67':1000}, 'GLB')
    for m in check['models']:
        need(file_sha(m['file'])==m['sha256'], m['file'])
    view = load('viewer')
    browser = load('viewer_test')
    need(view['input_sha256']==browser['gds_sha256']==load('renders')['sha256']==gds, 'viewer GDS')
    need(file_sha(view['file'])==browser['html_sha256']==view['sha256'], 'viewer')
    need(file_sha(REPORTS/'taps.csv')==view['tap_map_sha256'] and view['verified_rectangles']==1002000, 'viewer rows')
    tt = load('actions/tt_masks')
    need(tt['inputs'][0]['sha256']==gds and tt['matching_masks_ignoring_identical_duplicates'], 'TT masks')
    tc = load('actions/tt_connectivity')
    need(tt['inputs'][1]['sha256']==tc['sha256'] and tc['verified_distinct_sampling_flops']==1000 and tc['distinct_PD_and_grid'], 'TT OASIS')
    return dict(gds_sha256=gds, oas_sha256=oas, grid_sha256=grid, pairs=1000000, feed_vias=16,
                distinct_registers=len(taps), captured_banks=21, isolated_from_power=True)

def simulation(s):
    m = load('electrical/modal')
    for src in ('current', 'spatial','modal'):
        need(load('electrical/'+src)['layout_sha256']==s['gds_sha256'],src)
    for src in ('field','modal','typical','heavy','waveforms'):
        need(load('electrical/'+src)['grid_hash']==s['grid_sha256'],src)
    need(m['nodes']==2000000 and m['via_branches']==1000000 and m['injections']==16 and m['line_segments']==1998000, 'modal network')
    need(m['max_relative_error_n23']<1e-7, 'modal cross-check')
    for name, target in {'route.spef':load('electrical/loads')['spef_sha256'], **load('logic/cones')['inputs']}.items():
        with gzip.open(Path('checkpoints')/(name+'.gz')) as f:
            need(sha(f.read())==target, name)
    total=0
    runs=load('electrical/waveforms')['runs']
    need(len(runs)==len({(r['group'],r['name']) for r in runs})==22, 'ngspice')
    for run in runs:
        prefix=REPORTS/'electrical/waves'/run['group']/run['name']
        raw=gzip.decompress(prefix.with_suffix('.dat.gz').read_bytes())
        need(file_sha(prefix.with_suffix('.cir.in'))==run['deck_sha256'] and sha(raw)==run['trace_sha256'], prefix)
        need(len(raw.splitlines())==1+run['rows'], prefix)
        total+=run['rows']
    paths=load('electrical/paths')['experiments']
    need(len(paths)==8 and all(x['passed'] for x in paths), 'time-domain tests')
    return dict(transients=len(runs), recorded_points=total, path_tests=len(paths),
                worst_D_settled_ns=max(x['D_enter_10pct_ns'] for x in paths),
                max_spatial_spread_mV=max(x['max_spread_mV'] for x in load('electrical/spatial')['cases']))

def readout(s, name, count):
    data=load('electrical/'+name)
    need(data['layout_sha256']==s['gds_sha256'],name+' masks')
    need(data['spef_sha256']==load('electrical/loads')['spef_sha256'],name+' parasitics')
    runs=data['experiments']
    need(len(runs)==len({x['run'] for x in runs})==count, name+' run count')
    total=0
    for x in runs:
        prefix=REPORTS/'electrical'/name/x['run']
        raw=gzip.decompress(prefix.with_suffix('.dat.gz').read_bytes())
        need(file_sha(prefix.with_suffix('.cir.in'))==x['deck_sha256'] and sha(raw)==x['trace_sha256'], prefix)
        need(len(raw.splitlines())==1+x['samples'],prefix)
        total+=x['samples']
        need(x['limit_ns']==2.5074, prefix)
    return data,dict(transients=len(runs),recorded_points=total)

def sequence(s):
    data,summary=readout(s,'sequence',26)
    cases=data['experiments']
    with (REPORTS/'taps.csv').open() as file:
        taps=list(csv.DictReader(file))
    for x in cases:
        need(x['target_ff']==taps[x['physical_row']]['ff'],x['run'])
        need(x['observed_Q']==x['expected_Q']==1-x['level'],x['run'])
        need(x['limit_ns']==data['libraries'][x['process']]['max_transition_ns'][x['first_cell_pin']],x['run'])
    for mode in ('static','pulse'):
        batch=[c for c in cases if c['mode']==mode and c['max_step_ns']==.5]
        need(len(batch)==len({(c['level'],c['scenario']) for c in batch})==12,mode)
        profile=data['counts'][mode]
        need(profile['captures']==profile['Q_matches']==12,mode)
        for port in ('first_pin','D'):
            crossings=[max(c[port]['slew_ns'].values(),default=0) for c in batch]
            need(max(crossings)==profile[port]['max_slew_ns'] and
                 sum(v>2.5074 for v in crossings)==profile[port]['cases_over_limit'],mode+port)
    summary.update(modes=data['counts'],refinement=data['step_checks'])
    return summary

def coupled(s):
    data,summary=readout(s,'coupled',8)
    hood=data['neighborhood']
    need(hood['resistors']==28 and hood['capacitors']==44,'neighborhood RC')
    expected={('sense_n[474]','sense_n[475]'):0.225713, ('sense_n[475]','sense_n[483]'):61.3425,
              ('sense_ff[478]','sense_n[475]'):61.4522}
    need({tuple(x['nets']):x['fF'] for x in hood['couplings']}==expected,'coupling terms')
    summary['cases']={}
    for run in data['experiments']:
        need(set(run['captures'])=={'474','475','478','483'},run['run'])
        for key,values in run['captures'].items():
            goal=1 if key=='483' else 1-run['level']
            need(values['expected_Q']==goal and abs(values['Q_after_V']/run['VDD']-goal)<.1,run['run'])
        summary['cases'][run['run']]=dict(captures=4,max_D475_ns=max(run['D_ns_20_80'].values(),default=None),
                                        exceeds_limit=run['over_limit'])
    summary['explicit_couplings']=len(expected)
    summary['captures']=sum(x['captures'] for x in summary['cases'].values())
    return summary

def logic():
    need('Netlists match.' in log('physical/lvs') and 'strict port mode' in log('physical/lvs'), 'LVS')
    b=load('logic/lvs_binding')
    need(file_sha(b['source'])==b['source_sha256'] and b['mesh_terminals']==2001 and b['instances']==24868, 'LVS binding')
    cones=load('logic/cones')
    need(cones['mismatches']==0 and cones['matched_sink_pins']==11998, 'cones')
    gl=load('logic/lvs_results')
    need(gl['observed_receiver_transitions']==1000 and gl['disjoint_banks']==21 and gl['cycles']==17488, 'LVS exercise')
    counts=load('logic/full')['counts']
    need(counts['SAT']+counts['UNSAT']+counts['INDETERMINATE']==counts['exact']+counts['stream']==370, 'RTL')
    need('PASS packets=19376 cycles=181989' in log('logic/rtl'), 'RTL run')
    bounds=load('logic/bounds')
    need(bounds['passed'] and bounds['cycles']==688115 and len(bounds['results'])==4, 'limits')
    need([item['expected'] for item in bounds['results']]==['UNSAT','SAT','SAT','INDETERMINATE'], 'limit results')
    need(bounds['results'][2]['verified_witness_bits']==2000, 'stream witness')
    l,r = [load('logic/host_'+kind) for kind in ('rtl','route')]
    need(l['cases']==r['cases'] and l['compiler_truth_cases']==r['compiler_truth_cases']==3620, 'host')
    tables=load('logic/tables')
    need(tables['passed'] and tables['programs']==tables['functions']*tables['seeds']*2==4096, 'truth tables')
    need(tables['rtl_sha256']==file_sha('rtl/omega_core.v') and
         tables['testbench_sha256']==file_sha('sim/tb.sv'),'table inputs')
    need(tables['outcomes']=={'exact':{'SAT':2040,'UNSAT':8},
                              'stream':{'SAT':1024,'INDETERMINATE':1024}}, 'table outcomes')
    need(tables['witness_bits_read']==9192 and sum(tables['exact_trials'].values())==2048,'table witnesses')
    aborts=load('logic/interruptions')
    need(aborts['input_sha256']==b['source_sha256'],'abort test source')
    tests=aborts['interruptions']
    need(len(tests)==14 and all(t['discarded_both_pages'] and t['recovered_sat'] for t in tests),'abort handling')
    need({(t['phase'],t['abort']) for t in tests}=={(p,q) for q in ['rst_n','ena']
         for p in ['SHIFT','ARM','WAIT_RX','CAPTURE','STORE','STREAM','RUN']},'abort coverage')
    need(aborts['stale_answers']==0 and aborts['pending_read_accepted_after_ready'] and
         aborts['completed_contradiction_result']=='UNSAT' and aborts['completed_contradiction_trials']==8,'recovery')
    return dict(rtl=counts,interrupted_cases=len(tests),truth_table_tests=tables['programs'],longest_stream_tokens=bounds['results'][2]['tokens'],
                max_exact_cycles=bounds['results'][0]['cycles_after_finish'], extracted_cells=b['instances'],
                extracted_cycles=gl['cycles'], extracted_outcomes=gl['outcomes'])

def check_fill(s):
    masks=load('fill/masks')
    fp=load('fill/layer_policy')
    geo=load('fill/geometry')['streams'][0]
    need(fp['macro']['sha256']==masks['inputs'][0]['sha256']==s['gds_sha256'], 'study input')
    need(geo['sha256']==fp['study']['sha256']==masks['inputs'][1]['sha256']==file_sha(geo['path']), 'study output')
    need(geo['grid_hash_sorted_nm']==s['grid_sha256'] and geo['unique_pairs']==1000000, 'study array')
    need(len(masks['additional_fill_masks'])==9 and masks['identical_including_multiplicity'], 'study masks')
    need(not fp['macro']['disallowed'] and fp['study']['disallowed']==sorted(masks['additional_fill_masks']), 'layer restrictions')
    result=db(REPORTS/'fill/density.lyrdb')
    need(result['markers']==0, 'study density')
    need(db(REPORTS/'fill/trial/density.lyrdb')['rules']=={'M2.j':1},'initial fill trial')
    alt=load('fill/geometry_gds')['streams'][0]
    compare=load('fill/streams')
    need(compare['identical'] and compare['tolerance_nm']==0 and compare['cells']==88,'study hierarchy')
    for row,rec,ext in zip([alt,geo],compare['files'],['gds','oas'],strict=True):
        need(row['sha256']==rec['sha256']==file_sha(rec['path']),ext+' fill stream')
        need(row['grid_hash_sorted_nm']==s['grid_sha256'] and row['unique_pairs']==1000000,ext+' filled array')
        con=load('fill/'+ext+'/connectivity')
        need(con['sha256']==rec['sha256'] and con['distinct_PD_and_grid'] and
             con['verified_distinct_sampling_flops']==1000 and not con['mesh_on_external_pin'],ext+' study nets')
        need(file_sha(REPORTS/'fill'/ext/'taps.csv')==file_sha(REPORTS/'taps.csv'),ext+' study taps')
    need(db(REPORTS/'fill/gds/density.lyrdb')==result,'density of the filled GDS')
    need(density('fill/gds')==density('fill'),'same density percentages')
    return dict(sha256=geo['sha256'],gds_sha256=alt['sha256'],compared_cells=88,verified_receivers=1000,
                density=result,excluded_from_tt=fp['study']['disallowed'])

def prechecks(s):
    from zipfile import ZipFile
    runs={}
    for folder in sorted((REPORTS/'actions').glob('[0-9]*')):
        rec=json.loads((folder/'summary.json').read_text())
        need(s['gds_sha256']==rec['gds_sha256'],folder)
        z=folder/'precheck_reports.zip'
        need('sha256:'+file_sha(z)==rec['digest'] and z.stat().st_size==rec['zip_bytes'],z)
        with ZipFile(z) as archived:
            for filename in ('results.md','results.xml'):
                need(archived.read(filename)==(folder/filename).read_bytes(),folder)
            cases=ET.fromstring(archived.read('results.xml')).findall('.//testcase')
            need(len(cases)==10 and not any(len(x) for x in cases),folder)
            need([t.get('name') for t in cases]==rec['passed'],folder)
            for filename in ('drc_sg13g2.xml','drc_pin_label.xml','drc_zero_area.xml'):
                tree=ET.fromstring(archived.read(filename))
                need(not tree.findall('.//item') and tree.findtext('top-cell')=='tt_um_polloxddd_omega',filename)
        runs[folder.name]=dict(passed=len(cases),url=rec['run_url'])
    need(runs, 'remote checks')
    remote=load('actions/submission/geometry')['streams']
    local=[load('geometry')['streams'][0],load('actions/tt_geometry')['streams'][0]]
    for a,b in zip(local,remote,strict=True):
        a.pop('path'); b.pop('path')
        need(a==b,'remote TT metrology')
    r=load('actions/submission/masks')
    l=load('actions/tt_masks')
    for report in (r,l):
        for entry in report['inputs']:
            entry.pop('path')
    need(r==l,'remote TT masks')
    local=ET.parse(REPORTS/'tiny/results.xml').findall('.//testcase')
    need(len(local)==10 and not any(len(t) for t in local),'local TT')
    need([t.get('name') for t in local]==rec['passed'],'same precheck cases')
    need(db(REPORTS/'tiny/drc_sg13g2.xml')==db(REPORTS/'physical/drc.lyrdb'),'GDS DRC')
    for rel in ('drc_pin_label.xml','drc_zero_area.xml'):
        need(not ET.parse(REPORTS/'tiny'/rel).findall('.//item'), rel)
    runs['local']=dict(passed=len(local),path='reports/tiny/results.xml')
    return runs

def sweep_record():
    acq=load('logic/acquisition')
    need(acq['source_sha256']==file_sha(REPORTS/'physical/lvs.extracted.cir'), 'acquisition source')
    need(acq['bits_read']==64000 and acq['mismatches']==0 and acq['distinct_observed_words']==2,'sweep')
    need(len(acq['records'])==64,'64 acquisitions')
    seen=set()
    for v in acq['records']:
        base,invert,wait=v['baseline'],v['invert'],v['wait_clocks']
        seen.add((base,invert,wait))
        need(base in (0,1) and invert in (0,1) and 1<=wait<=16, 'drive')
        word=int(v['bitmap_x999_to_x0_hex'],16)
        need(word==((1<<1000)-1)*(base^invert) and v['busy_clocks']==21*(wait+2), 'readback')
    need(len(seen)==64, 'sweep dimensions')
    return {k:v for k,v in acq.items() if k!='records'}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--record', action='store_true')
    opt=ap.parse_args()
    s=streams()
    data = dict(scope='Consistency of archived evidence. Not fabrication approval or silicon results.',
                streams=s, electrical=simulation(s), logic=logic())
    data['sequence']=sequence(s)
    data['coupled']=coupled(s)
    data['physical']={k:db(REPORTS/'physical'/(k+'.lyrdb')) for k in ('drc','antenna','density')}
    need(data['physical']['drc']['markers']==0 and data['physical']['antenna']['markers']==0, 'primary DRC')
    need(data['physical']['density']['markers']==9, 'prefill density')
    rpt=REPORTS/'physical/antenna_repeat'
    need((rpt/'antenna.rc').read_text().strip()=='KLayout return code 0', 'antenna return code')
    need((rpt/'antenna.inputs').read_text().split()[0]==s['gds_sha256'],'antenna input')
    need(file_sha(rpt/'antenna.lyrdb')==file_sha(REPORTS/'physical/antenna.lyrdb'), 'antenna repeat')
    data['antenna_repeat']=dict(klayout_exit=0,identical_report=True)
    data['prefill_percent']=density('physical')
    data['study']=check_fill(s)
    data['study_percent']=density('fill')
    data['tt_prechecks']=prechecks(s)
    data['acquisition']=sweep_record()
    from ihp_evidence import verify
    data['ihp']=verify()
    from delivery import verify as verify_delivery
    data['delivery']=verify_delivery()
    if opt.record:
        DEST.write_text(json.dumps(data, indent=2)+'\n')
    else:
        need(data==load('validation'), 'reports/validation.json')
    print('PASS file and evidence consistency. Pre-fill macro has 9 density markers. No fabrication sign-off.')

if __name__=='__main__':
    main()
