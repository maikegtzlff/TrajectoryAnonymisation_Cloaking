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
df_tz_top100 = pd.read_csv('Output_291123/A_1_8_03_top100.csv')
df_tz_top100.head()
#%% add datetime
df_tz_top100['datetime_akl_tz_dt'] = pd.to_datetime(df_tz_top100['datetime_akl_tz']) 
print('currently no timezone assigned? ', df_tz_top100['datetime_akl_tz_dt'].dt.tz)
df_tz_top100['datetime_akl_tz_dt'] = df_tz_top100['datetime_akl_tz_dt'].dt.tz_convert('Pacific/Auckland')
print('currently no timezone assigned? ', df_tz_top100['datetime_akl_tz_dt'].dt.tz)
print(df_tz_top100.dtypes)
df_tz_top100.head(1)

#%%
gdf_4326 = gpd.GeoDataFrame(
    df_tz_top100, geometry=gpd.points_from_xy(df_tz_top100.longitude, df_tz_top100.latitude), crs='EPSG:4326'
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
# filter out all points with a speed (in km/h) from the previous point higher than 150 km/h - double the speed limit
ftdf = filtering.filter(tdf_4326, max_speed_kmh=150)
print(ftdf.parameters)

n_deleted_points = len(tdf_4326) - len(ftdf) # number of deleted points 
print('points deleted:', n_deleted_points) # 7,330 in epsg 2913 vs 145,736 in 4326 
print('points after noise filtering (max speed = 150 km/h) sample:', len(ftdf)) # 773,251 in epsg 2913 vs 634,845 in epsg 4326
print(ftdf.crs) # returns epsg 4326 even if input is in 2913

#%%
print(ftdf.uid.nunique())
print(ftdf.tid.nunique())

len(ftdf)

#%% 
ftdf.to_csv('Output_291123/A_1_8_03_top100_ftdf_150kmh_noisefiltered.csv', index=False)