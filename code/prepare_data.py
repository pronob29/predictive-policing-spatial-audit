"""Build Census-tract covariates from official summary files, then spatially join supplied incidents.
Executed from the task root; raw source paths are configurable with --work and --output.
No hardcoded demographic values or nearest-tract assignment is used.
"""
from pathlib import Path
import argparse, json, zipfile, csv
import numpy as np
import pandas as pd
from shapely.geometry import shape, Point, mapping
from shapely.ops import unary_union
import shutil
from shapely import STRtree, points
from pyproj import Transformer

p=argparse.ArgumentParser();p.add_argument('--work',default='work/revision');p.add_argument('--output',default='outputs/revision');args=p.parse_args()
w=Path(args.work);o=Path(args.output);(o/'data').mkdir(parents=True,exist_ok=True)

def md_sequence(name,start,lines):
 z=zipfile.ZipFile(w/f'md_{name}.zip');d=pd.read_csv(z.open(next(n for n in z.namelist() if n.startswith('e'))),header=None,dtype=str)
 return d.set_index(5)[list(range(start-1,start-1+lines))].apply(pd.to_numeric,errors='coerce')
geo=pd.read_csv(w/'md_geo.csv',header=None,dtype=str,encoding='latin1')
# Geographic identifier field contains summary-level prefix followed by GEOID.
geocol=next(c for c in geo if geo[c].fillna('').str.startswith('14000US').any())
g=geo[geo[geocol].fillna('').str.startswith('14000US24510')].copy();g['Tract']=g[geocol].str.split('US').str[-1]
r=md_sequence('race',7,10);pv=md_sequence('poverty',7,59);inc=md_sequence('income',177,1)
md=pd.DataFrame({'Tract':g.Tract.to_numpy(),'Population':g[4].map(r[6]).to_numpy(),'White':g[4].map(r[7]).to_numpy(),'Black':g[4].map(r[8]).to_numpy(),'Median_Income':g[4].map(inc[176]).to_numpy(),'Poverty_Total':g[4].map(pv[6]).to_numpy(),'Poverty_Count':g[4].map(pv[7]).to_numpy()})

def read_table(table,cols):
 d=pd.read_csv(w/f'acs2022_{table}.dat',sep='|',dtype={'GEO_ID':str},usecols=['GEO_ID']+cols)
 return d[d.GEO_ID.str.startswith('1400000US17031')].assign(Tract=lambda x:x.GEO_ID.str.split('US').str[-1]).set_index('Tract').drop(columns='GEO_ID')
il=read_table('race',['B02001_E001','B02001_E002','B02001_E003']).join(read_table('income',['B19013_E001'])).join(read_table('poverty',['B17001_E001','B17001_E002'])).reset_index()
il=il.rename(columns={'B02001_E001':'Population','B02001_E002':'White','B02001_E003':'Black','B19013_E001':'Median_Income','B17001_E001':'Poverty_Total','B17001_E002':'Poverty_Count'})
audit=[]
for city,demog,filename,epsg in [('Baltimore',md,'baltimore_tracts2019.geojson',26985),('Chicago',il,'cook_tracts2022.geojson',26971)]:
 for c in ['Population','White','Black','Median_Income','Poverty_Total','Poverty_Count']:demog[c]=pd.to_numeric(demog[c],errors='coerce').mask(lambda x:x<0)
 demog['Pct_Black']=demog.Black/demog.Population.replace(0,np.nan);demog['Pct_White']=demog.White/demog.Population.replace(0,np.nan);demog['Poverty_Rate']=demog.Poverty_Count/demog.Poverty_Total.replace(0,np.nan)
 demog['Area_Group']=np.select([demog.Pct_Black>.5,demog.Pct_White>.5,demog.Population>0],['Black-majority','White-majority','Other'],default='Unknown')
 fs=json.loads((w/filename).read_text())['features']; geoms=[shape(f['geometry']) for f in fs];ids=[f['properties']['GEOID'] for f in fs];tree=STRtree(geoms)
 domain=unary_union(geoms) if city=='Baltimore' else unary_union([shape(f['geometry']) for f in json.loads((w/'chicago_boundary_test.geojson').read_text())['features']])
 (o/'data'/f'{city.lower()}_domain.geojson').write_text(json.dumps(mapping(domain)))
 shutil.copyfile(w/filename,o/'data'/filename)
 for year in ([2017,2018,2019] if city=='Baltimore' else [2022]):
  src=w/'original/data/processed'/f'{city.lower()}_{year}.csv';d=pd.read_csv(src,low_memory=False);raw=len(d)
  assert d.RowID.is_unique, 'Duplicate incident IDs must be resolved explicitly'
  xy=points(d.Longitude.to_numpy(),d.Latitude.to_numpy());pairs=tree.query(xy,predicate='intersects');assigned=np.full(len(d),None,dtype=object)
  # Boundary ties resolve deterministically to lexicographically smallest tract.
  for i,j in sorted(zip(*pairs),key=lambda q:(q[0],ids[q[1]]),reverse=True):assigned[i]=ids[j]
  d['Tract']=assigned
  in_city=np.array([domain.covers(q) for q in xy]);outside=int((~in_city).sum());d=d.loc[in_city].copy()
  d=d.drop(columns=[c for c in ['Pct_Black','Pct_White','Median_Income','Poverty_Rate','Race_Category'] if c in d]);d=d.merge(demog,on='Tract',how='left',validate='many_to_one')
  tr=Transformer.from_crs(4326,epsg,always_xy=True);d['X'],d['Y']=tr.transform(d.Longitude.to_numpy(),d.Latitude.to_numpy())
  d['Area_Group']=d.Area_Group.fillna('Unknown');d['City']=city
  d[['RowID','City','Year','Month','Latitude','Longitude','X','Y','Tract','Area_Group','Pct_Black','Pct_White','Median_Income','Poverty_Rate','Population']].to_csv(o/'data'/f'{city.lower()}_{year}.csv',index=False)
  audit.append({'City':city,'Year':year,'N_Input':raw,'N_Outside_Domain':outside,'N_Analysis':len(d),'N_Matched_Tract':int(d.Tract.notna().sum()),'N_Unknown_Group':int(d.Area_Group.eq('Unknown').sum()),'N_Tracts':int(d.Tract.nunique()),'Groups':d.Area_Group.value_counts().to_dict(),'CRS':epsg})
 demog.to_csv(o/'data'/f'{city.lower()}_tract_demographics.csv',index=False)
(o/'data/spatial_join_audit.json').write_text(json.dumps(audit,indent=2));print(json.dumps(audit,indent=2))
