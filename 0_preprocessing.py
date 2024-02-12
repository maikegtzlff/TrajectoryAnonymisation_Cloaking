#%% load libraries and data
import pandas as pd
import numpy as np
import geopandas as gpd
import movingpandas as mpd
import shapely as shp
import matplotlib.pyplot as plt
import datetime

from geopandas import GeoDataFrame, read_file
from shapely.geometry import Point, LineString, Polygon
from datetime import datetime, timedelta

import warnings
warnings.filterwarnings('ignore')

mpd.show_versions()

# set wd
os.chdir('H:/DataProcessing/MovementAnonymisation/')

#%% load data
columns = ['nzl', 'hashed_id', 'latitude', 'longitude', 'unix_timestamp', 'geom', 'na', 'hashed_id_2']
df = pd.read_csv('raw_data/top100users_alltime/maike_test_all.csv', header=None, sep="\t", names=columns)
print(df.hashed_id.equals(df.hashed_id_2))
df.head()
#%%
df.na.unique()

#%% datetime from unix timestamp
df['datetime_gmt'] = pd.to_datetime(df['unix_timestamp'], unit='s') 
print('currently no timezone assigned: ', df['datetime_gmt'].dt.tz is None, 'expect True')
df['datetime_gmt_tz'] = df['datetime_gmt'].dt.tz_localize('UTC')
df['datetime_akl_tz'] = df['datetime_gmt_tz'].dt.tz_convert('Pacific/Auckland') # works, start and end time in local time
print('currently no timezone assigned? ', df['datetime_akl_tz'].dt.tz is None, 'expect False')
print(df.dtypes)
df.head()

#%%
print('number of raw trajectory points: ', len(df)) # 17,135,795
print('number of users: ', df.hashed_id.nunique()) # 100 (pre-selected, those are the most active ones in the 1 week data sample pre-lockdown from 2020-02-29 to 2020-03-07)
print('duration of data collection: ', df.datetime_akl_tz.max() - df.datetime_akl_tz.min()) #  699 days 23:55:15
print('first data collection: ', df.datetime_akl_tz.min()) # 2019-01-01 13:04:43+13:00
print('last data collection: ', df.datetime_akl_tz.max()) # 2020-12-01 12:59:58+13:00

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
# get week number by year
df['Year_WeekNr'] = df['datetime_akl_tz'].dt.isocalendar().year.astype('str') + '_' + df['datetime_akl_tz'].dt.isocalendar().week.astype('str')

#%%
user_count = df.groupby(['hashed_id', 'Year_WeekNr'])['nzl'].count().reset_index().sort_values('nzl', ascending=False)
user_count.rename(columns={'nzl': 'weeklypts_u_raw'}, inplace=True, errors="raise")
user_count
#%% number of users not fulfilling criteria
print('number of users with less than 70 trajectory points in sample', user_count[user_count['weeklypts_u_raw'] <70].hashed_id.nunique()) # 73
#%% identify users with at least one week with less than 70 trajectory points
user_LowWeeklyAcitivty = user_count[user_count['weeklypts_u_raw'] <70].hashed_id.unique()
df_activeusers = df[~df['hashed_id'].isin(user_LowWeeklyAcitivty)]
print(len(df))
print(len(df_activeusers))
print(len(df)-len(df_activeusers)) # number of points removed
print(df.hashed_id.nunique() - df_activeusers.hashed_id.nunique() == user_count[user_count['weeklypts_u_raw'] <70].hashed_id.nunique())
print(user_count[user_count['weeklypts_u_raw'] <70].hashed_id.nunique()) # 73
print(df_activeusers.hashed_id.nunique()) # 27

#%% save to csv
df_activeusers.to_csv('Output_Cloaking_top100_alltime/A_1_8_03_top100_alltime_activeusers.csv', index=False)  







