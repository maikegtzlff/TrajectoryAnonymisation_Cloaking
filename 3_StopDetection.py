#%%
#%% load libraries and data
import pandas as pd
import numpy as np
import geopandas as gpd
import shapely as shp
import matplotlib.pyplot as plt
import folium
import datetime

import movingpandas as mpd
#import skmob

from geopandas import GeoDataFrame, read_file
from shapely.geometry import Point, LineString, Polygon
from datetime import datetime, timedelta

import warnings
warnings.filterwarnings('ignore')

mpd.show_versions()

# set wd
os.chdir('H:/DataProcessing/MovementAnonymisation/')

#%%# load data
df = pd.read_csv('Output_280723/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg.csv')
# add datetime
df['datetime_gmt'] = pd.to_datetime(df['unix_timestamp'], unit='s') 
print('currently no timezone assigned: ', df['datetime_gmt'].dt.tz is None, 'expect True')
df['datetime_gmt_tz'] = df['datetime_gmt'].dt.tz_localize('UTC')
df['datetime_akl_tz'] = df['datetime_gmt_tz'].dt.tz_convert('Pacific/Auckland') # works, start and end time in local time
print('currently no timezone assigned? ', df['datetime_akl_tz'].dt.tz is None, 'expect False')
print(df.dtypes)
df.drop(columns='datetime_AKL', inplace= True)
df.head()


#%%  trajectory in movingpandas
traj_collection = mpd.TrajectoryCollection(df, 'tid', t='datetime_akl_tz', x='lng', y='lat', crs='epsg:4326')
print(traj_collection)


#%% 1. STOP EVENTS DETECTION 
# does not work if skmob is installed in the same environment (Geopy.point - Value Error: Latitude must be in the [-90;90] range)

stay_lenght_s = 180 # Brauer et al. (2023)
stay_diameter_m = 65 # Lucchini et al. (2021)

detector = mpd.TrajectoryStopDetector(traj_collection)
#%%
stop_segments= detector.get_stop_segments(min_duration=timedelta(seconds=stay_lenght_s), max_diameter=stay_diameter_m)
len(stop_segments) # trajectory collection with 9320 trajectories

#%% stop point detection
stop_points = detector.get_stop_points(min_duration=timedelta(seconds=stay_lenght_s), max_diameter=stay_diameter_m)
stop_points # 9,320 stop points (gdf)
#%% getting stop time 
stop_time_ranges = detector.get_stop_time_ranges(min_duration=timedelta(seconds=stay_lenght_s), max_diameter=stay_diameter_m)
print(type(stop_time_ranges)) # list
# looking at stop time ranges
for x in stop_time_ranges:
    print(x)
stop_time_ranges_df = pd.DataFrame(stop_time_ranges)
stop_time_ranges_df




#%%
#%% join stop points information to stay segments
# stop_points - gdf
# stop_segments - trajectory collection
# trajectory collection to gdf
stop_segments_gdf = stop_segments.to_point_gdf()
# check crs
print(stop_segments_gdf.crs)
print(stop_segments_gdf.head(1)) # geometry column but no lat long column
stop_segments_gdf['lon'] = stop_segments_gdf['geometry'].x
stop_segments_gdf['lat'] = stop_segments_gdf['geometry'].y

stop_segments_gdf.reset_index(inplace=True)
stop_segments_gdf['datetime_akl_tz_str'] = stop_segments_gdf['datetime_akl_tz'].astype(str) # to join
stop_segments_gdf.head()

#%%
stop_points.head()

#%%
print('number of stops', len(stop_points)) # 9,320
print('number of stay points', len(stop_segments_gdf)) # 232,127

stop_points['start_time_str'] = stop_points['start_time'].astype(str) # to join
stop_points.reset_index(inplace=True) # to keep stop_id after join

#%%
# join stop points to stop segments
stop_segments_stops = pd.merge(stop_segments_gdf, stop_points,  how='left', left_on=['tid','datetime_akl_tz_str'], right_on = ['traj_id','start_time_str'])
print('number of points', len(stop_segments_stops)) 
print('difference in number of stay points: ', len(stop_segments_stops) - len(stop_segments_gdf), '(expected 0)')
stop_segments_stops.head()

#%%
stop_segments_stops.drop(columns=['traj_id', 'start_time_str', 'datetime_akl_tz_str'], inplace=True)
stop_segments_stops.rename(columns={'geometry_x': 'geom_staypoint', 'geometry_y': 'geom_stop_median_loc', 'start_time': 'stop_start', 'end_time': 'stop_end', 'duration_s': 'stop_duration_s'}, inplace=True)
stop_segments_stops.head()


#%%
stop_segments_stops.to_csv('Output_280723/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg_stops.csv', index=False)  
#%%
import pandas as pd
os.chdir('H:/DataProcessing/MovementAnonymisation/')
stop_segments_stops = pd.read_csv('Output_280723/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg_stops.csv')


#%% fill NaN of stop id related columns - depends on environment, does not work in movingpandas specific environment (NotImplementedError: fillna with a method is not yet supported)
stop_segments_stops.fillna(method='ffill', inplace=True)
stop_segments_stops