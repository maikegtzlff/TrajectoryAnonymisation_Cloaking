#%% import packages and set working directory
import os
import pandas as pd 
import geopandas as gpd
import matplotlib.pyplot as plt

import maskmypy
from maskmypy import Donut


# set working directory
os.chdir('H:/DataProcessing/MovementAnonymisation/')
os.getcwd()

# %% load data
r_trajectory_sig = pd.read_csv('Output/Clustering/SensitivePoints/trajectory_significant_A_20_28_04.csv') 
r_trajectory_noisefiltered = pd.read_csv('Output/Clustering/NoiseFiltering/A_20_28_04_descriptivestatistics_binstimedifference_top250_ftdf_150kmh.csv') 

#%%
df_metrics = pd.read_csv('Output/Masking/Cloaking/Cloaking_metrics.csv')  
df_metrics

#%% prep data: need for point_ids
# need for point_id
r_trajectory_sig['point_id'] = r_trajectory_sig['uid'] + '_' + r_trajectory_sig['unix_timestamp'].astype(str)
r_trajectory_noisefiltered['point_id'] = r_trajectory_noisefiltered['uid'] + '_' + r_trajectory_noisefiltered['unix_timestamp'].astype(str)

# list of points to remove
list_all_clustered_points = r_trajectory_sig['point_id'].values.tolist() 
print('number of points in list: ', len(list_all_clustered_points)) # 21,486

#  create list of top 5 
# removing rank 999 
r_trajectory_sig_top5 = r_trajectory_sig.loc[r_trajectory_sig['rank_5050'] != 9.99e+02 ]
# list of points to remove
list_top5_clustered_points = r_trajectory_sig_top5['point_id'].values.tolist() 
print('number of points in list: ', len(list_top5_clustered_points)) # 21462, before: 21,486 = -24 points

# keeping ranks <= 2
r_trajectory_sig_top2 = r_trajectory_sig.loc[r_trajectory_sig['rank_5050'] <= 2 ]
# list of points to remove
list_top2_clustered_points = r_trajectory_sig_top2['point_id'].values.tolist() 
print('number of points in list: ', len(list_top2_clustered_points)) # 20134, top5: 21462, before: 21,486 = -24 points, - 1352


# %%
r_trajectory_sig.dtypes
#%%
gdf = gpd.GeoDataFrame(
    r_trajectory_sig, geometry=gpd.points_from_xy(r_trajectory_sig.lng, r_trajectory_sig.lat))

gdf = gdf.set_crs(4167, allow_override=True)
print(gdf.crs)
gdf.head()



#%% 

#%%
#1∘ of latitude is 10,000/90=111 kilometers, and 0.001∘=0.111 kilometers or 111 meters
# 222 meters = 0.002

#%% all sensitive points
donutmask_200m = Donut(
    gdf, # Name of the sensitive geodataframe
    max_distance=0.002, # The maximum possible distance that points are displaced
    donut_ratio=0.5, # The ratio used to define the minimum distance points are displaced
    distribution='uniform', # The distribution to use when displacing points. Other options include 'gaussian' and 'areal'. 'Areal' distribution means points are more likely to be displaced further within the range.
    #container=container # Optional, a geodataframe used to ensure that points do not leave a particular area.
)

donutmask_200m.execute()
donutmask_200m = donutmask_200m.masked
donutmask_200m
#%%
donutmask_200m.geometry
#%%
donutmask_200m['donut_geom']= donutmask_200m['geometry']
donutmask_200m['lon_d'] = donutmask_200m.donut_geom.x
donutmask_200m['lat_d'] = donutmask_200m.donut_geom.y
donutmask_200m

#%%
gdf_geom = gdf[['point_id', 'geometry']].copy()
gdf_geom = gdf_geom.rename(columns={'geometry':'raw_geometry'})
gdf_geom['lon_r'] = gdf_geom.raw_geometry.x
gdf_geom['lat_r'] = gdf_geom.raw_geometry.y
gdf_geom.head()


#%% merge
donutmask_200m_geom = pd.merge(donutmask_200m, gdf_geom, on='point_id')
donutmask_200m_geom

#%% calculate distance between raw and masked points
#%% haversine distance
# https://stackoverflow.com/questions/66296081/how-to-pass-columns-in-two-data-frames-to-haversine-function
# Feb 20, 2021 j-i-l

#import pandas as pd
#import numpy as np

def haversine_array(lon1, lat1, lon2, lat2):
    """
    Calculate the great circle distance between two points 
    on the earth (specified in decimal degrees)
    """
    # convert decimal degrees to radians 
    lon1, lat1, lon2, lat2 = map(lambda x: x/360.*(2*np.pi), [lon1, lat1, lon2, lat2])
    # haversine formula 
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = np.sin(dlat/2)**2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon/2)**2
    c = 2 * np.arcsin(np.sqrt(a)) 
    km = 6367 * c
    return km

#%% calculate haversine distance
lon1 = donutmask_200m_geom['lon_d'].astype(float)
lat1 = donutmask_200m_geom['lat_d'].astype(float)
lon2 = donutmask_200m_geom['lon_r'].astype(float)
lat2 = donutmask_200m_geom['lat_r'].astype(float)

donutmask_200m_geom['haversine_dist_km'] = haversine_array(lon1, lat1, lon2, lat2)
donutmask_200m_geom['haversine_dist_m'] = donutmask_200m_geom['haversine_dist_km'] * 1000
donutmask_200m_geom.head()



#%% by user, get min, max etc of point difference
