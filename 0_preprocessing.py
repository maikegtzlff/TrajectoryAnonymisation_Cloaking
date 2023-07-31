#%% load libraries and data
import pandas as pd
import numpy as np
import geopandas as gpd
import movingpandas as mpd
import shapely as shp
import matplotlib.pyplot as plt
import folium
import datetime

from geopandas import GeoDataFrame, read_file
from shapely.geometry import Point, LineString, Polygon
from datetime import datetime, timedelta

import warnings
warnings.filterwarnings('ignore')

mpd.show_versions()

# set wd
os.chdir('H:/DataProcessing/MovementAnonymisation/')

# load data
df = pd.read_csv('raw_data/pre-lockdown/A_1_8_03.csv')

#%%
print('number of raw trajectory points: ', len(df)) # 36,234,702
print('number of users: ', df.hashed_id.nunique()) # 181,867
df.head()

#%% datetime from unix timestamp
df['datetime_gmt'] = pd.to_datetime(df['unix_timestamp'], unit='s') 
print('currently no timezone assigned: ', df['datetime_gmt'].dt.tz is None, 'expect True')
df['datetime_gmt_tz'] = df['datetime_gmt'].dt.tz_localize('UTC')
df['datetime_akl_tz'] = df['datetime_gmt_tz'].dt.tz_convert('Pacific/Auckland') # works, start and end time in local time
print('currently no timezone assigned? ', df['datetime_akl_tz'].dt.tz is None, 'expect False')
print(df.dtypes)
df.head()

#%%
print('number of raw trajectory points: ', len(df)) # 36,234,702
print('number of users: ', df.hashed_id.nunique()) # 181,867
print('duration of data collection: ', df.datetime_akl_tz.max() - df.datetime_akl_tz.min()) # Timedelta('7 days 00:00:00')
print('first data collection: ', df.datetime_akl_tz.min()) # 2020-02-29 11:00:00+13:00
print('last data collection: ', df.datetime_akl_tz.max()) # 2020-03-07 11:00:00+13:00

#%% add point and trajectory id to df
# get date only for trajectory id
df['date'] = df['datetime_akl_tz'].dt.date

# combine date and hashed_id for trajectory id - one trajectory per user and day
df['trajectory_id'] = df['date'].astype(str).str.replace('-', '') + '_' + df['hashed_id']

# add point id to trajectory point
df['point_id'] = df['unix_timestamp'].astype(str) + '_' + df['hashed_id']
df.head()


#%% find most active user/ users with most trajectory points (to reduce data sample)
# users must have at least 70 weekly trajectory points for clustering
#df.groupby('hashed_id')['nzl'].count()
user_count = df.groupby('hashed_id')['nzl'].count().reset_index().sort_values('nzl', ascending=False)
user_count.rename(columns={'nzl': 'n'}, inplace=True, errors="raise")#%% reduce df, only keep user id in df of top250 users
user_top100 = user_count.head(100)
print('minimum number of points by user must be > 70: ', user_top100.n.min() > 70, ', expected True')
user_top100.head()

#%% reduce df, only keep user id in df of top 100 users
df_top100 = df.merge(user_top100, left_on='hashed_id', right_on='hashed_id', suffixes=('_left', '_right'))
print('Number of points in sample: ', len(df_top100)) 
# 1,563,951 points for top 250 users
# 780,581 points for top 100 users
print('Number of users in sample: ', df_top100.hashed_id.nunique()) # 100
df_top100.head()

#%% save to csv
df_top100.to_csv('Output_280723/A_1_8_03_top100.csv', index=False)  







