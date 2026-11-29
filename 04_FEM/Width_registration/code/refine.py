import concurrent.futures,json
import campaign as c
cases=[c.spec('RL',.8,.8,'CPS4R',-.05,.005),c.spec('RL',.8,.8,'CPS4',-.05,.005),c.spec('RL',.8,.8,'CPS4R',-.005,.005)]
(c.OUT/'REFINEMENT_SPEC.json').write_text(json.dumps(cases,indent=2))
with concurrent.futures.ThreadPoolExecutor(3) as pool:list(pool.map(c.run,cases))
