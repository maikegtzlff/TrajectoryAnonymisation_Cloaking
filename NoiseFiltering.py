# %% load libraries and set wd
import skmob

import pandas as pd
import geopandas as gpd
import matplotlib as plt
import numpy as np

import os

# set working directory
os.chdir('H:/DataProcessing/MovementAnonymisation/')
#os.chdir('C:/Users/Anaconda/OneDrive - The University of Auckland/DataProcessing/CopyOfHDrive/MovementAnonymisation/')

os.getcwd()



#%% load data and transform to NZGD200
# df_filtered = pd.read_csv('Output/Filtering/A_20_28_04_top250_over70ppw.csv') 
df_filtered = pd.read_csv('Output/Filtering/A_20_28_04_descriptivestatistics_binstimedifference_top250.csv')
#df_filtered = akl_ti_top250_bin
print('number of trajectory points in sample: ', df_filtered.shape[0])
print('number of users in data sample: ', df_filtered.hashed_id.nunique())
df_filtered.head()

#%%
# df to gdf
gdf = gpd.GeoDataFrame(
    df_filtered, geometry=gpd.points_from_xy(df_filtered.longitude, df_filtered.latitude))

gdf = gdf.set_crs(4167, allow_override=True)
gdf.crs

print(len(gdf))

#%% plot trajectory points of most active user
#gdf_s = gdf.sort_values(by=["n"], ascending = [False])
#gdf_topuser = gdf.loc[gdf.hashed_id == '47304939bf6162effb1f812959fb20398a098145'] # subset dataframe based on bin

#gdf_topuser.plot()


#%%
gdf.head() # no trajectory id
#%% create trajectory id
gdf['trajectory_id'] = gdf['datetime_nz'] + gdf['hashed_id']
gdf.head() 



#%% #### calculate time between consecutive trajectory points ####
#%% time intervals between trajectory points
# order trajectory points by user and timestamp - interested in calculating the difference between consecutive points by user
gdf_s = gdf.sort_values(by=["hashed_id", "unix_timestamp"], ascending = [True, True])
gdf_s.head()

#%% calculate difference between timestamps between rows
gdf_s_td = gdf_s
gdf_s_td['time_diff_s'] = gdf_s_td['unix_timestamp'].diff() # difference in seconds, because timestamp information is in seconds (unix)
gdf_s_td.head()

#%% find duplicate hashed_id, to locate the change to a different hashed_id
gdf_s_td_d = gdf_s_td
gdf_s_td_d['hashed_id_d'] = gdf_s_td_d.hashed_id.duplicated()
# False = first time this value appears, not a duplicate
# False identifies the first point of a user in the data set
# True = duplicate value
# "not interested" in False, as this is is the first point of a user, there cannot be a time difference to a previous point
gdf_s_td_d.head()

#%% change time difference to NaN for the first point of every user
gdf_s_td_id = gdf_s_td_d
# difference between trajectory points is only valid for the same user, therefore replace invalid time differences with NaN
gdf_s_td_id['time_diff_s_id'] = np.where(gdf_s_td_id['hashed_id_d']==False, np.NaN, gdf_s_td_id['time_diff_s'])
gdf_s_td_id



#%% calculate distance between trajectory points
import haversine as hs
from haversine import Unit


#%% https://stackoverflow.com/questions/45054067/from-pandas-dataframe-to-tuples-for-haversine-module
# my_df["dist"] = my_df.apply(lambda row : haversine.haversine((row["lat1"], row["lon1"]),(row["lat2"], row["lon2"])), axis=1)
gdf_s_td_id_hs_previouslatlng = gdf_s_td_id_hs

gdf_s_td_id_hs_previouslatlng['lat1'] = gdf_s_td_id_hs_previouslatlng.latitude.shift(1)
gdf_s_td_id_hs_previouslatlng['lon1'] = gdf_s_td_id_hs_previouslatlng.longitude.shift(1)

#%%
gdf_dist = gdf_s_td_id_hs_previouslatlng

gdf_dist["dist"] = gdf_dist.apply(lambda row : hs.haversine((row["lat1"], row["lon1"]),(row["latitude"], row["longitude"]), unit='m'), axis=1)
gdf_dist.head()

#%%
gdf_dist['speed_ms'] = gdf_dist['dist'] / gdf_dist['time_diff_s_id']
gdf_dist.head()

#%% noise filtering: only keep trajectory points with speeds under 150 km/h (= 41.66 m/s)
gdf_dist_nf = gdf_dist.loc[my_df.speed_ms <= 41.67]

print('points in df: ', gdf_dist.shape[0])
print('points in df after subsetting based on speed: ', gdf_dist_nf.shape[0])
print('nr of points deleted: ', gdf_dist.shape[0] - gdf_dist_nf.shape[0])
print('max speed before filtering: ', gdf_dist.speed_ms.max())
print('max speed after filtering: ', gdf_dist_nf.speed_ms.max())
print('min speed after filtering: ', gdf_dist_nf.speed_ms.min())

#%%
df_dist_nf = pd.DataFrame(gdf_dist_nf)
df_dist_nf

#%%
df_dist_nf.to_csv('Output/Clustering/NoiseFiltering/top250_noisefiltered_A_20_28_04.csv', index = False)
