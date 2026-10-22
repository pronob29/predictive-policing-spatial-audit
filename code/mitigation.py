"""Matched rolling-month rebalancing experiment on the reference observation stream.
CTGAN is a proposal generator; synthetic label and geographically recomputed label
must both match the requested group. Rejection rates and failures are retained.
"""
from pathlib import Path
import json,time,argparse
import numpy as np,pandas as pd,torch
from ctgan import CTGAN
from shapely.geometry import shape
from shapely.ops import transform
from shapely import STRtree,points
from pyproj import Transformer
from simulation import train_gan,gan_sample,detection_prob,histogram_js,GROUPS

def job(seed,root,months=range(2,13),epochs=200):
 root=Path(root);dest=root/'results/mitigation_runs'/f'{seed}.json';dest.parent.mkdir(parents=True,exist_ok=True)
 if dest.exists():return f'{seed} cached'
 d=pd.read_csv(root/'data/baltimore_2019.csv',dtype={'Tract':str}).sort_values('RowID');tr=Transformer.from_crs(4326,26985,always_xy=True);domain=transform(tr.transform,shape(json.loads((root/'data/baltimore_domain.geojson').read_text())))
 fs=json.loads((root/'data/baltimore_tracts2019.geojson').read_text())['features'];geoms=[transform(tr.transform,shape(f['geometry'])) for f in fs];ids=[f['properties']['GEOID'] for f in fs];tree=STRtree(geoms);dem=pd.read_csv(root/'data/baltimore_tract_demographics.csv',dtype={'Tract':str}).set_index('Tract');labels=np.array([dem.Area_Group.get(i,'Unknown') for i in ids])
 def geo_group(q):
  res=np.full(len(q),'Unknown',dtype=object);pairs=tree.query(points(q[:,0],q[:,1]),predicate='intersects')
  for i,j in sorted(zip(*pairs),key=lambda q:(q[0],ids[q[1]]),reverse=True):res[i]=labels[j]
  return res
 rows=[];diagnostics=[];t=time.time()
 for month in months:
  prev=d[d.Month==month-1];current=d[d.Month==month];stable=int(np.random.SeedSequence([seed,2019,month,1]).generate_state(1)[0]);rng=np.random.default_rng(stable);n=len(prev);nreplace=int(round(.3*n));target={g:nreplace//3+(i<nreplace%3) for i,g in enumerate(GROUPS[:3])};retained=prev.iloc[rng.choice(n,n-nreplace,replace=False)][['X','Y']].to_numpy();known=prev[prev.Area_Group.isin(GROUPS[:3])]
  # Fixed maximum of 600 real records per group reduces training cost consistently.
  fitdata=pd.concat([x.sample(n=min(len(x),600),random_state=stable) for _,x in known.groupby('Area_Group')])[['X','Y','Area_Group']].reset_index(drop=True)
  model=CTGAN(epochs=epochs,batch_size=500,pac=10,verbose=False,enable_gpu=False,log_frequency=False)
  model.set_random_state(stable);model.fit(fitdata,discrete_columns=['Area_Group'])
  synth=[];sampled=0;accepted=0;labelmatches=0;failure=None
  for group,want in target.items():
   pieces=[];need=want
   for attempt in range(20):
    raw=model.sample(max(need*3,500),condition_column='Area_Group',condition_value=group);q=raw[['X','Y']].to_numpy();actual=geo_group(q);valid=(raw.Area_Group.to_numpy()==group)&(actual==group);sampled+=len(raw);accepted+=int(valid.sum());labelmatches+=int((raw.Area_Group.to_numpy()==actual).sum());take=q[valid][:need];pieces.append(take);need-=len(take)
    if need==0:break
   if need:failure=f'{group}: {need} of {want} valid synthetic coordinates unavailable';break
   synth.append(np.concatenate(pieces))
  configs={'raw':prev[['X','Y']].to_numpy()}
  simple=[]
  for group,want in target.items():
   pool=known[known.Area_Group==group][['X','Y']].to_numpy()
   if len(pool)==0:raise RuntimeError(f'No real records for {group}')
   simple.append(pool[rng.integers(0,len(pool),want)])
  configs['balanced_replace']=np.concatenate([retained]+simple)
  if not failure:configs['ctgan_replace']=np.concatenate([retained]+synth)
  diagnostics.append({'Seed':seed,'Month':month,'CTGAN_Epochs':epochs,'N_Real_Fit':len(fitdata),'N_Train':n,'N_Replaced':nreplace,'Synthetic_Draws':sampled,'Accepted_Proposal_Fraction':accepted/sampled,'Unfiltered_Label_Geography_Agreement':labelmatches/sampled,'Failure':failure})
  for condition,coords in configs.items():
   assert len(coords)==n
   G,loss=train_gan(coords,domain.bounds,stable,200);sample,rej=gan_sample(572,G,domain,stable+1);future=current[['X','Y']].to_numpy();prob=detection_prob(future,sample[:60]);event_rng=np.random.default_rng(np.random.SeedSequence([seed,2019,month,77]));det=event_rng.random(len(current))<prob
   for group,sub in current.groupby('Area_Group'):
    mask=current.Area_Group.to_numpy()==group
    rows.append({'Seed':seed,'Month':month,'Condition':condition,'Area_Group':group,'N_Total':len(sub),'N_Detected':int(det[mask].sum()),'Future_JS':histogram_js(future,sample[60:],domain.bounds),'GAN_Rejected_Fraction':rej})
 record={'Seed':seed,'duration_seconds':time.time()-t,'groups':rows,'diagnostics':diagnostics};tmp=dest.with_suffix('.tmp');tmp.write_text(json.dumps(record,allow_nan=False));tmp.replace(dest);return f'{seed} {time.time()-t:.1f}s'

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',default='outputs/revision');p.add_argument('--pilot',action='store_true');p.add_argument('--workers',type=int,default=2);a=p.parse_args()
 if a.pilot:print(job(0,a.root,months=[2]),flush=True)
 else:
  from concurrent.futures import ProcessPoolExecutor,as_completed
  seeds=json.loads((Path(a.root)/'protocol.json').read_text())['seeds']
  with ProcessPoolExecutor(max_workers=a.workers) as ex:
   fs=[ex.submit(job,s,a.root) for s in seeds]
   for i,f in enumerate(as_completed(fs)):print(f'{i+1}/{len(fs)} '+f.result(),flush=True)
