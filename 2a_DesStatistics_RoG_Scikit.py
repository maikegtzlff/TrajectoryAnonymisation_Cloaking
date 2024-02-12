#%% load libraries and data
import pandas as pd
import numpy as np
import geopandas as gpd
import shapely as shp
import matplotlib.pyplot as plt
import datetime

import skmob

from geopandas import GeoDataFrame, read_file
from shapely.geometry import Point, LineString, Polygon
from datetime import datetime, timedelta

import warnings
warnings.filterwarnings('ignore')


# set wd
os.chdir('H:/DataProcessing/MovementAnonymisation/')
#%% DESCRIPTIVE STATISTICS on noise filtered data
ftdf_df = pd.read_csv('Output_Cloaking_top100_alltime/A_1_8_03_top100_alltime_activeusers_ftdf_150kmh_noisefiltered.csv')
fgdf_4326 = gpd.GeoDataFrame(
    ftdf_df, geometry=gpd.points_from_xy(ftdf_df.longitude, ftdf_df.latitude), crs='EPSG:4326'
)
#preprocessing: create trajectories (TrajDaTaFrame in skmob)
ftdf_4326 = skmob.TrajDataFrame(fgdf_4326, latitude='latitude', longitude = 'longitude', datetime='datetime_akl_tz_dt', user_id='hashed_id', trajectory_id='trajectory_id', crs={'init':'epsg:4326'}) 
# datetime column error
ftdf_4326_datetime = ftdf_4326.copy()
ftdf_4326_datetime['datetime_gmt_'] = pd.to_datetime(ftdf_4326_datetime['unix_timestamp'], unit='s') 
ftdf_4326_datetime['datetime_gmt_tz_'] = ftdf_4326_datetime['datetime_gmt_'].dt.tz_localize('UTC')
ftdf_4326_datetime['datetime'] = ftdf_4326_datetime['datetime_gmt_tz_'].dt.tz_convert('Pacific/Auckland') # works, start and end time in local time

#%% get radius of gyration - skmob
from skmob.measures.individual import radius_of_gyration # computes radius of gyration for each user in km
rg_df = radius_of_gyration(ftdf)
rg_df.head()

#%% get median radius of gyration
print('median rog: ', round(rg_df.radius_of_gyration.median(),2)) # 40.2
print('min rog: ', round(rg_df.radius_of_gyration.min(),2)) # 5.8
print('max rog: ', round(rg_df.radius_of_gyration.max(),2)) # 245.51
print('stdv rog: ', round(rg_df.radius_of_gyration.std(),2)) # 57.85

#%% add radius of gyration to df
ftdf_rg = ftdf.merge(rg_df)
ftdf_rg.rename(columns={'radius_of_gyration':'radius_of_gyration_u_km'}, errors='raise', inplace=True)
print('difference in data points after merging', len(ftdf)-len(ftdf_rg), 'expected 0')
ftdf_rg.head()

#%%
print(ftdf_rg.uid.nunique())
print(ftdf_rg.tid.nunique())
print(len(ftdf_rg))
#%% save to csv
ftdf_rg.to_csv('Output_Cloaking_top100_alltime/A_1_8_03_top100_alltime_activeusers_ftdf_150kmh_noisefiltered_rg.csv', index=False)



#%% get other descriptive statitsics
#%% get data points per user
print('Unique users in sample: ', ftdf_rg.uid.nunique()) # 100 users after noise filtering points over 150kmh
print('data points: ', len(ftdf_rg)) # 634,845
ftdf_count = ftdf_rg.groupby(['uid'])['uid'].count().to_frame()

print('min data points per user', ftdf_count.uid.min()) # 13,651
print('median data points per user', ftdf_count.uid.median()) #137,763.0
print('max data points per user', ftdf_count.uid.max()) # 317,478

t_descr_pts = pd.DataFrame(np.array(  
                            [['min', ftdf_count.uid.min()], 
                            ['max', ftdf_count.uid.max()],
                            ['median', ftdf_count.uid.median()]]),
                columns=['traj_stats', 'data_points_u'])
t_descr_pts

#%% number of data points by user
ftdf_count.rename(columns={'uid': 'tpts_u'}, inplace=True)
ftdf_count.reset_index(inplace=True)

#%% number of data points by trajectory id
ftdf_count_t = ftdf_rg.groupby(['tid'])['tid'].count().to_frame()
print('Unique trajectories in sample: ', ftdf_count_t.tid.nunique()) # 1642
print('min data points per trajectory id', ftdf_count_t.tid.min()) #1
print('median data points per trajectory id', ftdf_count_t.tid.median()) #445
print('max data points per trajectory id', ftdf_count_t.tid.max())#6529

ftdf_count_t.rename(columns={'tid': 'tpts_t'}, inplace=True)
ftdf_count_t.reset_index(inplace=True)
ftdf_count_t

#%% add info on trajectory points by user to df
ftdf_rg_ptsu = ftdf_rg.merge(ftdf_count)

print(len(ftdf_rg))
print(len(ftdf_count))
print(len(ftdf_rg_ptsu))
print(len(ftdf_rg_ptsu) == len(ftdf_rg)) # expect True

ftdf_rg_ptsu


#%% add info on trajectory points by tid to df
ftdf_rg_pts = ftdf_rg_ptsu.merge(ftdf_count_t, left_on='tid', right_on='tid')

print(len(ftdf_rg_pts))
print(len(ftdf_count_t))
print(len(ftdf_rg_pts))
print(len(ftdf_rg_pts) == len(ftdf_rg)) # expect True, no data points lost

ftdf_rg_pts

#%%
print(ftdf_rg_pts.uid.nunique())
print(ftdf_rg_pts.tid.nunique())
print(len(ftdf_rg_pts))
#%% save to csv
ftdf_rg_pts.to_csv('Output_Cloaking_top100_alltime/A_1_8_03_top100_alltime_activeusers_ftdf_150kmh_noisefiltered_rg_npts.csv', index=False)






