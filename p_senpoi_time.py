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
stops_lines = gpd.read_parquet(f'E:/data/output/top100users_alltime_maike_test_all/preprocessing/lng_stops_lines.parquet')

# trajectory with long stops marked
traj_gdf_nf_active_desc_stps = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_gdf_nf_active_desc_stps.parquet') 

#%% function to get stops at sensitive locations
import p_poi as ppoi
import p_preprocessing as pping

reload(ppoi)

def get_sen_stops(sample_loc, bldng_fttprnt, stops_lines, expected_crs=3857, health_tags = {'amenity': ['baby_hatch', 'clinic', 'doctors', 'hospital', 'social_facility']}):
    # get buffers of health care POI
    health_poi = ppoi.get_poi_poly(sample_loc, bldng_fttprnt, expected_crs=expected_crs, health_tags= health_tags)

    # get stops intersecting with sensitive POIS
    health_poi = pping.get_crs_projected(health_poi, expected_crs)
    stops_lines = pping.get_crs_projected(stops_lines, expected_crs)

    stops_health_poi = gpd.sjoin(stops_lines, health_poi, how='inner', predicate='intersects')

    # only interested in stop_id
    stops_health_poi_id = stops_health_poi.tid.unique().tolist()

    return stops_health_poi_id



#%% helper function
def check_between_timestamps(row, timestamp_list):
    for i in range(0, len(timestamp_list) - 1, 2): 
        if timestamp_list[i] <= row['unix_timestamp'] <= timestamp_list[i + 1]:
            return True
    return False

#%% function identifying (and removing) trajectory points in proximity to sensitive POIs
def get_pts_senpoi_rmvd(traj: gpd.GeoDataFrame, sample_loc, bldng_fttprnt, stops_lines, expected_crs=3857, t_buffer_min = 5, health_tags = {'amenity': ['baby_hatch', 'clinic', 'doctors', 'hospital', 'social_facility']}):
    # check data input
    if t_buffer_min > 60:
        raise ValueError(f't_buffer_min value of {t_buffer_min} is over 60. Time threshold should be provided in minutes, not seconds.')

   
    # get id of sensitive stops
    stops_health_poi_id = get_sen_stops(sample_loc=sample_loc, bldng_fttprnt=bldng_fttprnt, stops_lines=stops_lines, expected_crs=expected_crs, health_tags=health_tags)
    # mark stops at sensitive pois
    traj['stop_sensitive_poi'] = np.where(traj['stop_id'].isin(stops_health_poi_id), True, False)
    # nan if no stop 
    traj['stop_sensitive_poi'] = np.where(traj['stop_id'].isna(), np.nan, traj['stop_sensitive_poi'])


    # flag first and last trajectory point at a stop
    traj['stop_start_end'] = np.nan
    traj.loc[(traj['stop_sensitive_poi'] == True) & ~traj['stop_id'].duplicated(keep='first'), 'stop_start_end'] = 'start'
    traj.loc[(traj['stop_sensitive_poi'] == True) & ~traj['stop_id'].duplicated(keep='last'), 'stop_start_end'] = 'end'
    # add 5 minutes to the start and end of a stop
    t_buffer_sec = t_buffer_min * 60
    traj[f'stop_start_end_{t_buffer_min}_min'] = np.where((traj['stop_sensitive_poi'] == True) & (traj['stop_start_end'].notna()),
        np.where(
            traj['stop_start_end'] == 'start', 
            traj['unix_timestamp'] - t_buffer_sec,  # get unix timestamp before start
            np.where(
                traj['stop_start_end'] == 'end',
                traj['unix_timestamp'] + t_buffer_sec,  # get unix timestamp after end
                np.nan  
            )
        ),
        np.nan  
    )

    # flag trajectory points as sensitive if their timestamps falls within the buffer
    tid_grouped = traj.groupby('tid')
    t_sen_flagged = []
    pts_sen = []

    for t, tid_df in tid_grouped:
        tmstmp_l = tid_df[f'stop_start_end_{t_buffer_min}_min'].dropna().unique().tolist()
        # tmstmp_l must always be an even number
        if len(tmstmp_l) % 2 != 0:
            raise ValueError('buffered timestamp of either start or stop is missing')
        
        # check if 'unix_timestamp' falls between consecutive pairs of start/end timestamps
        tid_df['timestamp_in_range'] = tid_df.apply(lambda row: check_between_timestamps(row, tmstmp_l), axis=1)

        # info on how many trajectory points will be removed because they fall within threshold to stop at sensitive POI
        sen_points = tid_df.groupby(['timestamp_in_range']).size().reset_index()
        sen_points['tid'] = t
        t_sen_flagged.append(sen_points)

        # remove sensitive trajectory points (i.e., True - within time range) from df
        tid_df = tid_df[tid_df['timestamp_in_range']==False]
        #t_sen_removed.append(tid_df)
        # only store point_id to save memory
        pntid_sen = tid_df.point_id.unique().tolist()
        pts_sen.extend(pntid_sen)
        

    # get percantage of points to be removed
    t_sen_flagged_df = pd.concat(t_sen_flagged)
    per_pts_rmvd = round((t_sen_flagged_df.groupby('timestamp_in_range')[0].sum() / t_sen_flagged_df[0].sum()) * 100, 2)
       
    # remove trajectory points that are sensitive
    traj_senpts_rmvd = traj[traj['point_id'].isin(pts_sen)]


    return traj_senpts_rmvd, per_pts_rmvd
    

     
#%% apply function to protect trajectory points within proximity (time wise) to sensitive POI
%%time
traj_gdf_nf_active_desc_stps_senpts_rmvd, senpts_rmvd_per = get_pts_senpoi_rmvd(traj_gdf_nf_active_desc_stps, sample_loc, bldng_fttprnt, stops_lines, expected_crs=local_crs)
print(senpts_rmvd_per) # True --> percentage of points removed because they are in proximity to a sensitive POI
print(len(traj_gdf_nf_active_desc_stps_senpts_rmvd))
