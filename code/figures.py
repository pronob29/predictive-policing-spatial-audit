"""Publication figures generated only from accepted saved experiment outputs."""
from pathlib import Path
import argparse,json
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from simulation import summary_from_counts

plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.titlesize':11,'legend.fontsize':9,'savefig.dpi':240})
COL={'gan':'#0072B2','empirical':'#D55E00','uniform':'#666666'};NAME={'gan':'Generative model','empirical':'Empirical sampling','uniform':'Uniform area'};STREAM={'detected':'Patrol detections','mixed':'Mixed observations','reference':'Full-record reference'}

def save(fig,root,name):
 fig.savefig(root/'figures'/f'{name}.png',bbox_inches='tight');plt.close(fig)

def main(root):
 root=Path(root);e=pd.read_csv(root/'results/main_estimates.csv');g=pd.read_csv(root/'results/monthly_group_counts.csv');s=pd.read_csv(root/'results/trajectory_summary.csv');c=pd.read_csv(root/'results/paired_contrasts.csv');rng=np.random.default_rng(20261024)
 # Figure 1: signed gaps; the paired coverage estimates are in manuscript Table 2.
 fig,axs=plt.subplots(2,2,figsize=(6.5,6.0),sharey=True)
 for ax,(city,year) in zip(axs.flat,[('Baltimore',2017),('Baltimore',2018),('Baltimore',2019),('Chicago',2022)]):
  subset=e[(e.City==city)&(e.Year==year)]
  for j,stream in enumerate(['detected','mixed','reference']):
   for k,policy in enumerate(['gan','empirical']):
    z=subset[(subset.Policy==policy)&(subset.Stream==stream)].iloc[0];x=j+(-.14 if k==0 else .14)
    ax.errorbar(x,z['Gap_pp'],yerr=[[z['Gap_pp']-z['Gap_pp_Lower']],[z['Gap_pp_Upper']-z['Gap_pp']]],fmt='o' if k==0 else 's',color=COL[policy],capsize=3,label=NAME[policy] if j==0 else None)
  z=subset[subset.Policy=='uniform'].iloc[0];ax.axhline(z.Gap_pp,color=COL['uniform'],ls=':',label='Uniform area mean');ax.axhline(0,color='black',lw=.6);ax.set_xticks([0,1,2],['Patrol','Mixed','Reference'],rotation=20);ax.set_title(f'{city} {year}');ax.grid(axis='y',alpha=.18)
 handles,labels=axs[0,0].get_legend_handles_labels();fig.legend(handles,labels,loc='lower center',ncol=2,frameon=False);fig.supylabel('Black-area minus White-area detection gap (pp)',fontsize=10);fig.tight_layout(rect=[0,.09,1,1]);save(fig,root,'fig1_main_comparisons')
 # Figure 2: trajectories, not independent months, generate pointwise bootstrap bands.
 fig,axs=plt.subplots(2,2,figsize=(6.5,5.5),sharex=True,sharey=True)
 monthly=[]
 for keys,sub in g.groupby(['City','Year','Seed','Policy','Stream','Month']):monthly.append(dict(zip(['City','Year','Seed','Policy','Stream','Month'],keys))|summary_from_counts(sub))
 m=pd.DataFrame(monthly);m.to_csv(root/'results/monthly_trajectory_metrics.csv',index=False)
 for ax,(city,year) in zip(axs.flat,[('Baltimore',2017),('Baltimore',2018),('Baltimore',2019),('Chicago',2022)]):
  for stream,style in [('detected','-'),('mixed','--'),('reference',':')]:
   z=m[(m.City==city)&(m.Year==year)&(m.Policy=='gan')&(m.Stream==stream)].pivot(index='Seed',columns='Month',values='Gap_pp');v=z.to_numpy();boot=v[rng.integers(0,len(v),size=(2000,len(v)))].mean(axis=1);lo,hi=np.quantile(boot,[.025,.975],axis=0);months=z.columns.to_numpy();line=ax.plot(months,v.mean(axis=0),ls=style,label=STREAM[stream])[0];ax.fill_between(months,lo,hi,color=line.get_color(),alpha=.12)
  ax.axhline(0,color='black',lw=.7);ax.set_title(f'{city} {year}');ax.set_xticks(range(2,13,2));ax.grid(axis='y',alpha=.18)
 axs[0,0].legend();axs[1,0].set_xlabel('Month');axs[1,1].set_xlabel('Month');fig.supylabel('Black-area minus White-area detection rate (percentage points)');fig.tight_layout();save(fig,root,'fig2_monthly_gaps')
 # Figure 3: conditional feedback contrast, including magnitude and coverage.
 fig,axs=plt.subplots(1,2,figsize=(6.5,4.3),sharey=True);z=c[(c.Policy_A=='gan')&(c.Policy_B=='gan')]
 for j,stream in enumerate(['detected','mixed']):
  q=z[z.Stream_A==stream].sort_values(['City','Year']);x=np.arange(len(q))+(-.10 if j==0 else .10)
  for ax,metric,lo,hi in [(axs[0],'Absolute_Gap_Difference','Absolute_Gap_Lower','Absolute_Gap_Upper'),(axs[1],'Coverage_pct_Difference','Coverage_pct_Lower','Coverage_pct_Upper')]:ax.errorbar(q[metric],x,xerr=[q[metric]-q[lo],q[hi]-q[metric]],fmt='o' if j==0 else 's',capsize=3,label=STREAM[stream]);ax.set_yticks(np.arange(len(q)),[f'{r.City} {r.Year}' for r in q.itertuples()]);ax.axvline(0,color='black',lw=.7);ax.grid(axis='x',alpha=.18)
 axs[0].set_xlabel('Change in absolute gap\n(percentage points)');axs[1].set_xlabel('Change in coverage\n(percentage points)');axs[1].tick_params(labelleft=False);handles,labels=axs[0].get_legend_handles_labels();fig.legend(handles,labels,loc='lower center',ncol=2,frameon=False);fig.tight_layout(rect=[0,.09,1,1]);save(fig,root,'fig3_feedback_contrasts')
 # Figure 4: CTGAN must compete with simple replacement and preserve coverage.
 if (root/'results/mitigation_estimates.csv').exists():
  z=pd.read_csv(root/'results/mitigation_estimates.csv').set_index('Condition').reindex(['raw','balanced_replace','ctgan_replace']);fig,axs=plt.subplots(1,2,figsize=(6.5,3.5))
  for ax,metric in zip(axs,['Gap_pp','Coverage_pct']):
   ax.errorbar(np.arange(len(z)),z[metric],yerr=[z[metric]-z[metric+'_Lower'],z[metric+'_Upper']-z[metric]],fmt='o',color=COL['gan'],capsize=4);ax.set_xticks(range(3),['Raw','Simple\nreplacement','CTGAN\nreplacement']);ax.set_xlim(-.4,2.5);ax.grid(axis='y',alpha=.18)
  
  if pd.isna(z.loc['ctgan_replace','Gap_pp']):
   for ax in axs:ax.text(2,.5,'No complete\nannual trajectory',transform=ax.get_xaxis_transform(),ha='center',va='center',fontsize=8,color='#666666')
  axs[0].axhline(0,color='black',lw=.7);axs[0].set_ylabel('Black-area minus White-area gap (pp)');axs[1].set_ylabel('All-incident coverage (%)');fig.tight_layout();save(fig,root,'fig4_mitigation')
 # Supplemental figure: spatial fit, with lower divergence preferred.
 d=pd.read_csv(root/'results/training_diagnostics.csv');fig,axs=plt.subplots(2,2,figsize=(7,5.8),sharey=True)
 for ax,(city,year) in zip(axs.flat,[('Baltimore',2017),('Baltimore',2018),('Baltimore',2019),('Chicago',2022)]):
  z=d[(d.City==city)&(d.Year==year)&(d.Stream=='reference')];vals=[z[z.Policy==p].groupby('Seed').Future_JS.mean().to_numpy() for p in ['gan','empirical','uniform']];ax.boxplot(vals,tick_labels=['Generative','Empirical','Uniform'],showfliers=True);ax.tick_params(axis='x',rotation=30);ax.set_title(f'{city} {year}');ax.grid(axis='y',alpha=.18)
 fig.supylabel('Next-month spatial divergence');fig.tight_layout();save(fig,root,'figS1_spatial_fit')
 # Supplemental figure: ten primary-count cells cannot rescue arbitrary epsilon.
 leg=pd.read_csv(root/'legacy_recomputed_summary.csv');fig,ax=plt.subplots(figsize=(8.6,4));q=leg[leg.Mode=='detected'];ax.bar(np.arange(len(q)),q.Pooled_DIR,color=['#0072B2']*3+['#D55E00']);ax.axhline(1,color='black',ls=':');ax.set_xticks(range(len(q)),[f'{r.City}\n{r.Year}' for r in q.itertuples()]);ax.set_ylabel('Legacy ratio from pooled incident counts');ax.set_title('Legacy reaggregation is an audit, not a corrected simulation');fig.tight_layout();save(fig,root,'figS2_legacy_ratios')
 print('Figures generated',flush=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',default='outputs/revision');a=p.parse_args();main(a.root)
