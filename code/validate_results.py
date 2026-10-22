"""Cross-file scientific invariants, including the matched mitigation baseline."""
from pathlib import Path
import json,unittest,sys
import numpy as np,pandas as pd
root=Path(sys.argv[1]) if len(sys.argv)>1 else Path('outputs/revision')
class ResultsChecks(unittest.TestCase):
 def test_complete_main_grid(self):
  d=pd.read_csv(root/'results/trajectory_summary.csv');self.assertEqual(len(d),560);self.assertTrue((d.N_Months==11).all());self.assertTrue((d.groupby(['City','Year','Policy','Stream']).size()==20).all());self.assertEqual(len(d.groupby(['City','Year','Policy','Stream'])),28)
 def test_fixed_incident_denominators(self):
  d=pd.read_csv(root/'results/monthly_group_counts.csv');self.assertTrue((d.N_Detected<=d.N_Total).all());self.assertTrue((d.N_Detected<=d.N_Mixed).all());self.assertTrue((d.N_Mixed<=d.N_Total).all());self.assertTrue((d.groupby(['City','Year','Month','Area_Group']).N_Total.nunique()==1).all())
 def test_mitigation_raw_is_identical_to_main_reference(self):
  g=pd.read_csv(root/'results/monthly_group_counts.csv');a=g[(g.City=='Baltimore')&(g.Year==2019)&(g.Policy=='gan')&(g.Stream=='reference')].set_index(['Seed','Month','Area_Group']);m=pd.read_csv(root/'results/mitigation_monthly_counts.csv');b=m[m.Condition=='raw'].set_index(['Seed','Month','Area_Group']).sort_index();a=a.sort_index();np.testing.assert_array_equal(a.N_Detected,b.N_Detected);np.testing.assert_array_equal(a.N_Total,b.N_Total)
 def test_mitigation_feasibility_not_imputed(self):
  f=pd.read_csv(root/'results/mitigation_feasibility.csv');self.assertTrue((f.Planned_Seed_Months==220).all());d=pd.read_csv(root/'results/mitigation_diagnostics.csv');self.assertEqual(len(d),220);self.assertEqual(int(d.Failure.notna().sum()),220-int(f.loc[f.Condition=='ctgan_replace','Completed_Seed_Months'].iloc[0]));self.assertEqual(int(f.loc[f.Condition=='ctgan_replace','Complete_Trajectories'].iloc[0]),0)
 def test_sensitivity_pair_counts(self):
  s=pd.read_csv(root/'results/sensitivity_estimates.csv');self.assertTrue((s.N_Seeds==5).all());self.assertEqual((s.Steps==1000).sum(),3)
 def test_tract_counts_reconcile(self):
  g=pd.read_csv(root/'results/monthly_group_counts.csv');x=pd.read_csv(root/'results/tract_month_counts.csv.gz',usecols=['City','Year','Seed','Policy','Stream','Month','Area_Group','N_Total','N_Detected']);keys=['City','Year','Seed','Policy','Stream','Month','Area_Group'];a=g.groupby(keys)[['N_Total','N_Detected']].sum().sort_index();b=x.groupby(keys)[['N_Total','N_Detected']].sum().sort_index();pd.testing.assert_frame_equal(a,b)
 def test_all_regression_fits_and_resamples(self):
  r=pd.read_csv(root/'results/tract_regression.csv');self.assertEqual(len(r),48);self.assertTrue((r.N_Seeds==20).all());self.assertTrue((r.Successful_Bootstraps==250).all());d=json.loads((root/'results/tract_regression_diagnostics.json').read_text());self.assertTrue(all(x['Converged'] and x['Design_Rank']==x['Design_Columns'] for x in d))
if __name__=='__main__':
 unittest.main(argv=[sys.argv[0]],verbosity=2)
