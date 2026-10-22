"""Corrected spatial simulation. All coordinates and radii are in projected metres.
GAN training_steps means optimizer updates, not full passes through the data.
The reference stream uses all previous-month recorded incidents, not true crime.
"""
from pathlib import Path
import json, hashlib, time, argparse, os
import numpy as np
import pandas as pd
import torch
from torch import nn
from scipy.spatial import cKDTree
from scipy.spatial.distance import jensenshannon
from shapely.geometry import shape
from shapely.ops import transform
from shapely import contains_xy
from pyproj import Transformer

torch.set_num_threads(1)
GROUPS=['Black-majority','White-majority','Other','Unknown']

class Generator(nn.Module):
 def __init__(self):
  super().__init__();self.net=nn.Sequential(nn.Linear(100,256),nn.BatchNorm1d(256),nn.LeakyReLU(.2),nn.Linear(256,512),nn.BatchNorm1d(512),nn.LeakyReLU(.2),nn.Linear(512,256),nn.BatchNorm1d(256),nn.LeakyReLU(.2),nn.Linear(256,2),nn.Tanh())
 def forward(self,x):return self.net(x)
class Discriminator(nn.Module):
 def __init__(self):
  super().__init__();self.net=nn.Sequential(nn.Linear(2,512),nn.LeakyReLU(.2),nn.Dropout(.3),nn.Linear(512,256),nn.LeakyReLU(.2),nn.Dropout(.3),nn.Linear(256,128),nn.LeakyReLU(.2),nn.Linear(128,1))
 def forward(self,x):return self.net(x)

def train_gan(coords,bounds,seed,steps=200):
 torch.manual_seed(seed);np.random.seed(seed)
 lo=np.asarray(bounds[:2]);hi=np.asarray(bounds[2:]);scale=hi-lo
 real=torch.tensor(2*(coords-lo)/scale-1,dtype=torch.float32)
 assert torch.isfinite(real).all() and real.min()>=-1.0001 and real.max()<=1.0001
 G=Generator();D=Discriminator();og=torch.optim.Adam(G.parameters(),lr=.0002,betas=(.5,.999));od=torch.optim.Adam(D.parameters(),lr=.0002,betas=(.5,.999));loss=nn.BCEWithLogitsLoss();bs=min(64,len(real));last={}
 for _ in range(steps):
  rb=real[torch.randint(len(real),(bs,))];z=torch.randn(bs,100)
  od.zero_grad();ld=loss(D(rb),torch.ones(bs,1))+loss(D(G(z).detach()),torch.zeros(bs,1));ld.backward();od.step()
  og.zero_grad();lg=loss(D(G(torch.randn(bs,100))),torch.ones(bs,1));lg.backward();og.step()
  last={'Loss_D':float(ld.detach()),'Loss_G':float(lg.detach())}
 G.eval();return G,last

def uniform_sample(n,domain,rng):
 lo=np.asarray(domain.bounds[:2]);hi=np.asarray(domain.bounds[2:]);parts=[];remaining=n
 for _ in range(100):
  q=rng.uniform(lo,hi,size=(max(remaining*4,256),2));q=q[contains_xy(domain,q[:,0],q[:,1])];take=q[:remaining];parts.append(take);remaining-=len(take)
  if not remaining:return np.concatenate(parts)
 raise RuntimeError('Unable to sample city polygon')

def gan_sample(n,G,domain,seed):
 torch.manual_seed(seed);lo=np.asarray(domain.bounds[:2]);hi=np.asarray(domain.bounds[2:]);parts=[];remaining=n;draws=0;rejected=0
 for _ in range(100):
  k=max(remaining*2,256)
  with torch.no_grad():q=(G(torch.randn(k,100)).numpy()+1)/2*(hi-lo)+lo
  good=contains_xy(domain,q[:,0],q[:,1]);draws+=k;rejected+=int((~good).sum());take=q[good][:remaining];parts.append(take);remaining-=len(take)
  if not remaining:return np.concatenate(parts),rejected/draws
 raise RuntimeError('GAN produces insufficient city-valid locations')

def detection_prob(coords,patrol,radius=700*.3048,p_base=.85):
 if len(patrol)==0:return np.zeros(len(coords))
 counts=cKDTree(patrol).query_ball_point(coords,radius,return_length=True)
 return 1-(1-p_base)**counts

def safe_ratio(a,b):
 if not np.isfinite(a) or not np.isfinite(b):return np.nan
 return a/b if b>0 else (np.inf if a>0 else np.nan)

def summary_from_counts(g):
 by=g.groupby('Area_Group')[['N_Total','N_Detected']].sum();rates={x:by.loc[x,'N_Detected']/by.loc[x,'N_Total'] if x in by.index and by.loc[x,'N_Total'] else np.nan for x in GROUPS}
 b,w=rates['Black-majority'],rates['White-majority'];vals=np.array([rates[x] for x in GROUPS[:3]])
 gini=np.abs(vals[:,None]-vals).sum()/(2*len(vals)*vals.sum()) if np.isfinite(vals).all() and vals.sum()>0 else np.nan
 return {'Rate_Black':b,'Rate_White':w,'Rate_Other':rates['Other'],'Gap_pp':100*(b-w),'DIR':safe_ratio(b,w),'Gini':gini,'Coverage_pct':100*g.N_Detected.sum()/g.N_Total.sum()}

def histogram_js(a,b,bounds):
 # A fixed 12x12 city bounding grid, natural-log Jensen-Shannon divergence.
 lim=[[bounds[0],bounds[2]],[bounds[1],bounds[3]]]
 pa=np.histogram2d(a[:,0],a[:,1],bins=12,range=lim)[0].ravel();pb=np.histogram2d(b[:,0],b[:,1],bins=12,range=lim)[0].ravel()
 return float(jensenshannon(pa,pb)**2)

def run_job(job):
 root=Path(job['root']);city=job['city'];year=job['year'];seed=job['seed'];policy=job['policy'];stream=job['stream'];steps=job.get('steps',200);radius=job.get('radius_ft',700)*.3048;officers=job.get('officers',60);rp=job.get('report_prob',.521);p_base=job.get('p_base',.85)
 tag=f'{city.lower()}_{year}_{seed}_{policy}_{stream}_s{steps}_r{radius:.4f}_n{officers}_p{rp}_d{p_base}'
 out=root/'results/runs';out.mkdir(parents=True,exist_ok=True);dest=out/f'{tag}.json'
 if dest.exists():return tag+' cached'
 d=pd.read_csv(root/'data'/f'{city.lower()}_{year}.csv',dtype={'Tract':str});domain_ll=shape(json.loads((root/'data'/f'{city.lower()}_domain.geojson').read_text()));tr=Transformer.from_crs(4326,26985 if city=='Baltimore' else 26971,always_xy=True);domain=transform(tr.transform,domain_ll)
 d=d.sort_values('RowID').reset_index(drop=True);prev=d[d.Month==1].copy();prev['Observed']=True;last_train=prev.copy();allrows=[];tractrows=[];diag=[];t=time.time()
 for month in range(2,13):
  current=d[d.Month==month].copy();observed=prev if stream=='reference' else prev[prev.Observed]
  carried=len(observed)<10;train=last_train if carried else observed;last_train=train
  stable=int(np.random.SeedSequence([seed,year,month,1 if city=='Baltimore' else 2]).generate_state(1)[0]);rng=np.random.default_rng(stable)
  coords=train[['X','Y']].to_numpy();future=current[['X','Y']].to_numpy();losses={};rejection=0.
  if policy=='gan':
   G,losses=train_gan(coords,domain.bounds,stable,steps);sample,rejection=gan_sample(512+officers,G,domain,stable+1)
  elif policy=='empirical':sample=coords[rng.integers(0,len(coords),size=512+officers)]
  elif policy=='uniform':sample=uniform_sample(512+officers,domain,rng)
  else:raise ValueError(policy)
  patrol=sample[:officers];quality=sample[officers:]
  prob=detection_prob(future,patrol,radius,p_base)
  # Common event-level uniforms across policies and streams preserve paired comparisons.
  event_rng=np.random.default_rng(np.random.SeedSequence([seed,year,month,77]));u=event_rng.random(len(current));v=event_rng.random(len(current));det=u<prob;citizen=v<rp;mixed=det|citizen
  current['N_Total']=1;current['N_Detected']=det.astype(int);current['N_Citizen']=citizen.astype(int);current['N_Mixed']=mixed.astype(int)
  keys={'City':city,'Year':year,'Seed':seed,'Policy':policy,'Stream':stream,'Month':month,'Steps':steps,'Radius_ft':radius/.3048,'Officers':officers,'Report_Prob':rp,'P_Base':p_base}
  for group,sub in current.groupby('Area_Group'):
   allrows.append(keys|{'Area_Group':group,'N_Total':len(sub),'N_Detected':int(sub.N_Detected.sum()),'N_Citizen':int(sub.N_Citizen.sum()),'N_Mixed':int(sub.N_Mixed.sum())})
  for (tract,group),sub in current.groupby(['Tract','Area_Group'],dropna=False):
   tractrows.append(keys|{'Tract':None if pd.isna(tract) else tract,'Area_Group':group,'N_Total':len(sub),'N_Detected':int(sub.N_Detected.sum()),'Pct_Black':None if pd.isna(sub.Pct_Black.iloc[0]) else float(sub.Pct_Black.iloc[0]),'Median_Income':None if pd.isna(sub.Median_Income.iloc[0]) else float(sub.Median_Income.iloc[0]),'Poverty_Rate':None if pd.isna(sub.Poverty_Rate.iloc[0]) else float(sub.Poverty_Rate.iloc[0])})
  diag.append(keys|{'N_Train':len(train),'N_Observed_Prev':len(observed),'Carried_Training':carried,'Rejected_Fraction':rejection,'Train_JS':histogram_js(coords,quality,domain.bounds),'Future_JS':histogram_js(future,quality,domain.bounds)}|losses)
  current['Observed']=det if stream=='detected' else mixed;prev=current
 record={'job':job,'duration_seconds':time.time()-t,'groups':allrows,'tracts':tractrows,'diagnostics':diag};tmp=dest.with_suffix('.tmp');tmp.write_text(json.dumps(record,allow_nan=False));tmp.replace(dest)
 return tag+f' {time.time()-t:.1f}s'

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',default='outputs/revision');p.add_argument('--pilot',action='store_true');p.add_argument('--workers',type=int,default=4);a=p.parse_args()
 if a.pilot:print(run_job({'root':a.root,'city':'Baltimore','year':2019,'seed':0,'policy':'gan','stream':'detected'}),flush=True)
 else:
  from concurrent.futures import ProcessPoolExecutor,as_completed
  protocol=json.loads((Path(a.root)/'protocol.json').read_text());jobs=[]
  for city,year in protocol['city_years']:
   for seed in protocol['seeds']:
    for policy in ['gan','empirical','uniform']:
     for stream in (['detected','mixed','reference'] if policy!='uniform' else ['reference']):jobs.append({'root':a.root,'city':city,'year':year,'seed':seed,'policy':policy,'stream':stream})
  with ProcessPoolExecutor(max_workers=a.workers) as ex:
   fs=[ex.submit(run_job,j) for j in jobs]
   for i,f in enumerate(as_completed(fs)):print(f'{i+1}/{len(jobs)} '+f.result(),flush=True)
