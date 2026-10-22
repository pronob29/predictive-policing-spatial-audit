"""Exploratory tract-month fractional-binomial associations with spatial-block uncertainty.
Outcomes are measured from each simulation, never inferred from an area category.
The block/seed bootstrap measures sensitivity conditional on recorded incidents and
ACS point estimates; it is not a causal or population-sampling confidence interval.
"""
from pathlib import Path
import json,argparse,warnings
import numpy as np,pandas as pd
import statsmodels.api as sm
from shapely.geometry import shape
from shapely.ops import transform
from pyproj import Transformer
from scipy.spatial import cKDTree
warnings.filterwarnings('ignore',category=FutureWarning)

def fit_model(y,X,n,weights=None):
 return sm.GLM(y,X,family=sm.families.Binomial(),var_weights=n if weights is None else n*weights).fit(maxiter=100,disp=0)

def main(root,B):
 root=Path(root);allrows=[]
 # Stream one saved run at a time to avoid loading the complete tract file.
 for f in sorted((root/'results/runs').glob('*.json')):
  r=json.loads(f.read_text());j=r['job']
  if j['policy']=='gan' and j['stream'] in ['detected','mixed'] and j['seed'] in range(100,120) and j.get('steps',200)==200 and all(j.get(k,v)==v for k,v in [('radius_ft',700),('officers',60),('p_base',.85),('report_prob',.521)]):allrows.extend(r['tracts'])
 d=pd.DataFrame(allrows);assert d.groupby(['City','Year','Seed','Stream']).ngroups==160, 'Regression requires all 160 matched GAN trajectories'
 d=d[d.Area_Group!='Unknown'].dropna(subset=['Tract','Pct_Black','Median_Income','Poverty_Rate']);d=d[d.Median_Income>0];rows=[];metadata=[];residuals=[]
 rng=np.random.default_rng(20261023)
 for (city,stream),sub in d.groupby(['City','Stream']):
  epsg=26985 if city=='Baltimore' else 26971;tr=Transformer.from_crs(4326,epsg,always_xy=True);filename='baltimore_tracts2019.geojson' if city=='Baltimore' else 'cook_tracts2022.geojson';fs=json.loads((root/'data'/filename).read_text())['features'];domain=transform(tr.transform,shape(json.loads((root/'data'/f'{city.lower()}_domain.geojson').read_text())))
  geo={f['properties']['GEOID']:transform(tr.transform,shape(f['geometry'])).intersection(domain) for f in fs};geod={k:{'Area_km2':g.area/1e6,'CX':g.centroid.x,'CY':g.centroid.y} for k,g in geo.items() if not g.is_empty and g.area>0}
  indexcols=['Year','Month','Tract'];pivot=sub.pivot(index=indexcols,columns='Seed',values='N_Detected').sort_index();base=sub[sub.Seed==100].set_index(indexcols).reindex(pivot.index);assert not pivot.isna().any().any();seeds=pivot.columns.to_numpy();n=base.N_Total.to_numpy();geo_df=pd.DataFrame.from_dict(geod,orient='index').reindex(base.index.get_level_values('Tract'));assert (geo_df.Area_km2>0).all()
  X=pd.DataFrame({'Intercept':1.,'Black_share_per_10pp':base.Pct_Black.to_numpy()/.1,'Log_income_per_10000':np.log(base.Median_Income.to_numpy()/10000),'Poverty_share_per_10pp':base.Poverty_Rate.to_numpy()/.1,'Log1p_incident_density':np.log1p(n/geo_df.Area_km2.to_numpy())},index=base.index)
  idxframe=base.index.to_frame(index=False)
  for c in ['Month','Year']:
   z=pd.get_dummies(idxframe[c].astype(str),prefix=c,drop_first=True,dtype=float);z.index=X.index;X=pd.concat([X,z],axis=1)
  Y=pivot.to_numpy()/n[:,None];y=Y.mean(axis=1);fit=fit_model(y,X,n);boot={size:[] for size in [1500,3000,6000]};failure={size:0 for size in boot}
  for size in boot:
   bx=np.floor(geo_df.CX.to_numpy()/size).astype(int);by=np.floor(geo_df.CY.to_numpy()/size).astype(int);blocks=pd.factorize(list(zip(bx,by)))[0];nb=blocks.max()+1
   for _ in range(B):
    si=rng.integers(0,len(seeds),len(seeds));yb=Y[:,si].mean(axis=1);multiplicity=np.bincount(rng.integers(0,nb,nb),minlength=nb);weights=multiplicity[blocks]
    try:
     f=fit_model(yb,X,n,weights);co=f.params.to_numpy()
     if f.converged and np.isfinite(co).all():boot[size].append(co)
     else:failure[size]+=1
    except Exception:failure[size]+=1
   for name in ['Black_share_per_10pp','Log_income_per_10000','Poverty_share_per_10pp','Log1p_incident_density']:
    col=X.columns.get_loc(name);a=np.array(boot[size])[:,col];lo,hi=np.quantile(a,[.025,.975]);rows.append({'City':city,'Stream':stream,'Block_metres':size,'Predictor':name,'Log_Odds_Coefficient':float(fit.params.iloc[col]),'Lower':lo,'Upper':hi,'Odds_Ratio':float(np.exp(fit.params.iloc[col])),'OR_Lower':float(np.exp(lo)),'OR_Upper':float(np.exp(hi)),'N_Tract_Months':len(base),'N_Tracts':base.index.get_level_values('Tract').nunique(),'N_Seeds':len(seeds),'Successful_Bootstraps':len(boot[size]),'Requested_Bootstraps':B,'N_Spatial_Blocks':int(nb)})
  res=base.reset_index()[indexcols].copy();res['Residual']=y-fit.predict(X).to_numpy();res['N_Total']=n;res['Observed_Mean_Rate']=y;res['Predicted_Rate']=fit.predict(X).to_numpy();res['City']=city;res['Stream']=stream;residuals.append(res)
  spatial=res.groupby('Tract').Residual.mean();gd=pd.DataFrame.from_dict(geod,orient='index').reindex(spatial.index);coords=gd[['CX','CY']].to_numpy();nn=cKDTree(coords).query(coords,k=min(7,len(coords)))[1][:,1:];z=spatial.to_numpy()-spatial.mean();moran=float(np.sum(z*z[nn].mean(axis=1))/np.sum(z*z))
  metadata.append({'City':city,'Stream':stream,'Design_Rank':int(np.linalg.matrix_rank(X)),'Design_Columns':X.shape[1],'Design_Condition_Number':float(np.linalg.cond(X)),'Converged':bool(fit.converged),'Residual_Moran_I_6NN':moran,'Failed_Bootstraps':failure})
  print(city,stream,'tract-months',len(base),'tracts',spatial.size,'bootstrap failures',failure,flush=True)
 pd.DataFrame(rows).to_csv(root/'results/tract_regression.csv',index=False);pd.concat(residuals).to_csv(root/'results/tract_regression_observations.csv',index=False);(root/'results/tract_regression_diagnostics.json').write_text(json.dumps(metadata,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',default='outputs/revision');p.add_argument('--bootstrap',type=int,default=250);a=p.parse_args();main(a.root,a.bootstrap)
