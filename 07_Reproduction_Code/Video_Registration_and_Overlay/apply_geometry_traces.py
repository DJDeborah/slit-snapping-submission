from geometry_trace import *
for c in CS:
 for fr in c['frames']:
  a,vec=draw(c,fr);key=f'{c["id"]}_f{fr:06d}';a.save(R/'Frames'/(key+'_overlay.png'))
  (R/'Contours'/(key+'_geometric.json')).write_text(json.dumps([v.tolist() for v in vec]))
 print('STRAIGHT EDGE TRACE',c['id'],flush=True)
