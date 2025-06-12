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




#%% data sample specific
#sample_loc = 'London, United Kingdom'
#sample_loc_dt = 'Europe/London'
sample_loc = 'Auckland, New Zealand'
sample_loc_dt = 'Pacific/Auckland'
mcp_level = 95
local_crs = 2193
# 2193 for nzgd2000 
# 27700 for OSGB36

#%%
# osm building outlines downloaded from geofabrik
# only 164 MB, crashes kernel when trying to load from Research Drive
#gdf_buildings = gpd.read_file('E:/data/POI/25102024_greater-london-latest-free.shp/gis_osm_buildings_a_free_1.shp')
#gdf_buildings = gpd.read_file('E:/data/POI/Auckland_POI/new-zealand-latest-free.shp/gis_osm_buildings_a_free_1.shp')
# load buildings later. only when needed?

#%% load and manipluate trajectories
#traj_gdf = gpd.read_file('data/Maike_export_240223_London_BritishNationalGrid.gpkg')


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
traj_gdf = gpd.GeoDataFrame(traj_df, geometry=gpd.points_from_xy(traj_df['lng'], traj_df['lat']), crs='EPSG:4326')
traj_gdf['lng_4326'] = traj_gdf.geometry.x
traj_gdf['lat_4326'] = traj_gdf.geometry.y

#traj_gdf.dtypes
#%% START PROCESSING DATA
#%% check all required columns are present
pping.check_columns(traj_gdf)

#%% (0) CLIP DATA TO STURDY AREA
traj_gdf = pping.get_clip_studyarea(sample_loc, traj_gdf)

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
traj_gdf_nf_active_desc['t_l_m'] = traj_gdf_nf_active_desc['t_l_m'].fillna(0)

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





#%% REMOVE TRAJECTORY POINST IN PROXIMITY TO HEALTH POIremove trajectory points in proximity to health poi
############## only loading data because main has stopped running ##############
#%% load data
bldng_fttprnt =  gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/gdf_buildings_akl.parquet')
stops_lines = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/lng_stops_lines.parquet')

# trajectory with long stops marked
traj_gdf_nf_active_desc_stps = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_gdf_nf_active_desc_stps.parquet') 
# add start and end times of stops to stop
stops_times = stops_lines[['tid', 'start_t', 'end_t']].copy()
stops_times.rename(columns={'tid':'stop_id'}, inplace=True)
traj_gdf_nf_active_desc_stps = traj_gdf_nf_active_desc_stps.merge(stops_times, on= 'stop_id', how = 'left')
# get unix timestamp from start and end column
traj_gdf_nf_active_desc_stps['start_t_unix'] = traj_gdf_nf_active_desc_stps['start_t'].astype('int64') // 10**9
traj_gdf_nf_active_desc_stps['end_t_unix'] = traj_gdf_nf_active_desc_stps['end_t'].astype('int64') // 10**9
# look for missing columns for cloaking
# AttributeError: 'GeoDataFrame' object has no attribute 'n_pts_raw'
traj_gdf_nf_active_desc_stps['n_pts_raw'] = traj_gdf_nf_active_desc_stps.groupby('uid')['point_id'].transform(lambda x: x.nunique())
traj_gdf_nf_active_desc_stps.head()

##################################################################################################

#%%
import p_senpoi_time as senpoi
traj_gdf_nf_active_desc_stps_senpts_rmvd, senpts_rmvd_per = senpoi.get_pts_senpoi_rmvd(traj_gdf_nf_active_desc_stps, sample_loc, bldng_fttprnt, stops_lines, expected_crs=local_crs)
print(f'percentage of trajectory points removed due to sensitive POIs: {senpts_rmvd_per}') 

traj_gdf_nf_active_desc_stps = pd.DataFrame()
bldng_fttprnt = pd.DataFrame()
stops_lines = pd.DataFrame()
del traj_gdf_nf_active_desc_stps, bldng_fttprnt, stops_lines
import gc
gc.collect() 

#%% add trajectory length  and rog after removing poi
%%time
reload(pping)
# get traj length for poi removed trajectory
# rename raw columns
raw_columns = ['rog_km', 't_si_sec', 't_l_m', 'u_dist_km', 'u_si_sec_median', 'mcp_geometry', 'u_mcp_area_m2', 'u_mcp_area_km2']
traj_gdf_nf_active_desc_stps_senpts_rmvd.rename(columns={col: col + '_raw' for col in raw_columns}, inplace=True)

traj_gdf_nf_active_desc_stps_senpts_rmvd = pping.get_traj_descstats(traj_gdf_nf_active_desc_stps_senpts_rmvd, mcp_level, local_crs)
traj_gdf_nf_active_desc_stps_senpts_rmvd.rename(columns={col: col + '_poi_rmvd' for col in raw_columns}, inplace=True)

print(traj_gdf_nf_active_desc_stps_senpts_rmvd.dtypes)

# get RoG
traj_gdf_nf_active_desc_stps_senpts_rmvd = pping.get_rog(traj_gdf_nf_active_desc_stps_senpts_rmvd)
traj_gdf_nf_active_desc_stps_senpts_rmvd.rename(columns={'rog_km': 'rog_km_poi_removed'}, inplace=True)




#%% CLUSTERING - cluster stop points, and ranking clusters for cloaking
%%time 
traj_stop_points = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_stop_points.parquet') 

import s_clustering as clst
reload(clst)
rank_clustered_stppts = clst.get_ranked_clusters(traj_stop_points, 0.06, 4)
traj_stop_points = pd.DataFrame()
del traj_stop_points
gc.collect()
# cluster_centroid_ranked # no function is referencing the centroid, no need for get_ranked_clusters to even calcualte the centroids







#%% prep for CLOAKING
# prep data: only one uid column, crs in m
# remove duplicate columns
rank_clustered_stppts = pping.get_crs_projected(rank_clustered_stppts, expected_crs=local_crs)
rank_clustered_stppts['lng'] = rank_clustered_stppts.geometry.x
rank_clustered_stppts['lat'] = rank_clustered_stppts.geometry.y
print('cluster size (# of stop points):\n',rank_clustered_stppts.groupby('cluster_id')['stop_id'].size().reset_index())

rank_clustered_stppts.rename(columns={'uid_x': 'uid'}, inplace=True)
# store clustered stop points, i.e., no noise
l_rank_clustered_stppts = rank_clustered_stppts.stop_id.unique().tolist()
len(l_rank_clustered_stppts)


# add info on clustered stop points to df
#print('all stop points, including noise: ', traj_gdf_nf_active_desc_stps_senpts_rmvd_length_rog.stop_id.nunique())
#print('clustered stop points, i.e. no noise: ', len(l_rank_clustered_stppts))
traj_gdf_nf_active_desc_stps_senpts_rmvd['stop_id_clustered'] = np.where(traj_gdf_nf_active_desc_stps_senpts_rmvd['stop_id'].isin(l_rank_clustered_stppts), traj_gdf_nf_active_desc_stps_senpts_rmvd['stop_id'], np.nan)

traj_gdf_nf_active_desc_stps_senpts_rmvd.to_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_gdf_nf_active_desc_stps_senpts_rmvd_length_rog_studyarea.parquet')
#traj_gdf_nf_active_desc_stps_senpts_rmvd_length_rog = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_gdf_nf_active_desc_stps_senpts_rmvd_length_rog.parquet')
#traj_gdf_nf_active_desc_stps_senpts_rmvd_length_rog.head()

#%% delete all variables not used in final cloaking function to save memory
import pandas as pd
stops_times = pd.DataFrame()
del stops_times
keep_vars = ['ni', 'traj_gdf_nf_active_desc_stps_senpts_rmvd_length_rog', 'rank_clustered_stppts', 'mcp_level', 'expected_crs']
global_vars = list(globals().keys())

for var in global_vars:
    if var not in keep_vars:
        del globals()[var]
        
import gc
gc.collect()




#%% cloaking

#%% repeat cloaking 100 times to look at median information (and other metrics)
%%time
import c_cloaking as clk

ni = 10
cloaked_t_final, t_cloaked_rpt_il_raw_df, t_cloaked_rpt_il_df, t_cloaked_rpt_chngL_raw_df, t_cloaked_rpt_chngMCP_raw_df, t_cloaked_rpt_chngRoG_raw_df, t_cloaked_rpt_JSDduration_df, t_cloaked_rpt_JSDLocNum_df, t_cloaked_rpt_JSDrank_sametop10_df, t_cloaked_rpt_JSDrank_newtop10_df  = clk.cloaking_traj(ni, traj_gdf_nf_active_desc_stps_senpts_rmvd, rank_clustered_stppts, [2, 5, 10], mcp_level, [range(100,151), range(200,301), range(400,501)], expected_crs = local_crs)
# t_cloaked_rpt_chngL_poirmvd_df, t_cloaked_rpt_chngMCP_poirmvd_df, t_cloaked_rpt_chngRoG_poirmvd_df



 
=======
#%% load libraries and data
import os
import pandas as pd
import geopandas as gpd
import datetime

import skmob # for noise filtering

import warnings
warnings.filterwarnings('ignore')

# set wd
os.chdir('D:/DataProcessing/CloakingTrajectories')

#%% ##### loading and preprocessing data #####
import preprocessing as pp
#%% noise filtering data and making sure users are active on at least 14 days
%%time
df_nf_a, df_rsts = pp.preprocess_traj('D:/RawData/MobilePhoneData/top100users_alltime/maike_test_all.csv', 'UberMediaNear100', 
                 'hashed_id', 'unix_timestamp', 'longitude', 'latitude', 
                 maxspeedkmh=150, ndaysactive=14, aminhour=8, amaxhour=20, npointsactive=12)

df_nf_a
#%%
df_rsts.head()
#%%
#%% saving as csv
#df_nf_a.to_csv('output/UberNear/preprocessing/230524_150524_maike_test_all_noisefiltered.csv', index=False)
#df_rsts.to_csv('output/UberNear/preprocessing/230524_150524_maike_test_all_noisefiltered_rsts.csv', index=False)


#%% get stop points, cluster stop points, and ranking clusters for cloaking
%%time
import movingpandas as mpd
import significantlocations as sigloc

clusters_bsed_stoppoints = sigloc.get_stops_rank_clusters(df=df_nf_a, stay_lenght_s=180, stay_diameter_m=65, cluster_km=0.06, cluster_minpts=4)
print(type(clusters_bsed_stoppoints)) # should be geopandas
#clusters_bsed_stoppoints.head()


#%% saving as csv
#clusters_bsed_stoppoints.to_csv('output/UberNear/stoppoints/200524_maike_test_all_stoppoints_clustered_r.csv', index=False)
#clusters_bsed_stoppoints.explore()

#%% load data
%%time
df_nf_a_df = pd.read_csv('output/UberNear/preprocessing/230524_150524_maike_test_all_noisefiltered.csv')
df_nf_a = gpd.GeoDataFrame(df_nf_a_df, geometry=gpd.points_from_xy(df_nf_a_df.lng, df_nf_a_df.lat), crs='EPSG:4326')
clusters_bsed_stoppoints_df = pd.read_csv('output/UberNear/stoppoints/200524_maike_test_all_stoppoints_clustered_r.csv')
clusters_bsed_stoppoints = gpd.GeoDataFrame(clusters_bsed_stoppoints_df, geometry=gpd.points_from_xy(clusters_bsed_stoppoints_df.centroid_lng, clusters_bsed_stoppoints_df.centroid_lat), crs='EPSG:4326')
#%% cloaking - based on randomly displaced centroid, at different parameters
from importlib import reload
reload(clkng)
#import cloakingtraj as clkng
#%%
%%time
#CPU times: total: 13min 47s
#Wall time: 14min 24s
sigl = [2, 4, 5, 10]
cdist = [100, 200, 500]
cloaked_list = []

for i_sigl in sigl:
    for c_dist in cdist:
        print('significance level:', i_sigl)
        print('cloaking distance: ', c_dist)

        cloaked = clkng.get_cloakedtraj(i_sigl, clusters_bsed_stoppoints, df_nf_a, c_dist, 60, 30)
        # need something on cloaking method and data sample
        cloaked['dataset'] = 'UberMediaNear_top100'
        cloaked['cloaking_parameters'] = f'cloaking_top{i_sigl}_b{c_dist}m_minmaxd3060m'
        cloaked_list.append(cloaked)

#%% exporting cloaked trajectories
%%time
cloaked_df = pd.concat(cloaked_list)
cloaked_df.to_csv('output/UberNear/cloaking/230524_maike_test_all_stoppoints_cloaked.csv', index=False)


#%%

