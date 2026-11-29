"""Compare same relative dimensional tolerance at the three solved thresholds."""
from plot_force_maps import OUT,plt,np,pd,json,save,teal,navy,grey
fig,axes=plt.subplots(1,3,figsize=(11.8,3.8))
fig.subplots_adjust(left=.085,right=.987,bottom=.17,top=.78,wspace=.5)
rows=[]
for i,(ax,kind,ttl,ylab) in enumerate(zip(axes,['instant','recovery','tail'],
    ['Post-switch slope','Inter-event recovery','Terminal force change'],
    [r'$10^6 \, \partial K_2^+/\partial (\%\,w)$',r'$\partial (B_2/D_2)/\partial (\%\,w)$','Slope (percentage points / % width)'])):
    s=json.loads((OUT/(kind+'_local_sensitivity.json')).read_text())
    grad={s['control']:s['derivative_main_per_mm'],s['orthogonal']:s['derivative_other_per_mm']}
    scale=100 if kind=='tail' else 1
    dims=s['actual_coordinates_mm']
    vals=[scale*.01*dims[k]*grad[k] for k in ['wT','wB']]
    ax.bar([0,1],vals,color=[navy,teal],width=.5)
    ax.axhline(0,lw=.75,color=grey)
    ax.set(xticks=[0,1],xticklabels=['Upper neck','Lower neck'],ylabel=ylab,xlim=(-.55,1.55))
    ax.set_ylim(min(vals+[0])-max(abs(np.array(vals)))*.25,max(vals+[0])+max(abs(np.array(vals)))*.3)
    for k,x in enumerate(vals):
        ax.annotate(f'{x:+.3f}',(k,x),xytext=(0,4 if x>0 else -4),textcoords='offset points',
            ha='center',va='bottom' if x>0 else 'top',fontsize=10)
    ax.set_title(ttl,loc='left',fontsize=12,pad=23)
    ax.text(-.15,1.22,'abc'[i],transform=ax.transAxes,fontsize=16,weight='bold')
    ax.text(0,1.025,fr'$w_T={dims["wT"]:.3f}$, $w_B={dims["wB"]:.3f}$ mm',transform=ax.transAxes,fontsize=9.5)
    rows.append(dict(target=kind,wT_mm=dims['wT'],wB_mm=dims['wB'],native_dY_dwT=grad['wT'],native_dY_dwB=grad['wB'],
        plotted_units_per_percent_wT=vals[0],plotted_units_per_percent_wB=vals[1],
        abs_top_over_bottom_equal_mm=abs(grad['wT']/grad['wB']),abs_top_over_bottom_equal_percent=abs(vals[0]/vals[1])))
pd.DataFrame(rows).to_csv(OUT/'two_parameter_sensitivity.csv',index=False)
save(fig,'Which_neck_controls_the_transition')
