import fs from 'node:fs/promises';
import path from 'node:path';
import {createRequire} from 'node:module';
import {pathToFileURL} from 'node:url';
const bundle='C:/Users/Dell/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules';
const require=createRequire(import.meta.url);
const {Presentation,PresentationFile}=await import(pathToFileURL(require.resolve('@oai/artifact-tool',{paths:[bundle]})).href);
const root='F:/CodexOutputs/日常小问题/Ju_Professor_Review_20261129';
const data=JSON.parse(await fs.readFile(path.join(root,'_tmp/deck/metadata.json'),'utf8'));
const W=850,H=1170;
function txt(sl,txt,name,x,y,w,h,sz,bold){
 const sh=sl.shapes.add({name,geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{fill:'none',width:0}});
 sh.text=txt;
 sh.text.style={typeface:'Arial',fontSize:sz,bold:!!bold,color:'#192A34',verticalAlignment:'top',alignment:'left',insets:{left:0,right:0,top:0,bottom:0},autoFit:'none',wrap:'square'};
 return sh;
}
for(const [kind,arr] of Object.entries(data)){
 if(process.argv[2] && kind!==process.argv[2])continue;
 const pres=Presentation.create({slideSize:{width:W,height:H}});
 for(const row of arr){
  const sl=pres.slides.add();sl.background.fill='#FFFFFF';
  txt(sl,row.title,'Figure heading',25,16,805,50,22,true);
  const top=68;const imgW=Math.min(800,845/row.ratio);const imgH=imgW*row.ratio;const left=(W-imgW)/2;
  for(const [i,p] of row.panels.entries()){
   const [l,t,r,b]=p.rect;const shape=sl.images.add({blob:new Uint8Array(await fs.readFile(p.file)),contentType:'image/png',alt:kind+'-'+row.key+'-panel-'+i,fit:'contain',position:{left:left+l*imgW,top:top+t*imgH,width:(r-l)*imgW,height:(b-t)*imgH}});
  }
  for(const [i,z] of row.labels.entries()){
   txt(sl,z.s,'Panel '+z.s,left+z.x*imgW,top+z.y*imgH-.15,29,30,z.size*imgW/(7.14*72),true);
  }
  txt(sl,row.caption,'Figure caption',28,top+imgH+13,795,H-top-imgH-28,15.8,false);
  sl.speakerNotes.text=row.source+'\n\n'+row.reason;
 }
 const out=path.join(root,'_tmp/deck/'+kind+'_draft.pptx');
 await (await PresentationFile.exportPptx(pres)).save(out);
 console.log(kind,arr.length,'slides');
}

