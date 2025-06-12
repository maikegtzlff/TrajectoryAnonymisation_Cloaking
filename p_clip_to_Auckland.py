#%%
import geopandas as gpd
import p_preprocessing as pping
from importlib import reload
reload(pping)

#%% get boundary of study location
sample_loc = 'Auckland, New Zealand'
mcp_level = 95
local_crs = 2193

#%% recalculate metrics - df before removing sensitive pois
traj_gdf_nf_active_desc_stps = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_gdf_nf_active_desc_stps.parquet')
# clip trajectories to study area 
traj_gdf_nf_active_desc_stps = pping.get_clip_studyarea(sample_loc, traj_gdf_nf_active_desc_stps)

# dropping columns that will be recalculated
traj_gdf_nf_active_desc_stps = traj_gdf_nf_active_desc_stps.drop(['t_si_sec', 't_l_m', 'u_dist_km', 'u_si_sec_median', 'mcp_geometry', 'u_mcp_level', 'u_mcp_area_m2', 'u_mcp_area_km2', 'rog_km'], axis=1)
# recalculate descrriptive statistics
traj_gdf_nf_active_desc_stps = pping.get_traj_descstats(traj_gdf_nf_active_desc_stps, mcp_level, local_crs)
traj_gdf_nf_active_desc_stps = pping.get_rog(traj_gdf_nf_active_desc_stps) # in main calculated while noise filtering data


#%% MUST LOOK AT TRAJECTORY LENGTH. any nan? --> set nan to 0 length
traj_gdf_nf_active_desc_stps['t_l_m'] = traj_gdf_nf_active_desc_stps['t_l_m'].fillna(0)
traj_gdf_nf_active_desc_stps['t_l_m'].isna().unique()
traj_gdf_nf_active_desc_stps.to_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_gdf_nf_active_desc_stps_studyarea.parquet')


#%% remove senstive POIS before cloaking 
# rog_poi_removed etc has to be reclaulcated after clipping to auckland too!
traj_gdf_nf_active_desc_stps.columns

#%%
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


#%%
import p_senpoi_time as senpoi
import pandas as pd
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
# clip to study area
reload(pping)
traj_stop_points = pping.get_clip_studyarea(sample_loc, traj_stop_points)



#%%
import s_clustering as clst
reload(clst)
rank_clustered_stppts = clst.get_ranked_clusters(traj_stop_points, 0.06, 4)
traj_stop_points = pd.DataFrame()
del traj_stop_points
gc.collect()
# cluster_centroid_ranked # no function is referencing the centroid, no need for get_ranked_clusters to even calcualte the centroids







#%% CLOAKING
