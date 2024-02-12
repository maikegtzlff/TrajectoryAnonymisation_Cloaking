#%% stop detection - movingpandas
#%% load libraries and data
import movingpandas as mpd
mpd.show_versions()

import pandas as pd
import geopandas as gpd
import numpy as np
from datetime import datetime, timedelta

# set wd
os.chdir('H:/DataProcessing/MovementAnonymisation/')

#%% read data
ftdf_df = pd.read_csv('Output_Cloaking_top100_alltime/A_1_8_03_top100_alltime_activeusers_ftdf_150kmh_noisefiltered.csv')
print(ftdf_df.tid.nunique()) # 7,297
print(len(ftdf_df))
#%% AttributeError: 'Index' object has no attribute 'tzinfo'
# datetime from unix timestamp
df = ftdf_df.copy()
df['datetime_gmt'] = pd.to_datetime(df['unix_timestamp'], unit='s') 
print('currently no timezone assigned: ', df['datetime_gmt'].dt.tz is None, 'expect True')
df['datetime_gmt_tz'] = df['datetime_gmt'].dt.tz_localize('UTC')
df['datetime_akl_tz'] = df['datetime_gmt_tz'].dt.tz_convert('Pacific/Auckland') # works, start and end time in local time
print('currently no timezone assigned? ', df['datetime_akl_tz'].dt.tz is None, 'expect False')
print(df.dtypes)
df.head()
#%% data into movingpandas format
traj_collection = mpd.TrajectoryCollection(df, 'tid', t='datetime_akl_tz', x='lng', y='lat')
# TimeZoneWarning: Time zone information dropped from trajectory. All dates and times will use local time. This is applied by doing df.tz_localize(None). To use UTC or a different time zone, convert and drop time zone information prior to trajectory creation.
# crs='epsg:4326' default
#%%
print('number of trajectroy ids the same? ', ftdf_df.tid.nunique() == len(traj_collection))
print('input number of trajectory ids: ', ftdf_df.tid.nunique())
print('number of tids lost: ', ftdf_df.tid.nunique() - len(traj_collection)) # 9 trajectory ids
traj_collection # TrajectoryCollection with 7,288  trajectories

#%% 1. STOP EVENTS DETECTION 
# does not work if skmob is installed in the same environment (Geopy.point - Value Error: Latitude must be in the [-90;90] range)

stay_lenght_s = 180 # Brauer et al. (2023)
stay_diameter_m = 65 # Lucchini et al. (2021)

# detector = mpd.TrajectoryStopDetector(traj_collection)
# default: n_threads = 1, but 4 should be faster
detector = mpd.TrajectoryStopDetector(traj_collection, n_threads=4)

#%% interested in all trajectory points that belong to a stop. not interested in creating a point that represents this stop (get_stop_points function)
stop_segments= detector.get_stop_segments(min_duration=timedelta(seconds=stay_lenght_s), max_diameter=stay_diameter_m)
len(stop_segments) # trajectory collection with 68,235trajectories



#%% stop point detection
#stop_points = detector.get_stop_points(min_duration=timedelta(seconds=stay_lenght_s), max_diameter=stay_diameter_m)
#stop_points # 68235 stop points (gdf)
#%% save stop points to csv
#stop_points.to_csv('Output_Cloaking_top100_alltime/stops/A_1_8_03_top100_ftdf_150kmh_noisefiltered_stoppoints.csv', index=False)
print('number of stops', stop_segments.tid.nunique()) # 68235 - id groups/ identifies stop segments based on stop start time
print(stop_segments.tid.nunique() == len(stop_points), 'expected True') 
print('number of stay points', len(stop_segments)) # 1719003
print('total number of trajectory points in sample', len(ftdf_df)) # 4,169,478



#%% trajectory collection to gdf
stop_segments_gdf = stop_segments.to_point_gdf()
# check crs
print(stop_segments_gdf.crs)
print(stop_segments_gdf.head(1)) # geometry column but no lat long column
stop_segments_gdf['lon'] = stop_segments_gdf['geometry'].x
stop_segments_gdf['lat'] = stop_segments_gdf['geometry'].y

stop_segments_gdf.reset_index(inplace=True)
stop_segments_gdf.head()



#%% re-create original tid (without stop information, stop information stored in stop_segment_id) 
stop_segments_gdf.rename(columns={'tid':'stop_segment_id'}, inplace=True)
# strip last 20 characters from tid
stop_segments_gdf['tid'] = stop_segments_gdf['stop_segment_id'].str[:-20]
stop_segments_gdf.head()

#%% visualise stop segments by stops
#import folium
#stop_segments_gdf.explore('stop_segment_id', cmap='viridis', name='stop segments')

#%% calculate stop duration based on timestamp
stop_segments_gdf_duration = stop_segments_gdf.groupby('tid').agg({'unix_timestamp': ['min', 'max']}).reset_index()
# remove multiindex
stop_segments_gdf_duration.columns = stop_segments_gdf_duration.columns.droplevel(0)
stop_segments_gdf_duration.rename(columns = {'':'stop_segment_id', 'min':'start_time_unix', 'max':'end_time_unix'}, inplace = True)
# calculate stop duration
stop_segments_gdf_duration['stop_duration_s'] = stop_segments_gdf_duration['end_time_unix']-stop_segments_gdf_duration['start_time_unix']
# add start and end time in datetime NZ
stop_segments_gdf_duration['s_datetime_gmt'] = pd.to_datetime(stop_segments_gdf_duration['start_time_unix'], unit='s') 
stop_segments_gdf_duration['e_datetime_gmt'] = pd.to_datetime(stop_segments_gdf_duration['end_time_unix'], unit='s') 
print('currently no timezone assigned: ', stop_segments_gdf_duration['s_datetime_gmt'].dt.tz is None, 'expect True')
print('currently no timezone assigned: ', stop_segments_gdf_duration['e_datetime_gmt'].dt.tz is None, 'expect True')
stop_segments_gdf_duration['s_datetime_gmt_tz'] = stop_segments_gdf_duration['s_datetime_gmt'].dt.tz_localize('UTC')
stop_segments_gdf_duration['start_time'] = stop_segments_gdf_duration['s_datetime_gmt_tz'].dt.tz_convert('Pacific/Auckland') 
stop_segments_gdf_duration['e_datetime_gmt_tz'] = stop_segments_gdf_duration['e_datetime_gmt'].dt.tz_localize('UTC')
stop_segments_gdf_duration['end_time'] = stop_segments_gdf_duration['e_datetime_gmt_tz'].dt.tz_convert('Pacific/Auckland') 
print('currently no timezone assigned? ', stop_segments_gdf_duration['start_time'].dt.tz is None, 'expect False')
print('currently no timezone assigned? ', stop_segments_gdf_duration['end_time'].dt.tz is None, 'expect False')
stop_segments_gdf_duration.drop(columns=['s_datetime_gmt', 'e_datetime_gmt', 's_datetime_gmt_tz', 'e_datetime_gmt_tz'], inplace=True)
print(stop_segments_gdf_duration.dtypes)

stop_segments_gdf_duration

#%% add stop duration to all stop segments
stop_segments_duration = stop_segments_gdf.merge(stop_segments_gdf_duration, left_on='tid', right_on='stop_segment_id')
print(len(stop_segments_duration) == len(stop_segments_gdf))
stop_segments_duration


#%% save to csv
stop_segments_duration.to_csv('Output_Cloaking_top100_alltime/stops/A_1_8_03_top100_ftdf_150kmh_noisefiltered_stop_segments_inclDuration.csv', index=False)

