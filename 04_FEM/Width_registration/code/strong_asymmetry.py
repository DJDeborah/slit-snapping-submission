import concurrent.futures,json
import campaign as c
pairs=[(.2,.4),(.4,.2),(.2,.8),(.8,.2)]
cases=[c.spec(ch,t,b,et) for t,b in pairs for ch in ['RR','RL'] for et in ['CPS4R','CPS4']]
(c.OUT/'STRONG_ASYMMETRY_SPEC.json').write_text(json.dumps(cases,indent=2))
with concurrent.futures.ThreadPoolExecutor(3) as pool:list(pool.map(c.run,cases))
