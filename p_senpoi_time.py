#%% import libraries 
import os 
import geopandas as gpd
import pandas as pd
import numpy as np

import p_poi as ppoi
import p_preprocessing as pping

#%% function to get stops at sensitive locations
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
    #traj['stop_start_end'] = np.nan
    #traj.loc[(traj['stop_sensitive_poi'] == True) & ~traj['stop_id'].duplicated(keep='first'), 'stop_start_end'] = 'start'
    #traj.loc[(traj['stop_sensitive_poi'] == True) & ~traj['stop_id'].duplicated(keep='last'), 'stop_start_end'] = 'end'
    
    # add 5 minutes to the start and end of a stop
    t_buffer_sec = t_buffer_min * 60
    traj[f'stop_start_{t_buffer_min}_min'] = traj['start_t_unix'] - t_buffer_sec
    traj[f'stop_start_{t_buffer_min}_min'] = traj['start_t_unix'] + t_buffer_sec

    # flag trajectory points as sensitive if their timestamps falls within the buffer
    traj['timestamp_in_range'] = (traj['unix_timestamp'] >= traj['start_t_unix']) & (traj['unix_timestamp'] <= traj['end_t_unix'])
    # percentage of points to be removed
    per_pts_rmvd = round(traj['timestamp_in_range'].mean() * 100, 2)
    # remove sensitive trajectory points
    traj = traj[traj['timestamp_in_range'] == False]

    return traj, per_pts_rmvd
    

     
