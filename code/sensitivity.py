from pathlib import Path
from concurrent.futures import ProcessPoolExecutor,as_completed
from simulation import run_job
import argparse
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--root',default='outputs/revision');p.add_argument('--workers',type=int,default=2);a=p.parse_args();jobs=[]
 for seed in range(100,105):
  for policy in ['gan','empirical']:
   base={'root':a.root,'city':'Baltimore','year':2019,'seed':seed,'policy':policy,'stream':'detected'}
   for radius in [400,1000,1500]:jobs.append(base|{'radius_ft':radius})
   for n in [30,90,120]:jobs.append(base|{'officers':n})
   for prob in [.5,.95]:jobs.append(base|{'p_base':prob})
   for prob in [.3,.8]:jobs.append(base|{'stream':'mixed','report_prob':prob})
  for stream in ['detected','mixed','reference']:jobs.append(base|{'policy':'gan','stream':stream,'steps':1000})
 with ProcessPoolExecutor(max_workers=a.workers) as ex:
  fs=[ex.submit(run_job,j) for j in jobs]
  for i,f in enumerate(as_completed(fs)):print(f'{i+1}/{len(fs)} '+f.result(),flush=True)
