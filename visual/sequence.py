#!/usr/bin/env python3
"""Plot waveform and slew comparisons using the archived ngspice output."""
from atlas import np, plt, text, read, sim, save, ink, gray, paper, teal, coral, FuncFormatter

def render():
    data=read(sim/'sequence.json')
    runs=data['experiments']
    scenarios={'ff_short':'FF · 534','tt_open':'TT · 475','tt_both':'TT · 475 2P',
               'ss_long':'SS · 475 2P','ss_coupled':'SS · 475 2P ×2','ss_buffer':'SS · 326 2P'}
    f=plt.figure(figsize=(14,8.2),facecolor=paper)
    text(f,.05,.945,'OMEGA ULTRA INFINITY     /     SECUENCIAS DE LECTURA',10,teal,'bold')
    text(f,.05,.878,'Cuándo conviene excitar la malla',23,ink,'bold')
    text(f,.95,.88,'PSP103   ·   1 MHz   ·   24 capturas',11,gray,align='right')
    a=f.add_axes([.087,.27,.365,.467])
    b=f.add_axes([.6,.27,.342,.467])
    a.set_title('Entrada D de la fila 475 en SS',loc='left',fontsize=14,color=ink,pad=14)
    b.set_title('Flanco más lento en D',loc='left',fontsize=14,color=ink,pad=14)
    a.axhspan(.2,.8,color='#e8eff5')
    pos=np.arange(len(scenarios))[::-1]
    for mode,offset,col,label in [('static',.17,teal,'Excitación previa'),('pulse',-.17,coral,'Pulso durante la lectura')]:
        arr=[c for c in runs if c['mode']==mode and c['max_step_ns']==.5]
        target,=[c for c in arr if c['scenario']=='ss_long' and c['level']==1]
        raw=np.loadtxt(sim/'sequence'/(target['run']+'.dat.gz'),skiprows=1)
        t=raw[:,0]*1e9-data['trigger_ns']['select' if mode=='static' else 'arm']
        a.plot(t,raw[:,8]/target['VDD'],color=col,lw=2.5,label=label)
        val=[max(v for c in arr if c['scenario']==k for v in c['D']['slew_ns'].values()) for k in scenarios]
        b.barh(pos+offset,val,height=.266,color=col)
        for x,y in zip(val,pos+offset):
            b.text(x+.11,y,('%.2f'%x).replace('.',','),fontsize=9.5,va='center',color=ink)
    a.set_xlim(-3,58)
    a.set_ylim(-.05,1.05)
    a.set_yticks([0,.2,.5,.8,1])
    a.yaxis.set_major_formatter(FuncFormatter(lambda y,_:f'{round(100*y)} %'))
    a.set_xlabel('Tiempo desde la selección o el pulso (ns)',fontsize=10,labelpad=9)
    b.set_xlim(0,10)
    b.set_ylim(-.55,5.55)
    b.set_yticks(pos,scenarios.values())
    b.set_xlabel('Duración entre el 20 % y el 80 % de VDD (ns)',fontsize=10,labelpad=9)
    b.axvline(runs[0]['limit_ns'],lw=1.5,ls='--',color=gray,label='Límite Liberty de 2,5074 ns',zorder=0)
    for ax in (a,b):
        ax.set_axisbelow(True)
        ax.tick_params(labelsize=10,length=0,pad=7)
        ax.grid(True,axis='both' if ax==a else 'x',color='#dce4ee',lw=.7)
        for spine in ax.spines.values():
            spine.set_visible(False)
    hh,ll=zip(*(ax.get_legend_handles_labels() for ax in (a,b)))
    f.legend(sum(hh,[]),sum(ll,[]),loc='center',bbox_to_anchor=(.5,.146),frameon=False,
             fontsize=11,columnspacing=3,handlelength=2.1,labelcolor=ink,ncol=3)
    text(f,.05,.075,'2P indica dos planos de referencia y ×2 duplica la capacidad de acoplamiento. Se muestran los máximos por modo con paso de 0,5 ns.',10,gray)
    text(f,.05,.037,'En la fila 475 con ×2, el máximo con excitación previa cambió de 2,519 a 2,503 ns al reducir el paso a 0,1 ns. El margen es incierto.',10,gray)
    save(f,'secuencia')

if __name__=='__main__':
    render()
