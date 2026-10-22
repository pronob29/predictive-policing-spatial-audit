"""Generate every reported main estimate from saved count outputs, never hand-entered values."""
from pathlib import Path
import json,csv,gzip,argparse
import numpy as np,pandas as pd
from simulation import summary_from_counts

KEY=['City','Year','Seed','Policy','Stream','Steps','Radius_ft','Officers','Report_Prob','P_Base']
MAIN={'Steps':200,'Radius_ft':700.,'Officers':60,'Report_Prob':.521,'P_Base':.85}

def is_main(j):return j.get('steps',200)==200 and j.get('radius_ft',700)==700 and j.get('officers',60)==60 and j.get('report_prob',.521)==.521 and j.get('p_base',.85)==.85 and j['seed'] in range(100,120)

def boot_mean(x,rng,n=4000):
 x=np.asarray(x,dtype=float);x=x[np.isfinite(x)];bs=x[rng.integers(0,len(x),size=(n,len(x)))].mean(axis=1)
 return float(np.mean(x)),float(np.quantile(bs,.025)),float(np.quantile(bs,.975)),float(np.std(x,ddof=1)/np.sqrt(len(x)))

def summarize(root):
 root=Path(root);out=root/'results';summ=[];groupdata=[];diagnostics=[];allsettings=[];n=0
 with gzip.open(out/'tract_month_counts.csv.gz','wt',newline='') as tf:
  writer=None
  for f in sorted((out/'runs').glob('*.json')):
   r=json.loads(f.read_text());j=r['job']
   if j['seed']==0:continue
   g=pd.DataFrame(r['groups']);rr={k:g.iloc[0][k] for k in KEY};rr.update(summary_from_counts(g));rr.update({'Zero_White_Months':int(((g.Area_Group=='White-majority')&(g.N_Detected==0)&(g.N_Total>0)).sum()),'N_Months':g.Month.nunique(),'Duration_seconds':r['duration_seconds']});allsettings.append(rr)
   if not is_main(j):continue
   n+=1;summ.append(rr);groupdata.extend(r['groups']);diagnostics.extend(r['diagnostics'])
   if writer is None:writer=csv.DictWriter(tf,fieldnames=list(r['tracts'][0]));writer.writeheader()
   writer.writerows(r['tracts'])
 main=pd.DataFrame(summ);main.to_csv(out/'trajectory_summary.csv',index=False);pd.DataFrame(allsettings).to_csv(out/'all_settings_trajectory_summary.csv',index=False);pd.DataFrame(groupdata).to_csv(out/'monthly_group_counts.csv',index=False);pd.DataFrame(diagnostics).to_csv(out/'training_diagnostics.csv',index=False)
 assert len(main)==560 and not main.duplicated(KEY).any(),f'Expected 560 complete main trajectories, got {len(main)}'
 assert (main.N_Months==11).all()
 rng=np.random.default_rng(20261022);est=[]
 for keys,g in main.groupby(['City','Year','Policy','Stream']):
  r=dict(zip(['City','Year','Policy','Stream'],keys));r['N_Seeds']=len(g)
  for c in ['Gap_pp','Coverage_pct','Gini','Rate_Black','Rate_White','Rate_Other']:
   m,l,u,se=boot_mean(g[c],rng);r.update({c:m,c+'_Lower':l,c+'_Upper':u,c+'_MCSE':se,c+'_Median':g[c].median()})
  r['DIR_Ratio_of_Mean_Rates']=r['Rate_Black']/r['Rate_White'] if r['Rate_White']>0 else np.inf
  ix=rng.integers(0,len(g),size=(4000,len(g)));b=g.Rate_Black.to_numpy()[ix].mean(axis=1);w=g.Rate_White.to_numpy()[ix].mean(axis=1);q=np.divide(b,w,out=np.full_like(b,np.inf),where=w>0);r['DIR_Lower'],r['DIR_Upper']=np.quantile(q,[.025,.975]);r['N_Nonfinite_Trajectory_DIR']=int((~np.isfinite(g.DIR)).sum());r['Zero_White_Months']=int(g.Zero_White_Months.sum());r['Gap_MCSE_Above_0_5pp']=r['Gap_pp_MCSE']>.5;est.append(r)
 pd.DataFrame(est).to_csv(out/'main_estimates.csv',index=False)
 contrasts=[]
 for (city,year),g in main.groupby(['City','Year']):
  comparisons=[]
  for policy in ['gan','empirical']:
   for stream in ['detected','mixed']:comparisons.append((policy,stream,policy,'reference'))
  for stream in ['detected','mixed','reference']:comparisons.append(('gan',stream,'empirical',stream))
  comparisons.append(('gan','reference','uniform','reference'))
  for pa,sa,pb,sb in comparisons:
   a=g[(g.Policy==pa)&(g.Stream==sa)].set_index('Seed');b=g[(g.Policy==pb)&(g.Stream==sb)].set_index('Seed');ix=a.index.intersection(b.index)
   r={'City':city,'Year':year,'Policy_A':pa,'Stream_A':sa,'Policy_B':pb,'Stream_B':sb,'N_Pairs':len(ix)}
   for c in ['Gap_pp','Coverage_pct']:
    delta=a.loc[ix,c].to_numpy()-b.loc[ix,c].to_numpy();m,l,u,se=boot_mean(delta,rng);r.update({c+'_Difference':m,c+'_Lower':l,c+'_Upper':u,c+'_MCSE':se})
   delta=np.abs(a.loc[ix,'Gap_pp'].to_numpy())-np.abs(b.loc[ix,'Gap_pp'].to_numpy());m,l,u,se=boot_mean(delta,rng);r.update({'Absolute_Gap_Difference':m,'Absolute_Gap_Lower':l,'Absolute_Gap_Upper':u,'Absolute_Gap_MCSE':se});contrasts.append(r)
 pd.DataFrame(contrasts).to_csv(out/'paired_contrasts.csv',index=False)
 # Exploratory sensitivity contrasts must use the same five seeds in both arms.
 s=pd.DataFrame(allsettings);s=s[(s.City=='Baltimore')&(s.Year==2019)&s.Seed.isin(range(100,105))];sens=[]
 for key,g in s.groupby(['Policy','Stream','Steps','Radius_ft','Officers','Report_Prob','P_Base']):
  setting=dict(zip(['Policy','Stream','Steps','Radius_ft','Officers','Report_Prob','P_Base'],key));baseline=main[(main.City=='Baltimore')&(main.Year==2019)&(main.Policy==key[0])&(main.Stream==key[1])&main.Seed.isin(range(100,105))].set_index('Seed');gg=g.set_index('Seed');common=baseline.index.intersection(gg.index)
  r=setting|{'N_Seeds':len(g),'Gap_pp':g.Gap_pp.mean(),'Coverage_pct':g.Coverage_pct.mean()}
  for c in ['Gap_pp','Coverage_pct']:
   m,l,u,se=boot_mean(gg.loc[common,c].to_numpy()-baseline.loc[common,c].to_numpy(),rng);r.update({c+'_Paired_Difference':m,c+'_Lower':l,c+'_Upper':u})
  sens.append(r)
 pd.DataFrame(sens).to_csv(out/'sensitivity_estimates.csv',index=False)
 # Mitigation is complete-trajectory paired; infeasible synthesis is never imputed.
 mr=[];md=[]
 for f in sorted((out/'mitigation_runs').glob('*.json')):
  r=json.loads(f.read_text())
  if r['Seed'] not in range(100,120):continue
  mr.extend(r['groups']);md.extend(r['diagnostics'])
 if mr:
  mg=pd.DataFrame(mr);mg.to_csv(out/'mitigation_monthly_counts.csv',index=False);pd.DataFrame(md).to_csv(out/'mitigation_diagnostics.csv',index=False);mt=[]
  for (seed,cond),g in mg.groupby(['Seed','Condition']):
   if g.Month.nunique()==11:mt.append({'Seed':seed,'Condition':cond}|summary_from_counts(g))
  mt=pd.DataFrame(mt);mt.to_csv(out/'mitigation_trajectory_summary.csv',index=False);me=[]
  for cond,g in mt.groupby('Condition'):
   r={'Condition':cond,'N_Complete_Seeds':len(g)}
   for c in ['Gap_pp','Coverage_pct','Rate_Black','Rate_White']:
    m,l,u,se=boot_mean(g[c],rng);r.update({c:m,c+'_Lower':l,c+'_Upper':u})
   r['DIR_Ratio_of_Mean_Rates']=r['Rate_Black']/r['Rate_White']
   ix=rng.integers(0,len(g),size=(4000,len(g)));q=g.Rate_Black.to_numpy()[ix].mean(axis=1)/g.Rate_White.to_numpy()[ix].mean(axis=1);r['DIR_Lower'],r['DIR_Upper']=np.quantile(q,[.025,.975])
   me.append(r)
  pd.DataFrame(me).to_csv(out/'mitigation_estimates.csv',index=False)
  status=[]
  diag=pd.DataFrame(md)
  for cond in ['raw','balanced_replace','ctgan_replace']:
   cg=mg[mg.Condition==cond];status.append({'Condition':cond,'Planned_Seed_Months':220,'Completed_Seed_Months':cg.groupby(['Seed','Month']).ngroups,'Complete_Trajectories':int((mt.Condition==cond).sum())})
  pd.DataFrame(status).to_csv(out/'mitigation_feasibility.csv',index=False);mc=[]
  base=mt[mt.Condition=='raw'].set_index('Seed')
  for cond in ['balanced_replace','ctgan_replace']:
   g=mt[mt.Condition==cond].set_index('Seed');common=g.index.intersection(base.index);r={'Condition':cond,'N_Pairs':len(common)}
   if len(common)==0:
    mc.append(r);continue
   for c in ['Gap_pp','Coverage_pct']:
    m,l,u,se=boot_mean(g.loc[common,c].to_numpy()-base.loc[common,c].to_numpy(),rng);r.update({c+'_Difference':m,c+'_Lower':l,c+'_Upper':u})
   m,l,u,se=boot_mean(np.abs(g.loc[common,'Gap_pp'].to_numpy())-np.abs(base.loc[common,'Gap_pp'].to_numpy()),rng);r.update({'Absolute_Gap_Difference':m,'Absolute_Gap_Lower':l,'Absolute_Gap_Upper':u});mc.append(r)
  pd.DataFrame(mc).to_csv(out/'mitigation_paired_contrasts.csv',index=False)
 print('Complete main trajectories:',n,flush=True);print(pd.DataFrame(est)[['City','Year','Policy','Stream','Gap_pp','Coverage_pct','Gap_pp_MCSE']].to_string(index=False))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',default='outputs/revision');a=p.parse_args();summarize(a.root)
