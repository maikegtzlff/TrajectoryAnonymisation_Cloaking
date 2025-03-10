#%% import libraries and set working directory
import os 
os.chdir('D:/')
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
mcp_level = 95
sample_loc = 'Beijing, China'
sample_loc_dt = 'Asia/Shanghai'
local_crs = 4549

#%% load and manipluate trajectories
%%time
reload(pping)
traj_df = pd.read_parquet('D:/data/Geolife/Geolife.parquet')
pping.check_columns(traj_df)
#%% for geolife data
traj_df.rename(columns={'user_id': 'uid', 'longitude':'lng', 'latitude':'lat', 'tracked_at':'datetime_gmt'}, inplace=True)
print(traj_df.columns)
#%% add missing columnns
# datetime related columns
#traj_df['datetime_gmt'] = pd.to_datetime(traj_df['unix_timestamp'], unit='s')#traj_df['datetime_gmt'] = pd.to_datetime(traj_df['unix_timestamp'], unit='s')
traj_df['datetime_gmt_tz'] = pd.to_datetime(traj_df['datetime_gmt'])
#traj_df['datetime_gmt_tz'] = traj_df['datetime_gmt'].dt.tz_localize('UTC')
traj_df['datetime_loc_tz'] = traj_df['datetime_gmt_tz'].dt.tz_convert(sample_loc_dt)
traj_df['datetime'] = traj_df['datetime_loc_tz']
traj_df['date'] = traj_df['datetime_loc_tz'].dt.date
# get unix timestamp
traj_df['unix_timestamp'] = traj_df['datetime'].dt.tz_convert('UTC').astype('int64') // 10**9  
# combine date and uid for trajectory id - one trajectory per user and day
traj_df['tid'] = traj_df['date'].astype(str).str.replace('-', '') + '_' + traj_df['uid'].astype(str)
# add point id to trajectory point
traj_df['point_id'] = traj_df['uid'].astype(str) + '_' + traj_df['unix_timestamp'].astype(str) 
#%% to gpd
traj_gdf = gpd.GeoDataFrame(traj_df, geometry=gpd.points_from_xy(traj_df['lng'], traj_df['lat']), crs='EPSG:4326')
traj_gdf['lng_4326'] = traj_gdf.geometry.x
traj_gdf['lat_4326'] = traj_gdf.geometry.y

#traj_gdf.dtypes
#%%
traj_df = pd.DataFrame()
del traj_df
gc.collect()

#%% START PROCESSING DATA
#%% check all required columns are present
pping.check_columns(traj_gdf)

#%% (0) CLIP DATA TO STURDY AREA
print(len(traj_gdf))
traj_gdf = pping.get_clip_studyarea(sample_loc, traj_gdf)
print(len(traj_gdf)) # 4,974,070 points less

#%%
#traj_gdf.to_parquet('D:/data/output/Geolife/clipped/preprocessing/geolife_raw_clipped.parquet')
traj_gdf = gpd.read_parquet('D:/data/output/Geolife/clipped/preprocessing/geolife_raw_clipped.parquet')
print(len(traj_gdf))

#%% (1) noise filter data and get rog because data is in skomb format already
%%time
reload(pping)
# input lat, lng columns must be in 4326
traj_gdf_nf = pping.get_nf_traj(traj_gdf)
# 10 minutes for UberMedia
# 13 minutes for Geolife
len(traj_gdf_nf)

#%% 
#ValueError: Duplicate column names found: ['elevation', 'datetime_gmt', 'uid', 'accuracy', 'lng_4326', 'lat_4326', 'datetime_gmt_tz', 'datetime_loc_tz', 'datetime', 'date', 'unix_timestamp', 'tid', 'point_id', 'geometry', 'lng_4326', 'lat_4326', 'rog_km']
traj_gdf_nf = traj_gdf_nf.loc[:, ~traj_gdf_nf.columns.duplicated()]
traj_gdf_nf.to_parquet('D:/data/output/Geolife/clipped/preprocessing/geolife_clipped_nf.parquet')

#%%
import gc
traj_gdf = pd.DataFrame()
del traj_gdf
gc.collect()
#%% (2) find active users
# must have a minimum number of points within a certain daily time range
# i.e., 12 points between 8 am and 8pm daily, for at least 14 days (~ 1 point per hour)
traj_gdf_nf_active = pping.get_active_users(traj_gdf_nf)
traj_gdf_nf = pd.DataFrame()
del traj_gdf_nf
gc.collect()

#%% (3) add more info to traj, i.e., total distance travelled by user, median sampling interval, MCP by user 

# ValueError: Latitude must be in the [-90; 90] range., try epsg 4326 instead
# same error message
# LOOK AT ROWS WITH VALUES OVER 90, AS LAT AND LNG COLLUMNS ARE CORRECT
traj_gdf_nf_active[traj_gdf_nf_active['lat_4326']>90] # only one row, must be an outlier - not after clipping
#%% check latitude values are within range
def validate_latitude(df):
    if not df[df['lat_4326']>90].empty:
        print('Latitude must be in the [-90; 90] range.')
        # dropping records with invalid latitude
        df_valid = df[df['lat_4326']<=90]
        print(f'number of invalid records: {len(df)-len(df_valid)}')
        return df_valid
    else:
        return df
traj_gdf_nf_active = validate_latitude(traj_gdf_nf_active)

#%% remove data from 2000
traj_gdf_nf_active['year'] = traj_gdf_nf_active['datetime'].dt.year
traj_gdf_nf_active = traj_gdf_nf_active[traj_gdf_nf_active['year']!=2000]

traj_gdf_nf_active.to_parquet('D:/data/output/Geolife/clipped/preprocessing/geolife_clipped_nf_active.parquet')

#%%
%%time
reload(pping)
traj_gdf_nf_active_desc = pping.get_traj_descstats(traj_gdf_nf_active, mcp_level, local_crs)
traj_gdf_nf_active_desc['t_l_m'] = traj_gdf_nf_active_desc['t_l_m'].fillna(0)

 
traj_gdf_nf_active = pd.DataFrame()
del traj_gdf_nf_active
gc.collect()

#%%
print(len(traj_gdf_nf_active_desc))
traj_gdf_nf_active_desc.to_parquet('D:/data/output/Geolife/clipped/preprocessing/geolife_clipped_nf_active_desc.parquet')


#%% (4) create a table with descriptive statistics on data sample
reload(pping)
pping.get_descstats_table(traj_gdf_nf_active_desc, sample_loc)

#%% GET STOP POINTS 
import gc
import pandas as pd
import geopandas as gpd
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import s_stopdetection as stpdt
from importlib import reload
reload(stpdt)

def process_user_file(file_path, opath):
    try:
        # read parquet file into a GeoDataFrame
        user_df = gpd.read_parquet(file_path)
        uid = user_df.uid.unique()[0]
        print(f'processing user {uid}')

        # get stops
        traj_stop_points, lng_stops_lines, traj_gdf_nf_active_desc_stps = stpdt.get_mpd_stop_points(df=user_df, stay_lenght_s=180, stay_diameter_m=65, n_threads=1, lng = 'lng_4326', lat='lat_4326')

        # write stops to parquet for each user
        output_dir_pts = f'{opath}/traj_stop_points'
        if not os.path.exists(output_dir_pts):
            os.makedirs(output_dir_pts)
        
        output_file = f'{output_dir_pts}/{uid}_traj_stop_points.parquet'
        print(f'Writing to {output_file}')
        traj_stop_points.to_parquet(output_file)

        # write stop lines to parquet for each user
        output_dir_lns = f'{opath}/lng_stops_lines'
        if not os.path.exists(output_dir_lns):
            os.makedirs(output_dir_lns)
        
        output_file = f'{output_dir_lns}/{uid}_lng_stops_lines.parquet'
        print(f'Writing to {output_file}')
        lng_stops_lines.to_parquet(output_file)

        # write final traj df to parquet for each user
        output_dir_traj = f'{opath}/traj_gdf_nf_active_desc_stps'
        if not os.path.exists(output_dir_traj):
            os.makedirs(output_dir_traj)
        
        output_file = f'{output_dir_traj}/{uid}_traj_gdf_nf_active_desc_stps.parquet'
        print(f'Writing to {output_file}')
        traj_gdf_nf_active_desc_stps.to_parquet(output_file)


        # save on memory
        traj_stop_points = pd.DataFrame()
        lng_stops_lines = pd.DataFrame()
        traj_gdf_nf_active_desc_stps = pd.DataFrame()
        gc.collect()

    except Exception as e:
        print(f'Error processing {file_path.name}: {e}')

def get_stops_multi(max_workers, traj_path='D:/data/output/Geolife/clipped/preprocessing/byUser', opath='D:/data/output/Geolife/clipped/preprocessing/stops_byUser/'):
    # Open trajectory folder path
    traj_path = Path(traj_path)

    # Prepare for concurrent file processing
    with ThreadPoolExecutor(max_workers=max_workers) as executor:  # You can adjust max_workers based on system capability
        # Iterate over files and submit tasks for concurrent processing
        futures = []
        for file_path in traj_path.iterdir():
            if file_path.is_file() and file_path.suffix == '.parquet':
                # Pass cloaking_range as part of the task arguments
                futures.append(executor.submit(process_user_file, file_path, opath))
        
        # Wait for all tasks to complete
        for future in futures:
            future.result()  # This will raise an exception if the task failed
#%% function reads file for each user in folder
max_workers = os.cpu_count()
print(max_workers)
get_stops_multi(max_workers, traj_path='D:/data/output/Geolife/clipped/preprocessing/byUser_sample', opath='D:/data/output/Geolife/clipped/preprocessing/stops_byUser/')
# other users processed on the other VMs

#%% read all parquet files into one
import geopandas as gpd
import glob

def get_parquet(input_folder):
    file_path = f'{input_folder}/*.parquet'
    parquet_files = glob.glob(file_path)
    df = pd.concat([gpd.read_parquet(file) for file in parquet_files], ignore_index=True)
    return(df)
#%%
import pandas as pd
traj_gdf_nf_active_desc_stps = get_parquet('D:/data/output/Geolife/clipped/preprocessing/stops/traj_gdf_nf_active_desc_stps')
lng_stops_lines = get_parquet('D:/data/output/Geolife/clipped/preprocessing/stops/lng_stops_lines')  

# add start and end times of stops to stop
stops_times = lng_stops_lines[['tid', 'start_t', 'end_t']].copy()
stops_times.rename(columns={'tid':'stop_id'}, inplace=True)
traj_gdf_nf_active_desc_stps = traj_gdf_nf_active_desc_stps.merge(stops_times, on= 'stop_id', how = 'left')
# get unix timestamp from start and end column
traj_gdf_nf_active_desc_stps['start_t_unix'] = traj_gdf_nf_active_desc_stps['start_t'].astype('int64') // 10**9
traj_gdf_nf_active_desc_stps['end_t_unix'] = traj_gdf_nf_active_desc_stps['end_t'].astype('int64') // 10**9
# look for missing columns for cloaking
# AttributeError: 'GeoDataFrame' object has no attribute 'n_pts_raw'
traj_gdf_nf_active_desc_stps['n_pts_raw'] = traj_gdf_nf_active_desc_stps.groupby('uid')['point_id'].transform(lambda x: x.nunique())
traj_gdf_nf_active_desc_stps.head()


#%% REMOVE TRAJECTORY POINST IN PROXIMITY TO HEALTH POIremove trajectory points in proximity to health poi
#%% load data
#%% data sample specific
mcp_level = 95
sample_loc = 'Beijing, China'
sample_loc_dt = 'Asia/Shanghai'
local_crs = 4549

bldng_fttprnt =  gpd.read_file('D:/data/POI/beijing-latest-free.shp/gis_osm_buildings_a_free_1.shp')
bldng_fttprnt.head() # crs 3426


#%%
import p_senpoi_time as senpoi

traj_gdf_nf_active_desc_stps_senpts_rmvd, senpts_rmvd_per = senpoi.get_pts_senpoi_rmvd(traj_gdf_nf_active_desc_stps, sample_loc, bldng_fttprnt, lng_stops_lines, expected_crs=local_crs)
print(f'percentage of trajectory points removed due to sensitive POIs: {senpts_rmvd_per}') 

traj_gdf_nf_active_desc_stps = pd.DataFrame()
bldng_fttprnt = pd.DataFrame()
lng_stops_lines = pd.DataFrame()
del traj_gdf_nf_active_desc_stps, bldng_fttprnt, lng_stops_lines
import gc
gc.collect() 

#%% export data
traj_gdf_nf_active_desc_stps_senpts_rmvd.to_parquet('D:/data/output/Geolife/clipped/preprocessing/traj/geolife_clipped_traj_gdf_nf_active_desc_stps_poirmvd.parquet')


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


#%%
traj_gdf_nf_active_desc_stps_senpts_rmvd.to_parquet('D:/data/output/Geolife/clipped/preprocessing/traj/geolife_clipped_preprocessed_rogrecalculated.parquet')


#%% CLUSTERING - cluster stop points, and ranking clusters for cloaking
%%time 
traj_stop_points = get_parquet('D:/data/output/Geolife/clipped/preprocessing/stops/traj_stop_points')  


import s_clustering as clst
reload(clst)
rank_clustered_stppts = clst.get_ranked_clusters(traj_stop_points, 0.06, 4)
traj_stop_points = pd.DataFrame()
del traj_stop_points
import gc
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
#%%
rank_clustered_stppts.to_parquet('D:/data/output/Geolife/clipped/preprocessing/traj/geolife_clipped_rank_clustered_stppts.parquet')


#%% add info on clustered stop points to df

#print('all stop points, including noise: ', traj_gdf_nf_active_desc_stps_senpts_rmvd_length_rog.stop_id.nunique())
#print('clustered stop points, i.e. no noise: ', len(l_rank_clustered_stppts))
traj_gdf_nf_active_desc_stps_senpts_rmvd['stop_id_clustered'] = np.where(traj_gdf_nf_active_desc_stps_senpts_rmvd['stop_id'].isin(l_rank_clustered_stppts), traj_gdf_nf_active_desc_stps_senpts_rmvd['stop_id'], np.nan)
traj_gdf_nf_active_desc_stps_senpts_rmvd.to_parquet('D:/data/output/Geolife/clipped/preprocessing/traj/geolife_clipped_preprocessed_sigloc.parquet')
#traj_gdf_nf_active_desc_stps_senpts_rmvd_length_rog = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_gdf_nf_active_desc_stps_senpts_rmvd_length_rog.parquet')
#traj_gdf_nf_active_desc_stps_senpts_rmvd_length_rog.head()

#%% user must have at least 1 significant location to stay in data sample
# ['stop_id_clustered'] = this is a stop that is signficant (no ranking information)
# add info on rank
stp_rank = rank_clustered_stppts[['stop_id', 'rank']].copy()
traj_gdf_nf_active_desc_stps_senpts_rmvd = pd.merge(traj_gdf_nf_active_desc_stps_senpts_rmvd, stp_rank, on='stop_id', how= 'left')
traj_gdf_nf_active_desc_stps_senpts_rmvd.head()
#%% significant location = any clustered stop point or rank unedr 10? any cluster = must be highest rank, even if it is the only cluster
# find users with no clusters
u_sigloc_n = traj_gdf_nf_active_desc_stps_senpts_rmvd.groupby(['uid'])['stop_id_clustered'].count().reset_index()
u_sigloc = u_sigloc_n[u_sigloc_n['stop_id_clustered'] != 0].uid.to_list()
# remove users with no significnat location
print(len(traj_gdf_nf_active_desc_stps_senpts_rmvd))
traj_gdf_nf_active_desc_stps_senpts_rmvd = traj_gdf_nf_active_desc_stps_senpts_rmvd[traj_gdf_nf_active_desc_stps_senpts_rmvd['uid'].isin(u_sigloc)]
print(len(traj_gdf_nf_active_desc_stps_senpts_rmvd))

#%% trajectories of length 0km must be removed
print(len(traj_gdf_nf_active_desc_stps_senpts_rmvd))
traj_gdf_nf_active_desc_stps_senpts_rmvd = traj_gdf_nf_active_desc_stps_senpts_rmvd[traj_gdf_nf_active_desc_stps_senpts_rmvd['t_l_m_poi_rmvd'] != 0]
print(len(traj_gdf_nf_active_desc_stps_senpts_rmvd))

#%%
traj_gdf_nf_active_desc_stps_senpts_rmvd.to_parquet('D:/data/output/Geolife/clipped/preprocessing/traj/geolife_clipped_preprocessed_final.parquet')

#%% splitting trajectories by user
grouped_users = traj_gdf_nf_active_desc_stps_senpts_rmvd.groupby('uid')
for uid, user in grouped_users:
    print('exporting user: ', uid)
    user.to_parquet(f'D:/data/output/Geolife/clipped/preprocessing/traj/traj_byUser/u{uid}_geolife_clipped_preprocessed_final.parquet')
#%% split over four files
import os
import shutil
import pandas as pd

# Set your folder path where the Parquet files are stored
folder_path = 'D:/data/output/Geolife/clipped/preprocessing/traj/traj_byUser'
output_folders = ['traj_byUser_A', 'traj_byUser_B', 'traj_byUser_C', 'traj_byUser_D']

# Create output subfolders
for subfolder in output_folders:
    os.makedirs(os.path.join(folder_path, subfolder), exist_ok=True)

# Get a list of all Parquet files with their sizes
parquet_files = []
for file in os.listdir(folder_path):
    if file.endswith('.parquet'):
        file_path = os.path.join(folder_path, file)
        file_size = os.path.getsize(file_path)
        parquet_files.append((file, file_size, file_path))

# Sort files by size (in descending order to balance the larger files first)
parquet_files.sort(key=lambda x: x[1], reverse=True)

# Distribute the files into 4 folders based on size balance
folder_sizes = [0, 0, 0, 0]  # Keep track of total size in each folder
file_to_folder = {}

for file, file_size, file_path in parquet_files:
    # Find the folder with the smallest total size
    min_folder_index = folder_sizes.index(min(folder_sizes))
    target_folder = output_folders[min_folder_index]
    
    # Move the file to the target folder
    new_file_path = os.path.join(folder_path, target_folder, file)
    shutil.move(file_path, new_file_path)
    
    # Update the size of the target folder
    folder_sizes[min_folder_index] += file_size
    file_to_folder[file] = target_folder

# Output the result
print(f"Files have been moved into the following folders based on size distribution:")
for file, folder in file_to_folder.items():
    print(f"{file} -> {folder}")







#################################################################################
#%% cloaking - multithreading
# see main_Geolife_14Feb_multi_200300_sig2.py