#%% load libraries 
import movingpandas as mpd
mpd.show_versions()
import pandas as pd
import geopandas as gpd
#import folium
import numpy as np
from datetime import date, datetime, timedelta

#%%
df_nf.head()

#%% stop detection in moving pandas
def get_mpd_stop_points(df): #, stay_lenght_s, stay_diameter_m):
    # one point representing a stop

    # read data into mpd format
    traj_collection = mpd.TrajectoryCollection(df,'tid', t='datetime', x='lng', y='lat')
    # crs='epsg:4326' default

    return(traj_collection)
#%%
traj_collection_ = get_mpd_stop_points(df_nf)

#%%
my_traj_raw = traj_collection_.trajectories[0] 
my_traj_raw

#%%
stay_lenght_s = 180 # Brauer et al. (2023)
stay_diameter_m = 65 # Lucchini et al. (2021)
detector = mpd.TrajectoryStopDetector(traj_collection_) #, n_threads=4)
#%%
stop_points = detector.get_stop_points(min_duration=timedelta(seconds=stay_lenght_s), max_diameter=stay_diameter_m)

#%% add uid and lat lng
stop_points.reset_index(inplace=True)
stop_points['uid'] = stop_points['traj_id'].str.rsplit('_', n=1).str.get(1) # get uid after _
# add lat and lng for stop
stop_points['lng'] = stop_points.geometry.x
stop_points['lat'] = stop_points.geometry.y
stop_points.head()
#%%
#%% save to csv
stop_points.to_csv('output/UberNear/stoppoints/150524_maike_test_all_stoppoints.csv', index=False)


#%% final function
def get_mpd_stop_points(df, stay_lenght_s, stay_diameter_m):
    # one point representing a stop

    # read data into mpd format
    traj_collection = mpd.TrajectoryCollection(df,'tid', t='datetime', x='lng', y='lat')
    # crs='epsg:4326' default

    # stop detection
    detector = mpd.TrajectoryStopDetector(traj_collection) #, n_threads=4)
    stop_points = detector.get_stop_points(min_duration=timedelta(seconds=stay_lenght_s), max_diameter=stay_diameter_m)

    # add uid
    stop_points.reset_index(inplace=True)
    stop_points['uid'] = stop_points['traj_id'].str.rsplit('_', n=1).str.get(1) # get uid after _

    # add lat and lng for stop
    stop_points['lng'] = stop_points.geometry.x
    stop_points['lat'] = stop_points.geometry.y

    return(stop_points)


#%%   #MemoryError: Unable to allocate 144. KiB for an array with shape (7, 2633) and data type object
stop_points_final = get_mpd_stop_points(df_nf, 180, 65)
stop_points_final.head()


#%% histogram of stop duration

