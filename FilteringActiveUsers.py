# %% load libraries and set wd
import pandas as pd
import geopandas as gpd
import os

# set working directory
os.chdir('H:/DataProcessing/MovementAnonymisation/')
os.getcwd()


# %% load data
df = pd.read_csv('raw_data/top250users/A_20_28_04_top250.csv') #, parse_dates=['datetime_nz'])
#df = df.rename(columns={'datetime': 'datetime_unix'})
df.head()



#%% creating trajectory ids
# remove hours from datetime, stroing dates as string, removing "-" from dates
# combining dates and hashed_id

df['trajectory_id'] = pd.to_datetime(df['datetime_nz']).dt.date.astype(str).str.replace(r'-', '') + df['hashed_id']

df.head()

#%% filter data (user must be active every day)
# minimum data points per week = 70 = average of 10 points per day

# convert the datetime_nz column to datetime format
import datetime
df['datetime_nz_dt']= pd.to_datetime(df['datetime_nz'])
df.dtypes

#%% data from 20 to 28 April 2020
print(df['datetime_nz_dt'].max())
print(df['datetime_nz_dt'].min())

#%% get week numbers to 
df['week'] = df['datetime_nz_dt'].dt.isocalendar().week

# counting points per user per week
wcount = df.groupby(["hashed_id", "week"]).count()
#wcount.head()

print('minimum points per user per week before filtering:', wcount['datetime_nz_dt'].min())

wcount = wcount.reset_index() # reset index to get hashed_id column
#wcount.sort_values(by=['datetime_nz_dt'])

# id for user activity by week
wcount['week_str'] = wcount['week'].astype(str) # week as str
wcount['weeklyactivity_id'] = wcount['week_str'] + wcount['hashed_id']

#wcount.sort_values(by=['datetime_nz_dt'])

# filter users with more than 70 trajectory points per week
activeusers = wcount.loc[(wcount['datetime_nz_dt'] >= 70)].copy()

#print('number of users in data sample: ', activeusers['hashed_id'].unique())
print('minimum points per user per week in data sample:', activeusers['datetime_nz_dt'].min())
#activeusers.sort_values(by=['datetime_nz_dt'])

# get list of weekly activity ids
weeklyactivity_id_list = activeusers.weeklyactivity_id.values.tolist()

# find unique values in list
weeklyactivity_id_u_set = set(weeklyactivity_id_list) # convert list to set
weeklyactivity_id_u_list = list(weeklyactivity_id_u_set) # converst set of unique hasedh id's back to list

# filter by weekly activity id with more than 70 activities per week
# adding id for weekly activity
df['week_str'] = df['week'].astype(str) # week as str
df['weeklyactivity_id'] = df['week_str'] + df['hashed_id']

# check data before filtering
print('length of raw df:', len(df.index))
print('number of users in raw df: ', df['hashed_id'].nunique())
print('number of users in raw df by week: ', df['weeklyactivity_id'].nunique())

# filter data by weeklyactvity_id (more than 70 points per user per week)

df_filtered = df[df['weeklyactivity_id'].isin(weeklyactivity_id_u_list)]

# check data after filtering
print('length of filtered df:', len(df_filtered.index))
print('number of users in filtered df: ', df_filtered['hashed_id'].nunique())
print('number of users in filtered df by week: ', df_filtered['weeklyactivity_id'].nunique())

df_filtered.head()

#%% save filtered df as csv
df_filtered.to_csv('Output/Filtering/A_20_28_04_top250_over70ppw.csv', index=False)  


