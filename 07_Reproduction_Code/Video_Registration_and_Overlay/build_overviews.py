from build_atlas import *
from geometry_trace import vectors
from PIL import ImageOps

def save_extra(fig,name):
 for ext in ['png','svg']:fig.savefig(R/'Figures'/(name+'.'+ext),dpi=240)
 fig.savefig(R/'Figures'/(name+'_preview.png'),dpi=100);fig.savefig(R/'_tmp'/(name+'.pdf'));plt.close(fig)

def grouped(ids,name,title):
 cs=[next(c for c in CS if c['id']==x) for x in ids];nr=len(cs);fig=plt.figure(figsize=(18,3.65*nr+.9))
 fig.text(.035,.978,title,fontsize=20,weight='bold',va='top')
 for row,c in enumerate(cs):
  q,d=pdat(c);top=.92-row*(.86/nr);bottom=top-.71/nr
  fig.text(.035,top,c['title'],fontsize=12,weight='bold')
  nf=len(c['frames']);step=.515/nf
  for j,fr in enumerate(c['frames']):
   a=fig.add_axes([.035+j*step,bottom,step-.004,.66/nr]);a.imshow(Image.open(R/'Frames'/f'{c["id"]}_f{fr:06d}_overlay.png'));a.axis('off');a.set_title(str(j+1),fontsize=10,pad=3)
   z=q.iloc[j];uu=z.U_image_mm if c['kind']=='two' else z.U_mm;txt=f'{uu:.2f}' if z.paired else 'Ref.'
   a.text(.5,-.01,txt,ha='center',va='top',fontsize=8,transform=a.transAxes)
  a,b=curve_panels(fig,c,q,d);a.set_position([.594,bottom+.065/nr,.165,.52/nr]);b.set_position([.811,bottom+.065/nr,.163,.52/nr])
  for ax in [a,b]:
   ax.set_title('F - U' if ax==a else 'F - x',loc='left',fontsize=11,pad=6);ax.tick_params(labelsize=8);ax.xaxis.label.set_size(9);ax.yaxis.label.set_size(9)
   for t in ax.texts:t.set_fontsize(8)
  if b.get_legend():b.get_legend().set_bbox_to_anchor((.5,-.29))
 if ids[0]=='RR':foot='Numbers follow the same video states. Photographs: U_img (mm). Force/video points retain the archived duration-only registration.'
 elif ids[0].startswith('Sample'):foot='Three multistep specimens; all events retained. Numbers match photographs, F-U and F-x. Single-event controls 1 and 4 remain in the atlas.'
 else:foot='Six measured representatives. Each sequence has five frames within U <= 5.01 mm. Force is normalized within each displayed window.'
 fig.text(.035,.023,foot,fontsize=10,color='.25');save_extra(fig,name);print(name,flush=True)

def transform_photo(c,fr,cell):
 im=cv2.imread(str(R/'Frames'/f'{c["id"]}_f{fr:06d}_original.png'));cv2.polylines(im,vectors(c,fr),True,(0,0,0),2,cv2.LINE_AA)
 x0,y0,x1,y1=c['crop'];im=im[y0:y1,x0:x1];p=np.array(G[c['id'],fr]['points'])-[x0,y0];action=cell['native_to_target_action']
 if action in ['mv','rpi']:im=cv2.flip(im,1);p[:,0]=im.shape[1]-1-p[:,0]
 if action in ['mh','rpi']:im=cv2.flip(im,0);p[:,1]=im.shape[0]-1-p[:,1]
 img=Image.fromarray(cv2.cvtColor(im,cv2.COLOR_BGR2RGB));dr=ImageDraw.Draw(img);font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',25)
 for i,(x,y) in enumerate(p):
  target=cell['native_S_to_target_S'][i];side=-1 if target%2 else 1;tx=np.clip(x+side*43,23,img.width-23);label='S'+str(target);box=dr.textbbox((tx,y),label,font=font,anchor='mm');dr.line((x,y,tx-side*10,y),fill='black',width=1);dr.rectangle((box[0]-2,box[1],box[2]+2,box[3]),fill='white');dr.text((tx,y),label,font=font,anchor='mm',fill='black')
 return img

def matrix():
 cells=read(SEQ/'experimental16_motion_mapping.json')['cells'];fig=plt.figure(figsize=(14,15));fig.text(.06,.97,'Symmetry: six experiments in sixteen placements',fontsize=21,weight='bold');ops=['e',r'$R_2$',r'$m_v$',r'$m_h$']
 fig.text(.52,.933,'Upper unit',ha='center',fontsize=13);fig.text(.021,.51,'Lower unit',rotation=90,va='center',fontsize=13)
 for i,op in enumerate(ops):fig.text(.16+.223*i,.907,op,ha='center',fontsize=14);fig.text(.045,.80-.203*i,op,ha='center',fontsize=14)
 for cell in cells:
  rr=cell['row_lower']-1;cc=cell['column_upper']-1;c=next(c for c in CS if c.get('letter')==cell['orbit_letter']);left=.065+cc*.223;bot=.096+(3-rr)*.203
  ax=fig.add_axes([left,bot,.211,.187]);ax.set(xticks=[],yticks=[]);ax.set_frame_on(True)
  for s in ax.spines.values():s.set_visible(True);s.set_edgecolor('.75')
  ax.set_title(f"{cell['orbit_letter']}  |  {cell['display']}  |  {cell['native_to_target_action']}",fontsize=11,pad=4)
  ids=[min(2,len(c['frames'])-2),len(c['frames'])-1]
  for k,j in enumerate(ids):
   fr=c['frames'][j];ia=fig.add_axes([left+.008+k*.103,bot+.018,.097,.153]);ia.imshow(transform_photo(c,fr,cell));ia.axis('off');ia.text(.5,-.02,f'State {j+1}',transform=ia.transAxes,ha='center',fontsize=8)
 fig.text(.06,.044,'EXP: measured representative. TX: declared whole-image symmetry transform of that representative, with slit labels permuted.',fontsize=10)
 fig.text(.06,.025,'The five-frame native sequences and their measured force/motion histories are retained separately for all six classes.',fontsize=10)
 save_extra(fig,'Main_Symmetry_16_Placements');print('SYMMETRY MATRIX',flush=True)
if __name__=='__main__':
 grouped(['RR','RL'],'Main_RR_RL','RR / RL: early experimental states and force - motion correspondence')
 grouped(['Sample2','Sample3','Sample5'],'Main_Multistep','Multistep experimental check: every event, matching states')
 grouped(['Class_A','Class_B','Class_C','Class_D','Class_E','Class_F'],'Main_Symmetry_Six','Symmetry: six measured representative sequences')
 matrix()
