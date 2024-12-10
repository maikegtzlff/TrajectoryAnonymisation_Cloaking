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

from importlib import reload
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

#%% load data
bldng_fttprnt =  gpd.read_parquet(f'E:/data/output/top100users_alltime_maike_test_all/preprocessing/gdf_buildings_akl.parquet')

#%% get buffers of health care POI
%%time
import p_poi as ppoi
reload(ppoi)
health_poi = ppoi.get_poi_poly(sample_loc, bldng_fttprnt, expected_crs=local_crs)
health_poi.columns



#%% test: look at two random users
stops_lines = gpd.read_parquet(f'E:/data/output/top100users_alltime_maike_test_all/preprocessing/lng_stops_lines.parquet')
stops_lines.head()

#%%
def get_uid(value):
    parts = value.split('_')
    return parts[1] if len(parts) > 1 else None

stops_lines['uid'] = stops_lines['tid'].apply(get_uid)
#%%
random_u = stops_lines['uid'].sample(n=2).values
stops_lines_u = stops_lines[stops_lines['uid'].isin(random_u)]
stops_lines_u




#%% get stops intersecting with sensitive POIS
%%time
import p_preprocessing as pping
health_poi = pping.get_crs_projected(health_poi, local_crs)
stops_lines_u = pping.get_crs_projected(stops_lines_u, local_crs)


stops_health_poi = gpd.sjoin(stops_lines_u, health_poi, how='inner', predicate='intersects')

#m = health_poi.explore(tiles='CartoDB Positron')
#stops_health_poi.explore(m=m, color='red')


# only interested in stop_id
stops_health_poi_id = stops_health_poi.tid.unique().tolist()



#%%
# trajectory with long stops marked
traj_gdf_nf_active_desc_stps = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_gdf_nf_active_desc_stps.parquet') 
# look at same two users
traj_gdf_nf_active_desc_stps_u = traj_gdf_nf_active_desc_stps[traj_gdf_nf_active_desc_stps['uid'].isin(random_u)]
del traj_gdf_nf_active_desc_stps
traj_gdf_nf_active_desc_stps_u.head()



#%% mark stops at sensitive pois
traj_gdf_nf_active_desc_stps_u['stop_sensitive_poi'] = np.where(traj_gdf_nf_active_desc_stps_u['stop_id'].isin(stops_health_poi_id), True, False)

# nan if no stop 
traj_gdf_nf_active_desc_stps_u['stop_sensitive_poi'] = np.where(
    traj_gdf_nf_active_desc_stps_u['stop_id'].isna(),
    np.nan,
    traj_gdf_nf_active_desc_stps_u['stop_sensitive_poi']
)


print(traj_gdf_nf_active_desc_stps_u['stop_sensitive_poi'].unique())
traj_gdf_nf_active_desc_stps_u.head()



#%%
traj_gdf_nf_active_desc_stps_u.columns # stop_id but no start and end time of stop

#%% mark first and last trajectory point at a stop
# mark trajectory points at stops as nan
traj_gdf_nf_active_desc_stps_u['stop_start_end'] = np.nan

# flag first and last trajectory point at a stop
traj_gdf_nf_active_desc_stps_u.loc[
    (traj_gdf_nf_active_desc_stps_u['stop_sensitive_poi'] == True) & 
    ~traj_gdf_nf_active_desc_stps_u['stop_id'].duplicated(keep='first'),
    'stop_start_end'] = 'start'
traj_gdf_nf_active_desc_stps_u.loc[
    (traj_gdf_nf_active_desc_stps_u['stop_sensitive_poi'] == True) & 
    ~traj_gdf_nf_active_desc_stps_u['stop_id'].duplicated(keep='last'),
    'stop_start_end'] = 'end'

traj_gdf_nf_active_desc_stps_u.head()



#%% add 5 minutes to the start and end of a stop

t_buffer_min = 5
t_buffer_sec = t_buffer_min * 60



traj_gdf_nf_active_desc_stps_u[f'stop_start_end_{t_buffer_min}_min'] = np.where(
    (traj_gdf_nf_active_desc_stps_u['stop_sensitive_poi'] == True) & 
    (traj_gdf_nf_active_desc_stps_u['stop_start_end'].notna()),
    np.where(
        traj_gdf_nf_active_desc_stps_u['stop_start_end'] == 'start', 
        traj_gdf_nf_active_desc_stps_u['unix_timestamp'] - t_buffer_sec,  # get unix timestamp before start
        np.where(
            traj_gdf_nf_active_desc_stps_u['stop_start_end'] == 'end',
            traj_gdf_nf_active_desc_stps_u['unix_timestamp'] + t_buffer_sec,  # get unix timestamp after end
            np.nan  
        )
    ),
    np.nan  
)



#%% get trajectory points between the buffered start and end time of a stop
# flag trajectory points as sensitive if their timestamps falls within the buffer
tid_grouped = traj_gdf_nf_active_desc_stps_u.groupby('tid')
t_sen_flagged = []

def check_between_timestamps(row, timestamp_list):
    for i in range(0, len(timestamp_list) - 1, 2):  # Iterate over consecutive pairs
        if timestamp_list[i] <= row['unix_timestamp'] <= timestamp_list[i + 1]:
            return True
    return False

for t, tid_df in tid_grouped:
    print(t)
    tmstmp_l = tid_df.stop_start_end_5_min.dropna().unique().tolist()
    print(tmstmp_l) # must always be an even number
    if len(tmstmp_l) % 2 != 0:
        raise ValueError('buffered timestamp of either start or stop is missing')
    

    # Apply the function to check if 'unix_timestamp' falls between consecutive pairs
    tid_df['timestamp_in_range'] = tid_df.apply(lambda row: check_between_timestamps(row, tmstmp_l), axis=1)
    print(tid_df['timestamp_in_range'].unique())
    t_sen_flagged.append(tid_df)

    print('')

