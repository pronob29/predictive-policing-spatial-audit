import unittest
import numpy as np,pandas as pd
from shapely.geometry import box
from simulation import detection_prob,safe_ratio,summary_from_counts,uniform_sample,train_gan,gan_sample
class ScientificChecks(unittest.TestCase):
 def test_metric_zero_and_missing(self):
  self.assertTrue(np.isinf(safe_ratio(.1,0)));self.assertTrue(np.isnan(safe_ratio(0,0)));self.assertTrue(np.isnan(safe_ratio(np.nan,.1)))
 def test_known_physical_distances(self):
  q=np.array([[0.,0.],[200.,0.],[214.,0.]])
  p=detection_prob(q,np.array([[0.,0.]]),213.36,.85)
  np.testing.assert_allclose(p,[.85,.85,0.]);np.testing.assert_allclose(detection_prob(q,np.zeros((2,2)),213.36,.85),[.9775,.9775,0.])
 def test_pooled_rates_not_mean_monthly_ratios(self):
  g=pd.DataFrame({'Area_Group':['Black-majority','White-majority','Black-majority','White-majority','Other'],'N_Total':[100,100,100,100,100],'N_Detected':[10,0,10,20,10]})
  r=summary_from_counts(g);self.assertEqual(r['DIR'],1);self.assertEqual(r['Gap_pp'],0)
 def test_uniform_domain_and_reproducibility(self):
  a=uniform_sample(1000,box(0,0,100,200),np.random.default_rng(8));b=uniform_sample(1000,box(0,0,100,200),np.random.default_rng(8));np.testing.assert_array_equal(a,b);self.assertTrue(((a>0)&(a<np.array([100,200]))).all())
 def test_gan_scaling_and_eval(self):
  domain=box(0,0,100,200);coords=uniform_sample(50,domain,np.random.default_rng(9));g,_=train_gan(coords,domain.bounds,1,steps=2);self.assertFalse(g.training);x,_=gan_sample(60,g,domain,2);self.assertTrue(((x>=0)&(x<=np.array([100,200]))).all())
if __name__=='__main__':unittest.main()
