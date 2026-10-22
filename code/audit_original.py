from pathlib import Path
import pandas as pd, numpy as np, json, hashlib
p=Path('work/revision/original'); out=Path('outputs/revision'); out.mkdir(parents=True,exist_ok=True)
manifest=[]
for f in sorted(p.rglob('*')):
 if f.is_file(): manifest.append({'path':str(f.relative_to(p)),'bytes':f.stat().st_size,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()})
pd.DataFrame(manifest).to_csv(out/'original_manifest.csv',index=False)
rows=[]
for f in sorted((p/'data/processed').glob('*.csv')):
 d=pd.read_csv(f); r={'file':f.name,'rows':len(d),'columns':len(d.columns)}
 for col in ['Year','Month','Neighborhood','Race_Category']:
  if col in d: r[col+'_counts']=d[col].value_counts(dropna=False).to_dict()
 if 'Latitude' in d and 'Longitude' in d:
  r['coordinate_missing']=int(d[['Latitude','Longitude']].isna().any(axis=1).sum());r['coordinate_bounds']={c:[float(d[c].min()),float(d[c].max())] for c in ['Latitude','Longitude']}
 if 'RowID' in d:r['duplicate_row_ids']=int(d.RowID.duplicated().sum())
 if 'Pct_Black' in d and 'Latitude' in d:
  city='Chicago' if 'chicago' in f.name else 'Baltimore'
  vals=[.29,.33,58000,.18] if city=='Chicago' else [.63,.28,52000,.22]
  cols=['Pct_Black','Pct_White','Median_Income','Poverty_Rate']
  r['city_average_demographic_tuple_rows']=int((d[cols].to_numpy()==np.array(vals)).all(axis=1).sum())
 rows.append(r)
(out/'data_audit.json').write_text(json.dumps(rows,indent=2,default=str))
s=pd.read_csv(p/'results/simulation_results.csv'); a=[]
for keys,g in s.groupby(['City','Year','Mode']):
 counts=g.groupby('Race_Category')[['N_Total','N_Detected']].sum(); rates=counts.N_Detected/counts.N_Total
 b,w=rates['Black'],rates['White']; white=g[g.Race_Category=='White']
 a.append(dict(zip(['City','Year','Mode'],keys))|{'N_Total_Black':int(counts.loc['Black','N_Total']),'N_Detected_Black':int(counts.loc['Black','N_Detected']),'N_Total_White':int(counts.loc['White','N_Total']),'N_Detected_White':int(counts.loc['White','N_Detected']),'Pooled_Rate_Black':b,'Pooled_Rate_White':w,'Pooled_DIR':b/w if w else None,'Pooled_Gap_pp':100*(b-w),'Zero_White_Months':int((white.N_Detected==0).sum()),'Months':len(white)})
pd.DataFrame(a).to_csv(out/'legacy_recomputed_summary.csv',index=False)
print(pd.DataFrame(a).to_string(index=False));print('DATA AUDIT');print(json.dumps(rows,default=str)[:14000])
# Explicitly verify reported totals and the three-group construction.
assert len(s)==264
assert s.groupby(['City','Year','Month','Mode']).ngroups==88
assert (s.N_Detected<=s.N_Reported).all() and (s.N_Reported<=s.N_Total).all()
nb=pd.read_csv(p/'results/socioeconomic/neighborhood_stats.csv'); print('neighborhood rows',len(nb),'unique constructed outcomes',nb.Det_Rate.nunique())
print('Saved results have no seed field:', 'Seed' not in s)
