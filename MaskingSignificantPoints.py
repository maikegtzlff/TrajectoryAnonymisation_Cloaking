#%% import packages and set working directory
import os
import pandas as pd 
import geopandas as gpd
import maskmypy


# set working directory
os.chdir('H:/DataProcessing/MovementAnonymisation/')
os.getcwd()

# %% load data
r_trajectory_clusters = pd.read_csv('Output/Clustering/SensitivePoints/trajectory_significant_A_20_28_04.csv') 

# df to gdf
gdf = gpd.GeoDataFrame(
    r_trajectory_clusters, geometry=gpd.points_from_xy(r_trajectory_clusters.centroid_lng, r_trajectory_clusters.centroid_lat))

gdf = gdf.set_crs(4167, allow_override=True)
print(gdf.crs)
gdf


#%%
# select significant locations
significant_points = gdf[gdf.rank_5050 != 999] # only keep ranked cluster points
significant_points['raw_centroid_geometry'] = significant_points['geometry'] # copy the raw geometry column
significant_points.rank_5050.unique()

# only interested in maskig the centroid = 1 data point per cluster_id
# find duplicate cluster_id's
significant_loc_d = significant_points
significant_loc_d['cluster_duplicate'] = significant_loc_d.cluster_id.duplicated() #  If we were interested in all occurances of the duplicate cluster_id we could set the parameter to keep=False
significant_loc_d
# only keep one centroid per cluster
significant_loc = significant_loc_d.loc[significant_loc_d['cluster_duplicate'] == False ]
significant_loc # centroids representing significant locations



#%% basic donut masking with maskmypy
from maskmypy import Donut

donutmask = Donut(
    significant_loc, # Name of the sensitive geodataframe
    max_distance=250, # The maximum possible distance that points are displaced
    donut_ratio=0.1, # The ratio used to define the minimum distance points are displaced
    distribution='uniform', # The distribution to use when displacing points. Other options include 'gaussian' and 'areal'. 'Areal' distribution means points are more likely to be displaced further within the range.
    #container=container # Optional, a geodataframe used to ensure that points do not leave a particular area.
)
donutmask.execute()

masked = donutmask.masked

masked.to_csv('Output/Masking/MaskMyPy/Rank1_BasicDonut.csv', index=False)  
masked

#%%
# Usage: To add a column to the masked geodataframe that includes the actual displacement distances (in meters), one can just execute:
# AttributeError: 'GeoDataFrame' object has no attribute 'displacement_distance'
masked.displacement_distance()

#%%
#AttributeError: module 'maskmypy' has no attribute 'tools'
maskmypy.tools.displacement(significant_loc, masked)

#%%
#AttributeError: module 'maskmypy' has no attribute 'tools'
maskmypy.tools.map_displacement(significant_loc, masked)










#%%
#AttributeError: 'Donut' object has no attribute 'run'
masked_points = Donut(significant_loc, 50, max_distance=500).run(map_displacement=True)


#%%
#AttributeError: 'Donut' object has no attribute 'run'
from maskmypy import Donut

donutmask = Donut(
    significant_loc, # Name of the secret GeoDataFrame.
    100, # The minimum possible distance the points are displaced.
    max_distance=1000) # The maximum possible distance that points are displaced.

donutmask.run() # Execute the mask.

masked = donutmask.mask # A masked GeoDataFrame.

#%%
#ImportError: cannot import name 'Donut_K' from 'maskmypy' (c:\Users\mgat650\.conda\envs\geospatialPip\lib\site-packages\maskmypy\__init__.py)
from maskmypy import Donut_K

donutmask = Donut_K(
    secret=significant_loc, # Name of the secret GeoDataFrame
    population=census_tracts, # Name of the GeoDataFrame containing population polygons.
    pop_col='pop', # Name of the column containing the population field.
    min_k=10, # The minimum target k-anonymity value.
    max_k=100, # The maximum target k-anonymity value.
    distribution='gaussian', # The distribution to use when displacing points.
    container=county_polygons) # Optional, a GeoDataFrame used to ensure that points do not leave a particular area.

donutmask.run(displacement=true) # Execute the mask and add a column describing displacement distance.

masked = donutmask.mask



#%% street masking with maskmypy
# kernel dies
from maskmypy import Street

streetmask = Street(
    significant_loc, # Name of the sensitive geodataframe
    depth=20, # The search depth value used to calculate displacement distances.
    extent_expansion_distance=2000, # Used to download road network data surrounding the study area. Needs to be sufficiently large to reduce edge effects. Increasing reduces edge effects, but uses more memory.
    max_street_length=500) # Optional, but recommended that you read below for full explanation of what this does.


streetmask.execute() # Single threaded by default. Add `parallel=True` as parameter to run on all CPU cores, drastically increasing performance.

masked = streetmask.masked




#%% taking different significance ranks into account
# split dataframe by rank