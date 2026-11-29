from postprocess_uniform import *
fig,axes=plt.subplots(1,4,figsize=(10,7),gridspec_kw={'width_ratios':[1.6,1,1,1]})
ref=json.loads((ROOT/'REFERENCE_CONTOUR.json').read_text());v=np.array(ref['material_boundary_closed_polyline_mm']);axes[0].plot(v[:,0],v[:,1],color='.65',lw=1,label='Previous contour')
for ax,n in zip(axes[1:],[2,3,4]):
    p=baseline(n);m=UniformModel(p);ax.add_collection(PolyCollection(m.X[m.C],facecolor='#dde8eb',edgecolor='none',rasterized=True));ax.autoscale();ax.set_title(f'{n} slits');ax.set_aspect('equal');ax.set_xlabel('x (mm)')
    if n==3:axes[0].add_collection(LineCollection(boundary(m.X,m.C),colors='#c04f32',linewidths=1.1,label='Constant-width contour'))
axes[0].set_aspect('equal');axes[0].set_ylabel('y (mm)');axes[0].set_title('Contour regularization');axes[0].legend(loc='upper left',bbox_to_anchor=(-.15,-.05),fontsize=11)
fig.suptitle('Same prescribed centreline; constant normal width W = 6.4 mm',fontsize=13);fig.tight_layout();save(fig,'Uniform_Geometry_Comparison')
