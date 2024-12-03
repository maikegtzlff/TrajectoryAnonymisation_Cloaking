#%% import libraries and set working directory
import os 
#os.chdir(r'\\tsclient\R\AdvancedCloaking')
#os.chdir('R:/AdvancedCloaking/data/')
#os.chdir('/Volumes/ressci202400127-anonymisationdata/AdvancedCloaking/data/')
os.chdir('E:/')
print('current working directory:', os.getcwd())
import geopandas as gpd
import pandas as pd
import numpy as np


import movingpandas as mpd
import warnings
warnings.filterwarnings("ignore")

from importlib import reload
import p_preprocessing as pping
import datetime as dt
import p_senpoi_seg as senpoi




#%% data sample specific
#sample_loc = 'London, United Kingdom'
#sample_loc_dt = 'Europe/London'
sample_loc = 'Auckland, New Zealand'
sample_loc_dt = 'Pacific/Auckland'
mcp_level = 95
local_crs = 27700

#%%
# osm building outlines downloaded from geofabrik
# only 164 MB, crashes kernel when trying to load from Research Drive
#gdf_buildings = gpd.read_file('E:/data/POI/25102024_greater-london-latest-free.shp/gis_osm_buildings_a_free_1.shp')
gdf_buildings = gpd.read_file('E:/data/POI/Auckland_POI/new-zealand-latest-free.shp/gis_osm_buildings_a_free_1.shp')
# load buildings later. only when needed?

#%% load and manipluate trajectories
%%time
#traj_gdf = gpd.read_file('data/Maike_export_240223_London_BritishNationalGrid.gpkg')
#%%

#%% load uber media data
%%time
reload(pping)
traj_df = pping.load_UberNear('E:/data/raw_trajectories/topp100users_alltime/maike_test_all.csv')

#%% add missing columnnds
# datetime related columns
traj_df['datetime_gmt'] = pd.to_datetime(traj_df['unix_timestamp'], unit='s')
traj_df['datetime_gmt_tz'] = traj_df['datetime_gmt'].dt.tz_localize('UTC')
traj_df['datetime_loc_tz'] = traj_df['datetime_gmt_tz'].dt.tz_convert(sample_loc_dt)
traj_df['datetime'] = traj_df['datetime_loc_tz']
traj_df['date'] = traj_df['datetime_loc_tz'].dt.date

#distinguish between weekdays and weekends (Saturday=5, Sunday=6)
#traj_df['is_weekend'] = traj_df['datetime'].dt.weekday >= 5

# combine date and uid for trajectory id - one trajectory per user and day
traj_df['tid'] = traj_df['date'].astype(str).str.replace('-', '') + '_' + traj_df['uid']
# add point id to trajectory point
traj_df['point_id'] = traj_df['uid'] + '_' + traj_df['unix_timestamp'].astype(str) 

#%% to gpd
#traj_gdf = gpd.GeoDataFrame(
#        traj_df, geometry=gpd.points_from_xy(traj_df['lng'], traj_df['lat']), crs='EPSG:4326')
#traj_gdf['lng_4326'] = traj_gdf.geometry.x
#traj_gdf['lat_4326'] = traj_gdf.geometry.y

#traj_gdf.dtypes
#%% START PROCESSING DATA
#%% check all required columns are present
pping.check_columns(traj_gdf)

#%% (1) noise filter data and get rog because data is in skomb format already
%%time
reload(pping)
# input lat, lng columns must be in 4326
traj_gdf_nf = pping.get_nf_traj(traj_df)
# 10 minutes
#%%
del traj_df
#%% (2) find active users
# must have a minimum number of points within a certain daily time range
# i.e., 12 points between 8 am and 8pm daily, for at least 14 days (~ 1 point per hour)
traj_gdf_nf_active = pping.get_active_users(traj_gdf_nf)
del traj_gdf_nf

#%% (3) add more info to traj, i.e., total distance travelled by user, median sampling interval, MCP by user 
%%time
reload(pping)
traj_gdf_nf_active_desc = pping.get_traj_descstats(traj_gdf_nf_active, mcp_level, local_crs)
del traj_gdf_nf_active


#%% (4) create a table with descriptive statistics on data sample
reload(pping)
pping.get_descstats_table(traj_gdf_nf_active_desc, sample_loc)



#%% GET STOP POINTS
import s_stopdetection as stpdt
traj_stop_points, lng_stops_lines, traj_gdf_nf_active_desc_stps = stpdt.get_mpd_stop_points(df=traj_gdf_nf_active_desc, stay_lenght_s=180, stay_diameter_m=65)
print(traj_gdf_nf_active_desc_stps.stop_id.nunique()) # added info on stop segments to 'raw' trajectory
# 9 hours 13 min
#%%
del traj_gdf_nf_active_desc # to save memory

#%% export stops in case VM crashes (50/64GB)
print(type(traj_stop_points))
print(type(lng_stops_lines))
print(type(traj_gdf_nf_active_desc_stps))

#%%
%%time
traj_stop_points.to_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_stop_points.parquet')  
lng_stops_lines.to_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/lng_stops_lines.parquet')  
traj_gdf_nf_active_desc_stps.to_parquet('E:/data/output/top100users_salltime_maike_test_all/preprocessing/traj_gdf_nf_active_desc_stps.parquet')  

#%% load data needed for segmentation
%%time
traj_gdf_nf_active_desc_stps = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_gdf_nf_active_desc_stps.parquet') 
print(traj_gdf_nf_active_desc_stps.crs)

#%% REMOVE TRAJECTORY POINST IN PROXIMITY TO HEALTH POIremove trajectory points in proximity to health poi


#%% (1) apply function to get trajectory segments 
import p_trajseg as tseg
reload(tseg)
# trajectory with long stops marked
traj_gdf_nf_active_desc_stps = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_gdf_nf_active_desc_stps.parquet') 

#%% TRAJECTPRY SEGMENTATION - for full trajectory collection, not by user (split by user, but calculated for full sample)
#%% (1) splitting trajectory at 1 hour gaps
%%time
u_t_seg_gaps = tseg.get_traj_seg_gaps(traj_gdf_nf_active_desc_stps)
del traj_gdf_nf_active_desc_stps
# (2) splitting at stops: 90 seconds in 50m
tseg.get_traj_mov_seg(u_t_seg_gaps)
# (3) find missing trajectory points (i.e., stop segments)
tseg.get_traj_stop_seg(u_t_seg_gaps)
del u_t_seg_gaps

# total 12h 39 mins
#%% final segmented df: merge df of points together
%%time
movement_segments_segpoints = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/movement_segments_segpoints.parquet')
stop_segments_segpoints = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/stop_segments_segpoints.parquet')
tseg.get_segmented_traj(movement_segments_segpoints, stop_segments_segpoints, 'points')
del movement_segments_segpoints, stop_segments_segpoints

#%% final segmented df: merge df of lines together
%%time
movement_segments_seglines = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/movement_segments_seglines.parquet')
stop_segments_segpoints_seglines = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/stop_segments_segpoints_seglines.parquet')
tseg.get_segmented_traj(movement_segments_seglines, stop_segments_segpoints_seglines, 'lines')
del movement_segments_seglines, stop_segments_segpoints_seglines
 



#%% (2) get health POI, match to building footprint, buffer footprint by 30m (or 50m)
%%time
# reload missing data
t_segments =  gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_seg.parquet') 
lng_stops_lines = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/lng_stops_lines.parquet')  
traj_seg_lines = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_seg_lines.parquet')  
gdf_buildings_akl = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/gdf_buildings_akl.parquet')  

# Memory usage: 44/64GB
# alternatively: link pois to building footprint first, then remove data on unused buildings from environment before asigning trajectories to buildings
# first only assign trajectory segments to pois, then link these trajectories to the full trajectory
# split data into 4 sub-groups
#%%
%%time
reload(pping)
traj_seg_poi_removed, il_poi = pping.get_traj_poi_removed(osm_location = sample_loc, lng_stops_lines_df = lng_stops_lines, traj_seg_lines_df= traj_seg_lines, traj_seg_pts_df = t_segments, bldng_fttprnt_df= gdf_buildings_akl, expected_crs=local_crs)
del gdf_buildings
#%%
traj_seg_poi_removed.to_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_seg_poi_removed.parquet')  
il_poi.to_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/il_poi.parquet')  
##############################
#%% get polygons around sensitive pois
%%time
gdf_buildings_akl = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/gdf_buildings_akl.parquet')  

#%% split area into four to reduce memory usage
# (a) get bbox
reload(senpoi)
import osmnx as ox

gdf_auckland_boundary = ox.geocode_to_gdf(sample_loc)
gdf_bbx = senpoi.get_split_bbox(gdf_auckland_boundary)

print(gdf_bbx.crs)
gdf_bbx.explore(column='bbx_id', cmap='viridis', legend=True)

#%% split bbx_1 into four again
bbx_1 = gdf_bbx[gdf_bbx['bbx_id']=='bbx_1'].copy()
bbx_1_split = senpoi.get_split_bbox(bbx_1)
del bbx_1

bbx_1_split['bbx_id'] = 'bbx_1_' + bbx_1_split['bbx_id'].astype(str)
bbx_1_split.explore(column='bbx_id', cmap='viridis', legend=True)
#%% joing back to df
# drop original bbx_1
gdf_bbx = gdf_bbx.drop(gdf_bbx[gdf_bbx['bbx_id'] == 'bbx_1'].index)
gdf_bbx= pd.concat([gdf_bbx, bbx_1_split])
gdf_bbx.head(10)
#%%
gdf_bbx.explore(column='bbx_id', cmap='viridis', legend=True)


#%%
# (b) split gdf
reload(senpoi)
gdf_buildings_split = senpoi.get_split_gdf(gdf_buildings_akl, gdf_bbx)
gdf_buildings_split.head()




#%% get poi for one of the boundingboxes
%%time
from pathlib import Path

#export each bounding box
grouped = gdf_bbx.groupby(['bbx_id'])

for i, group in grouped:
    bbx = i[0]
    folder_path = Path(f'data/output/top100users_alltime_maike_test_all/preprocessing/POI/{bbx}')
    folder_path.mkdir(parents=True, exist_ok=True)
    group.to_parquet(f'data/output/top100users_alltime_maike_test_all/preprocessing/POI/{bbx}/akl_{bbx}.parquet')

#%% export buildings split by bbx
grouped = gdf_buildings_split.groupby(['bbx_id'])

for i, group in grouped:
    bbx = i[0]
    folder_path = Path(f'data/output/top100users_alltime_maike_test_all/preprocessing/POI/{bbx}')
    folder_path.mkdir(parents=True, exist_ok=True)
    group.to_parquet(f'data/output/top100users_alltime_maike_test_all/preprocessing/POI/{bbx}/akl_buildings_split_{bbx}.parquet')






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



#%% also clip trajectories by bbx? --> yes!!!!
#%% clip to bbx
# bbx_1_bbx_2
bbx = 'bbx_1_bbx_2'
bbx_gdf = gpd.read_parquet(f'data/output/top100users_alltime_maike_test_all/preprocessing/POI/{bbx}/akl_{bbx}.parquet')
#%%
traj_seg_lines = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_seg_lines.parquet')  
traj_seg_lines.head().explore() #points not lines
#lng_stops_lines = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/lng_stops_lines.parquet')  
#t_segments =  gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_seg.parquet') 

# ram from 4.23 to 19.63GB, parquet is 748MB
#%%
%%time
t_segments_bbx_1_bbx_2 = gpd.clip(t_segments, bbx_gdf)
print('clipped')
del t_segments
t_segments_bbx_1_bbx_2.to_parquet(f'data/output/top100users_alltime_maike_test_all/preprocessing/POI/{bbx}/akl_t_segments_{bbx}.parquet')
del t_segments_bbx_1_bbx_2


#%%
%%time
bbx = 'bbx_1_bbx_2'
traj_seg_lines_bbx_1_bbx_2 = gpd.read_parquet(f'data/output/top100users_alltime_maike_test_all/preprocessing/POI/{bbx}/akl_traj_seg_lines_{bbx}.parquet')
lng_stops_lines_bbx_1_bbx_2 = gpd.read_parquet(f'data/output/top100users_alltime_maike_test_all/preprocessing/POI/{bbx}/akl_lng_stops_lines_{bbx}.parquet')
t_segments_bbx_1_bbx_2 = gpd.read_parquet(f'data/output/top100users_alltime_maike_test_all/preprocessing/POI/{bbx}/akl_t_segments_{bbx}.parquet')

#%%
senpoi_bbx_poly.explore() # polygons of sensitive pois
#%%
lng_stops_lines_bbx_1_bbx_2.head().explore() # longs stops represented by lines
#%%
traj_seg_lines_bbx_1_bbx_2.head().explore() # trajectory segments as lines: PROBLEM: POINTS
#%%
t_segments_bbx_1_bbx_2.head().explore() # points, expected points (?)
#%%
bldng_fttprnt_bbx.head().explore() # building footprint

#%%
%%time
reload(senpoi)
t_segments_bbx_1_bbx_2_poirmvd =  senpoi.get_traj_poi_removed(senpoi_bbx_poly, lng_stops_lines_bbx_1_bbx_2, traj_seg_lines_bbx_1_bbx_2, t_segments_bbx_1_bbx_2, bldng_fttprnt_bbx, poi_dist_m = 30, expected_crs=3857)


##############################

#%% CLUSTERING - cluster stop points, and ranking clusters for cloaking
%%time 
import s_clustering as clst
reload(clst)
rank_clustered_stppts = clst.get_ranked_clusters(traj_stop_points, 0.06, 4)
#del traj_stop_points
# cluster_centroid_ranked # no function is referencing the centroi, no need for get_ranked_clusters to even calcualte the centroids

#%% CLOAKING
# prep data: only one uid column, crs in m
# remove duplicate columns
rank_clustered_stppts = pping.get_crs_projected(rank_clustered_stppts, expected_crs=local_crs)
rank_clustered_stppts['lng'] = rank_clustered_stppts.geometry.x
rank_clustered_stppts['lat'] = rank_clustered_stppts.geometry.y
print('cluster size (# of stop points):\n',rank_clustered_stppts.groupby('cluster_id')['stop_id'].size().reset_index())

rank_clustered_stppts.rename(columns={'uid_x': 'uid'}, inplace=True)
#%% store clustered stop points, i.e., no noise
l_rank_clustered_stppts = rank_clustered_stppts.stop_id.unique().tolist()
len(l_rank_clustered_stppts)

#%% add trajectory length  after removing poi
%%time
reload(pping)
# get traj length for poi removed trajectory
# rename raw columns
raw_columns = ['rog_km', 't_si_sec', 't_l_m', 'u_dist_km', 'u_si_sec_median', 'mcp_geometry', 'u_mcp_area_m2', 'u_mcp_area_km2']
traj_seg_poi_removed.rename(columns={col: col + '_raw' for col in raw_columns}, inplace=True)

seg_poi_removed_length = pping.get_traj_descstats(traj_seg_poi_removed, mcp_level, local_crs)
seg_poi_removed_length.rename(columns={col: col + '_poi_rmvd' for col in raw_columns}, inplace=True)


print(seg_poi_removed_length.dtypes)
# add datetime column
#seg_poi_removed_length = pping.get_datetime(seg_poi_removed_length, sample_loc_dt)

#%% get RoG after POI removal
# get RoG
seg_poi_removed_length_rog = pping.get_rog(seg_poi_removed_length)
seg_poi_removed_length_rog.rename(columns={'rog_km': 'rog_km_poi_removed'}, inplace=True)

#%% add info on clustered stop points to df
#print('all stop points, including noise: ', seg_poi_removed_length_rog.stop_id.nunique())
#print('clustered stop points, i.e. no noise: ', len(l_rank_clustered_stppts))
seg_poi_removed_length_rog['stop_id_clustered'] = np.where(seg_poi_removed_length_rog['stop_id'].isin(l_rank_clustered_stppts), seg_poi_removed_length_rog['stop_id'], np.nan)

#%% delete all variables not used in final cloaking function to save memory
keep_vars = ['ni', 'seg_poi_removed_length_rog', 'rank_clustered_stppts', 'mcp_level', 'expected_crs']
global_vars = list(globals().keys())

for var in global_vars:
    if var not in keep_vars:
        del globals()[var]

#%% repeat cloaking 100 times to look at median information (and other metrics)
%%time
import c_cloaking as clk
reload(clk)

ni = 10
cloaked_t_final, t_cloaked_rpt_il_raw_df, t_cloaked_rpt_il_df, t_cloaked_rpt_chngL_raw_df, t_cloaked_rpt_chngMCP_raw_df, t_cloaked_rpt_chngRoG_raw_df, t_cloaked_rpt_JSDduration_df, t_cloaked_rpt_JSDLocNum_df, t_cloaked_rpt_JSDrank_sametop10_df, t_cloaked_rpt_JSDrank_newtop10_df  = clk.cloaking_traj(ni, seg_poi_removed_length_rog, rank_clustered_stppts, [2, 4, 5, 10], mcp_level, [range(100,151), range(200,301), range(400,501)], expected_crs = local_crs)
# t_cloaked_rpt_chngL_poirmvd_df, t_cloaked_rpt_chngMCP_poirmvd_df, t_cloaked_rpt_chngRoG_poirmvd_df


# %%
