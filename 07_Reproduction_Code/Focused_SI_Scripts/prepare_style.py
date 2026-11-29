from pathlib import Path
import sys
sys.dont_write_bytecode=True
O=Path(r'F:\CodexOutputs\Sequential_Snapping_SI_Focused_20261129')
p=O/'Code/plot_support.py';s=p.read_text(encoding='utf-8-sig').replace('Sequential_Snapping_SI_Ju29b_Revision_20261129','Sequential_Snapping_SI_Focused_20261129')
s=s.replace('fs=8.5 if small else 9','fs=10.5').replace('axis.label.set_fontsize(9.5)','axis.label.set_fontsize(11.5);axis.label.set_fontweight("bold")').replace('t.set_fontsize(8.5)','t.set_fontsize(10)').replace('legH=(4.4*legrows+1)','legH=(5.4*legrows+2)').replace('fontsize=8,handlelength','fontsize=10,handlelength').replace('(14+k*cell)/w','(17+k*cell)/w').replace('(cell-19-(9 if cb else 0))/w','(cell-23-(9 if cb else 0))/w').replace('(12+legH)/h','(15+legH)/h').replace('(h-20-legH)/h','(h-24-legH)/h')
s=s.replace("for tx in f.findobj(Text):tx.set_fontfamily(['Arial','DejaVu Sans'])", """for tx in f.findobj(Text):
  tx.set_fontfamily(['Arial','DejaVu Sans'])
  if tx.get_visible():tx.set_fontsize(max(10,tx.get_fontsize()));tx.set_fontweight('bold')
 for ax in f.axes:
  if ax.get_visible() and ax.axison:
   for axis in [ax.xaxis,ax.yaxis]:axis.label.set_fontsize(11.5);axis.label.set_fontweight('bold')
   for lab in ax.get_xticklabels()+ax.get_yticklabels():lab.set_fontsize(10.5);lab.set_fontweight('bold')
   ax.tick_params(width=1.1,length=3.5,pad=3)
   for sp in ax.spines.values():sp.set_linewidth(1.1)
   for li in ax.lines:
    if li.get_linewidth()>0:li.set_linewidth(max(li.get_linewidth(),1.6))""")
p.write_text(s,encoding='utf-8')
