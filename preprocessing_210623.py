# %% load libraries and set wd
import pandas as pd
import geopandas as gpd
import os

# set working directory
os.chdir('H:/DataProcessing/MovementAnonymisation/')
os.getcwd()


# %% load data
df = pd.read_csv('raw_data/top250users/A_20_28_04_top250.csv') 
df = df.rename(columns={'datetime': 'datetime_unix'})
df.head()



#%% creating trajectory ids and point_ids
# remove hours from datetime, stroing dates as string, removing "-" from dates
# combining dates and hashed_id
df = df.drop_duplicates() # removing duplicate rows
df['trajectory_id'] = pd.to_datetime(df['datetime_nz']).dt.date.astype(str).str.replace(r'-', '') + '_' + df['hashed_id'] # one user and one day = one trajectory
df['point_id'] = df['unix_timestamp'].astype(str) + '_' + df['hashed_id'] + '_' + df['latitude'].astype(str) + '_' + df['longitude'].astype(str) # unique point id for every use, assumption user has only one point per second
print(df.shape[0])
print(df.point_id.nunique()) # same as df length
df.head()

#%% NOISE FILTERING in skmob
gdf_4326 = gpd.GeoDataFrame(
    df, geometry=gpd.points_from_xy(df.longitude, df.latitude), crs='EPSG:4326'
)
#%%
gdf_2193 = gdf_4326.to_crs(2193)
print(gdf_2193.crs)
gdf_2193.geometry

#%% preprocessing: create trajectories (TrajDaTaFrame in Scikit)
tdf_2193 = skmob.TrajDataFrame(gdf_2193, latitude='latitude', longitude = 'longitude', datetime='datetime_nz', user_id='hashed_id', trajectory_id='trajectory_id', crs={'init':'epsg:2193'}) 
tdf_2193

#%%
#%% noise filtering
from skmob.preprocessing import filtering
# filter out all points with a speed (in km/h) from the previous point higher than 150 km/h - double the speed limit
ftdf = filtering.filter(tdf_2193, max_speed_kmh=150)
print(ftdf.parameters)

n_deleted_points = len(tdf_2193) - len(ftdf) # number of deleted points
print('points deleted:', n_deleted_points) # 303,728 in skmob vs 306,076 manually
print('points after noise filtering (max speed = 150 km/h) sample:', len(ftdf)) # after skmob noise filtering manually: 2746628 skmob: 2754119

#%% 
ftdf.to_csv('Output_210623/preprocessing/A_20_28_04_top250_ftdf_150kmh_noisefiltered.csv', index=False)



#%% removing users with less than 70 points
pt_count = ftdf.groupby(['uid']).count()
print(pt_count.median())
pt_count.describe()



#%% calculate SAMPLING RATE - time between consecutive trajectory points 
#%% time intervals between trajectory points
# order trajectory points by user and timestamp - interested in calculating the difference between consecutive points by user
akl_s = ftdf.sort_values(by=['uid', 'unix_timestamp'], ascending = [True, True])
# calculate difference between timestamps between rows
akl_td = akl_s
akl_td['time_diff_s'] = akl_td['unix_timestamp'].diff() # difference in seconds, because timestamp information is in seconds (unix)
# find duplicate hashed_id, to locate the change to a different hashed_id
akl_td['hashed_id_d'] = akl_td.uid.duplicated()
# False = first time this value appears, not a duplicate
# False identifies the first point of a user in the data set
# True = duplicate value
# "not interested" in False, as this is is the first point of a user, there cannot be a time difference to a previous point
# change time difference to NaN for the first point of every user
# difference between trajectory points is only valid for the same user, therefore replace invalid time differences with NaN
akl_td['sampling_rate_s'] = np.where(akl_td['hashed_id_d']==False, np.NaN, akl_td['time_diff_s'])
print(akl_td.head())
akl_td.drop(columns=['time_diff_s', 'hashed_id_d'], inplace=True)
akl_td
#%%
min_td = akl_td.sampling_rate_s.min() # 0
len(akl_td[akl_td['sampling_rate_s'] == min_td]) # 219 trajectory points with 0 seconds to previous trajectory point 

#%% get median sampling rate by user
median_samplingr = akl_td.groupby(['uid'])['sampling_rate_s'].median()
median_samplingr_df = median_samplingr.to_frame()
median_samplingr_df.reset_index(inplace=True)
median_samplingr_df.rename(columns={'sampling_rate_s': 'u_median_samplingr_s'}, inplace =True)
# add median sampling rate to trajectories
print(akl_td.shape[0])
print(median_samplingr_df.shape[0])
akl = akl_td.merge(median_samplingr_df, left_on='uid', right_on='uid')
print(akl_td.shape[0]-akl.shape[0])
# add a column to keep nz datetime
akl['datetime_nz'] = akl['datetime']
akl.head()

#%%
akl.to_csv('Output_210623/preprocessing/A_20_28_04_top250_nf150km_samplingrate.csv', index=False)



#%% STOP DETECTION IN SKMOB
# stops within 0.5km and 20 minutes
from skmob.preprocessing import detection
sftdf = detection.stay_locations(akl, stop_radius_factor=0.5, minutes_for_a_stop=20.0, spatial_radius_km=0.2, leaving_time=True)
sftdf.rename(columns={'datetime': 'datetime_skmob_sftdf'}, inplace=True)
print('Number of points of the original filtered trajectory:\t%s'%len(akl)) # 878,974
print('Number of points representing a stop:\t\t\t%s'%len(sftdf)) # 6419
print(len(sftdf.index))
sftdf.head() # df of STOPS ONLY, changes datetime column


#%% CLUSTER DETECTION OF STOPS

#%% COMBINIG CLUSTERS WITH TRAJECTORIES
