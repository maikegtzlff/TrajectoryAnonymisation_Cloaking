#%% import libraries and set working directory
import os 
os.chdir('E:/')
print('current working directory:', os.getcwd())

import geopandas as gpd
import pandas as pd

import movingpandas as mpd
import warnings
warnings.filterwarnings("ignore")

from importlib import reload
import p_senpoi_seg as senpoi

from pathlib import Path



#%% data sample specific
#sample_loc = 'London, United Kingdom'
#sample_loc_dt = 'Europe/London'
sample_loc = 'Auckland, New Zealand'
sample_loc_dt = 'Pacific/Auckland'
mcp_level = 95
local_crs = 27700


#%% split area into four to reduce memory usage
# (a) get bbox
reload(senpoi)
import osmnx as ox
gdf_auckland_boundary = ox.geocode_to_gdf(sample_loc)
gdf_bbx = senpoi.get_split_bbox(gdf_auckland_boundary)

print(gdf_bbx.crs)
#gdf_bbx.explore(column='bbx_id', cmap='viridis', legend=True)

#%% FOR AUCKLAND: split bbx_1 into four again
bbx_1 = gdf_bbx[gdf_bbx['bbx_id']=='bbx_1'].copy()
bbx_1_split = senpoi.get_split_bbox(bbx_1)
del bbx_1

bbx_1_split['bbx_id'] = 'bbx_1_' + bbx_1_split['bbx_id'].astype(str)
#bbx_1_split.explore(column='bbx_id', cmap='viridis', legend=True)
#%% joing back to df
# drop original bbx_1
gdf_bbx = gdf_bbx.drop(gdf_bbx[gdf_bbx['bbx_id'] == 'bbx_1'].index)
gdf_bbx= pd.concat([gdf_bbx, bbx_1_split])
gdf_bbx.head(10)
#%%
gdf_bbx.explore(column='bbx_id', cmap='viridis', legend=True)
#%% export each bounding box
grouped = gdf_bbx.groupby(['bbx_id'])

for i, group in grouped:
    bbx = i[0]
    folder_path = Path(f'data/output/top100users_alltime_maike_test_all/preprocessing/POI/{bbx}')
    folder_path.mkdir(parents=True, exist_ok=True)
    group.to_parquet(f'data/output/top100users_alltime_maike_test_all/preprocessing/POI/{bbx}/akl_{bbx}.parquet')



#%% function to split gdf by bbx polygons, using spatial index
def get_split_gdf(gdf, bbx, loc, output_name, path='data/output/top100users_alltime_maike_test_all/preprocessing/POI'):

    # crs must be the same
    bbx = bbx.to_crs(gdf.crs)

    # clip gdf to each polygon
    bbx_grouped = bbx.groupby(['bbx_id'])

    for i, bbx_geom in bbx_grouped:
        bbx = i[0]
        print(bbx)
        sindex = gdf.sindex

        # use spatial index to filter geometries that intersect with bbx_geom
        p_matches_index = list(sindex.intersection(bbx_geom.geometry.iloc[0].bounds))

        # filter gpd for potential matches
        p_matches = gdf.iloc[p_matches_index]

        # clip filtered gpd
        gdf_clipped_bbx = gpd.clip(p_matches, bbx_geom)
        gdf_clipped_bbx['bbx_id'] = bbx

        if gdf_clipped_bbx.empty:
            print(f'No data in polygon {bbx}')
        else: # export to parquet
            folder_path = Path(f'{path}{bbx}')
            folder_path.mkdir(parents=True, exist_ok=True)
            gdf_clipped_bbx.to_parquet(f'{path}/{bbx}/{loc}_{output_name}_{bbx}.parquet')
  


#%%time
# (b) split buildings gdf
#gdf_buildings_akl = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/gdf_buildings_akl.parquet')  
#get_split_gdf(gdf_buildings_akl, gdf_bbx, 'akl', 'buildings_akl_split')
#print('split buidlings gdf')
#del gdf_buildings_akl
#%%
#test_bbx_1_bbx_2 = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/POI/bbx_1_bbx_2/akl_buildings_akl_split_bbx_1_bbx_2.parquet')
#print(test_bbx_1_bbx_2.crs) # wgs83
# expect bbx_1_bbx_2
#print(test_bbx_1_bbx_2.bbx_id.unique()) # bbx_1_bbx_2
#test_bbx_1_bbx_2.explore('bbx_id', cmap='flag', tiles='CartoDB Positron')


#%% (c.1) split trajectories by bbx
%%time
t_segments =  gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_seg_segpoints.parquet') 
get_split_gdf(t_segments, gdf_bbx, 'akl', 't_segments_split')
print('split t_segments gdf')
del t_segments

#%% (c.2) split traj_seg_lines by bbx
%%time
traj_seg_lines = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_seg_seglines.parquet')  
get_split_gdf(traj_seg_lines, gdf_bbx, 'akl', 'traj_seg_lines_split')
print('split traj_seg_lines gdf')
del traj_seg_lines
#%% (c.3) split lng_stops_lines by bbx
%%time
lng_stops_lines = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/lng_stops_lines.parquet')  
get_split_gdf(lng_stops_lines, gdf_bbx, 'akl', 'lng_stops_lines_split')
print('split lng_stops_lines gdf')
del lng_stops_lines





#########################################################################################################
#%% get sen poi by bbx
# no buildings in bbx_1_bbx_1
bbx = 'bbx_1_bbx_2'
bbx_gdf = gpd.read_parquet(f'data/output/top100users_alltime_maike_test_all/preprocessing/POI/{bbx}/akl_{bbx}.parquet')

senpoi_raw_bbx = senpoi.get_osmpoi(bbx_gdf)
senpoi_raw_bbx.explore()
#%% get polygons of poi
%%time
reload(senpoi)
bldng_fttprnt_bbx = gpd.read_parquet(f'data/output/top100users_alltime_maike_test_all/preprocessing/POI/{bbx}/akl_buildings_split_{bbx}.parquet')
senpoi_bbx_poly = senpoi.get_poi_poly(senpoi_raw_bbx, bldng_fttprnt_bbx, buffer_dist_m = 20,  poi_dist_m = 30, expected_crs=3857)
#%% control that crs works
#print(senpoi_bbx_poly.crs)
#senpoi_bbx_poly.head().explore()
#########################################################################################################


