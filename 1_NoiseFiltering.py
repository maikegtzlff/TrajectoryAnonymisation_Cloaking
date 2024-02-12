#%% load libraries and data
import pandas as pd
import numpy as np
import geopandas as gpd
import shapely as shp
import matplotlib.pyplot as plt
import datetime

#import movingpandas as mpd
#mpd.show_versions()

import skmob

from geopandas import GeoDataFrame, read_file
from shapely.geometry import Point, LineString, Polygon
from datetime import datetime, timedelta

import warnings
warnings.filterwarnings('ignore')


# set wd
os.chdir('H:/DataProcessing/MovementAnonymisation/')

#%% read data
df_activeusers = pd.read_csv('Output_Cloaking_top100_alltime/A_1_8_03_top100_alltime_activeusers.csv')
df_activeusers.head()

#%% add datetime
#%% datetime from unix timestamp
# ValueError: Tz-aware datetime.datetime cannot be converted to datetime64 unless utc=True

#df_activeusers['datetime_gmt'] = pd.to_datetime(df_activeusers['unix_timestamp'], unit='s') 
#print('currently no timezone assigned: ', df_activeusers['datetime_gmt'].dt.tz is None, 'expect True')
#df_activeusers['datetime_gmt_tz'] = df_activeusers['datetime_gmt'].dt.tz_localize('UTC')
#df_activeusers['datetime_akl_tz'] = df_activeusers['datetime_gmt_tz'].dt.tz_convert('Pacific/Auckland') # works, start and end time in local time
#print('currently no timezone assigned? ', df_activeusers['datetime_akl_tz'].dt.tz is None, 'expect False')
#print('which timezone assigned? ', df_activeusers['datetime_akl_tz'].dt.tz)
#print(df_activeusers.dtypes)
#df_activeusers.head()

#%%
gdf_4326 = gpd.GeoDataFrame(
    df_activeusers, geometry=gpd.points_from_xy(df_activeusers.longitude, df_activeusers.latitude), crs='EPSG:4326'
)

#gdf_2193 = gdf_4326.to_crs(2193)
#gdf_2193['lng_2193'] = gdf_2193.geometry.x
#gdf_2193['lat_2193'] = gdf_2193.geometry.y
#print(gdf_2193.crs)
#print(gdf_2193.geometry)
#gdf_2193.head()

#%% preprocessing: create trajectories (TrajDaTaFrame in skmob)
tdf_4326 = skmob.TrajDataFrame(gdf_4326, latitude='latitude', longitude = 'longitude', datetime='datetime_akl_tz_dt', user_id='hashed_id', trajectory_id='trajectory_id', crs={'init':'epsg:4326'}) 

print(tdf_4326.crs)
print(tdf_4326.geometry)
tdf_4326.head()

#%% NOISE FILTERING in skmob
from skmob.preprocessing import filtering

#AttributeError: The TrajDataFrame does not contain the column 'datetime.'
tdf_4326_datetime = tdf_4326.copy()
tdf_4326_datetime['datetime_gmt_'] = pd.to_datetime(tdf_4326_datetime['unix_timestamp'], unit='s') 
tdf_4326_datetime['datetime_gmt_tz_'] = tdf_4326_datetime['datetime_gmt_'].dt.tz_localize('UTC')
tdf_4326_datetime['datetime'] = tdf_4326_datetime['datetime_gmt_tz_'].dt.tz_convert('Pacific/Auckland') # works, start and end time in local time

# filter out all points with a speed (in km/h) from the previous point higher than 150 km/h - double the speed limit
ftdf = filtering.filter(tdf_4326_datetime, max_speed_kmh=150)
print(ftdf.parameters)


#%%
n_deleted_points = len(tdf_4326) - len(ftdf) # number of deleted points 
print('points deleted:', n_deleted_points) # 854,083
print('points after noise filtering (max speed = 150 km/h) sample:', len(ftdf)) # 4,169,478
print(ftdf.crs) # 4326

#%%
print(ftdf.uid.nunique()) # 27
print(ftdf.tid.nunique()) #7297

len(ftdf) # 4169478

#%% 
ftdf.to_csv('Output_Cloaking_top100_alltime/A_1_8_03_top100_alltime_activeusers_ftdf_150kmh_noisefiltered.csv', index=False)