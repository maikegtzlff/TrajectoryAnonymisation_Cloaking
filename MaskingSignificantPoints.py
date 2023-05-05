#%% import packages and set working directory
import os
import pandas as pd 
import geopandas as gpd
import maskmypy


# set working directory
os.chdir('H:/DataProcessing/MovementAnonymisation/')
os.getcwd()

# %% masking
r_trajectory_clusters = pd.read_csv('Output/Clustering/SensitivePoints/trajectory_significant_A_20_28_04.csv') 
r_trajectory_clusters

# df to gdf
gdf = gpd.GeoDataFrame(
    r_trajectory_clusters, geometry=gpd.points_from_xy(r_trajectory_clusters.lng, r_trajectory_clusters.lat))

gdf = gdf.set_crs(4167, allow_override=True)
gdf.crs

#%%
# select significant locations
significant_loc = gdf[gdf.rank_5050 != 999] # only keep ranked cluster points
significant_loc['raw_geometry'] = significant_loc['geometry'] # copy the raw geometry column
significant_loc.rank_5050.unique()

# only interested in rank 1 locations
rank1_loc = significant_loc[significant_loc.rank_5050 == 1] # only keep ranked cluster points
rank1_loc



#%% basic donut masking with maskmypy
from maskmypy import Donut

donutmask = Donut(
    rank1_loc, # Name of the sensitive geodataframe
    max_distance=250, # The maximum possible distance that points are displaced
    donut_ratio=0.1, # The ratio used to define the minimum distance points are displaced
    distribution='uniform', # The distribution to use when displacing points. Other options include 'gaussian' and 'areal'. 'Areal' distribution means points are more likely to be displaced further within the range.
    #container=container # Optional, a geodataframe used to ensure that points do not leave a particular area.
)
donutmask.execute()

masked = donutmask.masked

#%%
masked.to_csv('Output/Masking/MaskMyPy/Rank1_BasicDonut.csv', index=False)  
masked

#%% street masking with maskmypy
# kernel dies
from maskmypy import Street

streetmask = Street(
    rank1_loc, # Name of the sensitive geodataframe
    depth=20, # The search depth value used to calculate displacement distances.
    extent_expansion_distance=2000, # Used to download road network data surrounding the study area. Needs to be sufficiently large to reduce edge effects. Increasing reduces edge effects, but uses more memory.
    max_street_length=500) # Optional, but recommended that you read below for full explanation of what this does.


streetmask.execute() # Single threaded by default. Add `parallel=True` as parameter to run on all CPU cores, drastically increasing performance.

masked = streetmask.masked




#%% taking different significance ranks into account
# split dataframe by rank