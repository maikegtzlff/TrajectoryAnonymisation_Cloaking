# %% load libraries and set wd
import skmob

import pandas as pd
import geopandas as gpd
import matplotlib as plt
import numpy as np

import os

# set working directory
os.chdir('H:/DataProcessing/MovementAnonymisation/')
#os.chdir('C:/Users/Anaconda/OneDrive - The University of Auckland/DataProcessing/CopyOfHDrive_280423/')

os.getcwd()


#%% load data and transform to NZGD200
f_df = pd.read_csv('Output/Clustering/NoiseFiltering/A_20_28_04_descriptivestatistics_binstimedifference_top250_ftdf_150kmh.csv') 
f_df.head()

#%%
ftdft = skmob.TrajDataFrame(f_df, latitude='lat', longitude = 'lng', datetime='datetime_nz', user_id='uid', trajectory_id='tid', crs={'init':'epsg:4167'}) 


#%% Stop detection in skmob
# stops within 0.5km and 20 minutes
from skmob.preprocessing import detection
sftdf = detection.stay_locations(ftdf, stop_radius_factor=0.5, minutes_for_a_stop=20.0, spatial_radius_km=0.2, leaving_time=True)
sftdf.head()

#%%
print('Number of points of the original filtered trajectory:\t%s'%len(ftdf)) # 2,754,119
print('Number of points representing a stop:\t\t\t%s'%len(sftdf)) # 30,884
len(sftdf.index)

#%% visualising stops for all users
#m = sftdf.plot_trajectory(max_users=250, start_end_markers=False)
#sftdf.plot_stops(max_users=250, map_f=m)


#%% export as csv
sftdf.to_csv('Output/Clustering/StopDetection/A_20_28_04_descriptivestatistics_binstimedifference_top250_ftdf_150kmh_stops.csv', index=False)  