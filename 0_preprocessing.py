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
df['datetime_AKL'] = pd.to_datetime(df['unix_timestamp'], unit='s') 
print(df.dtypes)
print('currently no timezone assigned: ', df['datetime_AKL'].dt.tz is None)
df.set_index('datetime_AKL', inplace=True) # datetime as index
df_tz = df.tz_localize(tz='Pacific/Auckland')
df_tz.reset_index(inplace=True)
print('currently no timezone assigned? ', df_tz['datetime_AKL'].dt.tz is None)
print(df_tz.dtypes)
df_tz.head()

#%%
print('number of raw trajectory points: ', len(df_tz)) # 36,234,702
print('number of users: ', df_tz.hashed_id.nunique()) # 181,867
print('duration of data collection: ', df_tz.datetime_AKL.max() - df_tz.datetime_AKL.min()) # Timedelta('7 days 00:00:00')
print('first data collection: ', df_tz.datetime_AKL.min()) # 2020-02-29 11:00:00+13:00
print('last data collection: ', df_tz.datetime_AKL.max()) # 2020-03-07 11:00:00+13:00

#%% add point and trajectory id to df
# get date only for trajectory id
df_tz['date'] = df_tz['datetime_AKL'].dt.date

# combine date and hashed_id for trajectory id - one trajectory per user and day
df_tz['trajectory_id'] = df_tz['date'].astype(str).str.replace('-', '') + '_' + df_tz['hashed_id']

# add point id to trajectory point
df_tz['point_id'] = df_tz['unix_timestamp'].astype(str) + '_' + df_tz['hashed_id']
df_tz.head()


#%% find most active user/ users with most trajectory points (to reduce data sample)
# users must have at least 70 weekly trajectory points for clustering
#df_tz.groupby('hashed_id')['nzl'].count()
user_count = df_tz.groupby('hashed_id')['nzl'].count().reset_index().sort_values('nzl', ascending=False)
user_count.rename(columns={'nzl': 'n'}, inplace=True, errors="raise")#%% reduce df, only keep user id in df of top250 users
user_top100 = user_count.head(100)
print('minimum number of points by user must be > 70: ', user_top100.n.min() > 70, ', expected True')
user_top100.head()

#%% reduce df, only keep user id in df of top 100 users
df_tz_top100 = df_tz.merge(user_top100, left_on='hashed_id', right_on='hashed_id', suffixes=('_left', '_right'))
print('Number of points in sample: ', len(df_tz_top100)) 
# 1,563,951 points for top 250 users
# 780,581 points for top 100 users
print('Number of users in sample: ', df_tz_top100.hashed_id.nunique()) # 250
df_tz_top100.head()

#%% save to csv
df_tz_top100.to_csv('Output_280723/A_1_8_03_top100.csv', index=False)  







