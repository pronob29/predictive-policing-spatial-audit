"""Retrieve publicly accessible authoritative inputs. No Census API key is needed.
The processed crime archive must be restored from source_materials/legacy_processed.
"""
from pathlib import Path
import argparse,requests,hashlib,json,zipfile,shapefile
p=argparse.ArgumentParser();p.add_argument('--work',default='work/revision');a=p.parse_args();w=Path(a.work);w.mkdir(parents=True,exist_ok=True)
md='https://www2.census.gov/programs-surveys/acs/summary_file/2019/data/5_year_seq_by_state/Maryland/Tracts_Block_Groups_Only/'
acs='https://www2.census.gov/programs-surveys/acs/summary_file/2022/table-based-SF/data/5YRData/'
urls={'arxiv_source.tar':'https://arxiv.org/src/2603.18987v2','original_preprint.pdf':'https://arxiv.org/pdf/2603.18987v2','md_race.zip':md+'20195md0003000.zip','md_poverty.zip':md+'20195md0047000.zip','md_income.zip':md+'20195md0058000.zip','md_geo.csv':md+'g20195md.csv','acs2019_lookup.txt':'https://www2.census.gov/programs-surveys/acs/summary_file/2019/documentation/user_tools/ACS_5yr_Seq_Table_Number_Lookup.txt','acs2022_race.dat':acs+'acsdt5y2022-b02001.dat','acs2022_income.dat':acs+'acsdt5y2022-b19013.dat','acs2022_poverty.dat':acs+'acsdt5y2022-b17001.dat','baltimore_tracts2019.geojson':'https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/tigerWMS_ACS2019/MapServer/8/query?where=STATE%3D%2724%27%20AND%20COUNTY%3D%27510%27&outFields=GEOID,NAME&outSR=4326&f=geojson','illinois2022_tracts.zip':'https://www2.census.gov/geo/tiger/TIGER2022/TRACT/tl_2022_17_tract.zip','chicago_boundary_test.geojson':'https://data.cityofchicago.org/resource/qqq8-j68g.geojson','journal_guidelines.pdf':'https://jdmdh.episciences.org/public/author_guidelines.pdf'}
manifest=[]
for name,url in urls.items():
 f=w/name
 if not f.exists():
  r=requests.get(url,timeout=180);r.raise_for_status();f.write_bytes(r.content)
 manifest.append({'file':name,'url':url,'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'bytes':f.stat().st_size})
z=zipfile.ZipFile(w/'illinois2022_tracts.zip');stem='tl_2022_17_tract';s=shapefile.Reader(shp=z.open(stem+'.shp'),shx=z.open(stem+'.shx'),dbf=z.open(stem+'.dbf'));fs=[{'type':'Feature','properties':{'GEOID':x.record.GEOID,'NAME':x.record.NAME},'geometry':x.shape.__geo_interface__} for x in s.iterShapeRecords() if x.record.COUNTYFP=='031'];(w/'cook_tracts2022.geojson').write_text(json.dumps({'type':'FeatureCollection','features':fs}));(w/'download_manifest.json').write_text(json.dumps(manifest,indent=2));print('Verified downloads:',len(manifest))
