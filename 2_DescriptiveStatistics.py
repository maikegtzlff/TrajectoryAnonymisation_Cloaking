#%%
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
t_desc = pd.read_csv('Output_280723/A_1_8_03_descstats.csv')

df_tz_top100_nf150 = pd.read_csv('Output_280723/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg.csv')
#%% add datetime
df_tz_top100_nf150['datetime_akl_tz_dt'] = pd.to_datetime(df_tz_top100_nf150['datetime_akl_tz']) 
print('currently no timezone assigned? ', df_tz_top100_nf150['datetime_akl_tz_dt'].dt.tz)
df_tz_top100_nf150['datetime_akl_tz_dt'] = df_tz_top100_nf150['datetime_akl_tz_dt'].dt.tz_convert('Pacific/Auckland')
print('currently no timezone assigned? ', df_tz_top100_nf150['datetime_akl_tz_dt'].dt.tz)
print(df_tz_top100_nf150.dtypes)
df_tz_top100_nf150.head(1)

#%% create trajectory collection in movingpandas
traj_collection = mpd.TrajectoryCollection(df_tz_top100_nf150, 'tid', t='datetime_akl_tz_dt', x='lng', y='lat')
traj_collection # 765 trajectories

#%% descriptive statisctics for top 100 users
#%% define function to get descriptive statitics
def get_stats(df, trajcollection):
    # some descriptive statistics for data sample by trajectory
    t_descr_l = [] # empty list

    for tid in df.tid.unique():
        print(tid)

        # get trajectory
        t = trajcollection.get_trajectory(tid)
        print(t.crs)
        #print(t)
        # get trajectory length in m
        l_m = t.get_length()
        print(l_m)
        # get sampling rate of trajectory
        si = t.get_sampling_interval() # "computed as the median time difference between consecutice rows in th the trajectory's df"
        # same result as t.df.timedelta.median()
        print(si)
        # median radius of gyration
        #   SKMOB

        t_descr_l.append((tid, l_m , si)) # save centroid and cluster number to list
    
    # list to df
    t_descr_df = pd.DataFrame(t_descr_l, columns=['tid', 'traj_length_m', 'traj_sampling'])
    
    # convert timedelta to seconds and m to km
    t_descr_df['traj_sampling_s'] = t_descr_df['traj_sampling'] /np.timedelta64(1,'s')
    t_descr_df['traj_length_km'] = t_descr_df['traj_length_m'] / 1000
    t_descr_df.head()
    
    # get min, max, median
    t_descr_stats = pd.DataFrame(np.array(  [['min', t_descr_df['traj_sampling_s'].min(), round(t_descr_df['traj_length_km'].min(), 3)], 
                            ['max', t_descr_df['traj_sampling_s'].max(), round(t_descr_df['traj_length_km'].max(), 3)],
                            ['median', t_descr_df['traj_sampling_s'].median(), round(t_descr_df['traj_length_km'].median(),3)]]),
                columns=['traj_stats', 'traj_sampling_s', 'traj_length_km'])
    return(t_descr_stats, t_descr_df)


#%%
t_top100_desc, t_length_samplingr = get_stats(df_tz_top100_nf150, traj_collection)
t_top100_desc = t_desc.merge(t_top100_desc)
t_top100_desc

#%%
t_length_samplingr

#%% save to csv
t_top100_desc.to_csv('Output_280723/A_1_8_03_descstats_all.csv', index=False)  
t_length_samplingr.to_csv('Output_280723/A_1_8_03_tid_length_samplingrate.csv', index=False)