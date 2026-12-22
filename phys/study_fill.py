# Run inside the KLayout application using -zz -r, see phys/study.sh.
# Separate die-fill feasibility study. Never place this output in gds/ or tt_submission/.
# IHP's fill generators are used with a macro-local clipping domain and chosen
# inter-filler spacings. No PDK rule deck is modified.
import pya,os
cv=pya.CellView.active()
ly=cv.layout()
top=cv.cell
assert ly.dbu==.001 and top.bbox()==pya.Box(0,0,1724160,710640)
pdk=os.environ['PDK_ROOT']+'/ihp-sg13g2/libs.tech/klayout/tech'
# top-level sealing, top-metal power and pad frame not available at macro level
for name in ['ActGatP','Metal','TopMetal']:
    macro=pya.Macro(pdk+'/macros/sg13g2_filler_'+name+'.lym')
    src=macro.text
    assert 'EdgeSeal.holes' in src
    src=src.replace('EdgeSeal.holes','extent.sized(-3.2.um)')
    if name=='Metal':
        for j,spacing in enumerate([1.2,0.75,0.75,1.1,0.85],1):
            key="'distance_m%d' => "%j
            old=key+('1.5' if j<3 else '2.0')
            assert old in src
            src=src.replace(old,key+str(spacing))
        src=src.replace('batch_mode = !RBA::Application::instance.main_window','batch_mode = true')
    print('Starting fill',name,flush=True)
    macro.text=src
    macro.run()
print('Study output',output_file,flush=True) # passed through -rd
opts=pya.SaveLayoutOptions()
opts.set_format_from_filename(output_file)
opts.gds2_write_timestamps=False
opts.oasis_compression_level=0
ly.write(output_file,opts)
