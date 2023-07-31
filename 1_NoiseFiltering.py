#%% load libraries and data
import pandas as pd
import numpy as np
import geopandas as gpd
import shapely as shp
import matplotlib.pyplot as plt
import folium
import datetime

import movingpandas as mpd
import skmob

from geopandas import GeoDataFrame, read_file
from shapely.geometry import Point, LineString, Polygon
from datetime import datetime, timedelta

import warnings
warnings.filterwarnings('ignore')

mpd.show_versions()

# set wd
os.chdir('H:/DataProcessing/MovementAnonymisation/')

#%% read data
df_tz_top100 = pd.read_csv('Output_280723/A_1_8_03_top100.csv')
df_tz_top100.head()
#%%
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
ftdf.to_csv('Output_280723/A_1_8_03_top100_ftdf_150kmh_noisefiltered.csv', index=False)



#%% DESCRIPTIVE STATISTICS
#%% get data points per user
print('Unique users in sample: ', ftdf.uid.nunique()) # 100 users after noise filtering points over 150kmh
print('data points: ', len(ftdf)) # 634,845
ftdf_count = ftdf.groupby(['uid'])['uid'].count().to_frame()

print('min data points per user', ftdf_count.uid.min())
print('median data points per user', ftdf_count.uid.median())
print('max data points per user', ftdf_count.uid.max())

t_descr_pts = pd.DataFrame(np.array(  
                            [['min', ftdf_count.uid.min()], 
                            ['max', ftdf_count.uid.max()],
                            ['median', ftdf_count.uid.median()]]),
                columns=['traj_stats', 'data_points_u'])
t_descr_pts

#%% get radius of gyration
from skmob.measures.individual import radius_of_gyration # computes radius of gyration for each user in km
rg_df = radius_of_gyration(ftdf)
rg_df.head()
#%% get min, max, median raidus of gyration
t_descr_rg = pd.DataFrame(np.array(  
                            [['min', round(rg_df.radius_of_gyration.min(), 1)], 
                            ['max', round(rg_df.radius_of_gyration.max(), 1)],
                            ['median', round(rg_df.radius_of_gyration.median(), 1)]]),
                columns=['traj_stats', 'radius_of_gyration_km'])
t_desc = t_descr_pts.merge(t_descr_rg)
t_desc


#%% add radius of gyration to df
ftdf_rg = ftdf.merge(rg_df)
ftdf_rg.rename(columns={'radius_of_gyration':'radius_of_gyration_u_km'}, errors='raise', inplace=True)
print('difference in data points after merging', len(ftdf)-len(ftdf_rg), 'expected 0')
ftdf_rg.head()

#%% save to csv
ftdf_rg.to_csv('Output_280723/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg.csv', index=False)
t_desc.to_csv('Output_280723/A_1_8_03_descstats.csv', index=False)


