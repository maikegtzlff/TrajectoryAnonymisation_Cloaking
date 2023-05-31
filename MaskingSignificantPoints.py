#%% import packages and set working directory
import os
import pandas as pd 
import geopandas as gpd
import matplotlib.pyplot as plt

#import maskmypy


# set working directory
os.chdir('H:/DataProcessing/MovementAnonymisation/')
os.getcwd()

# %% load data
r_trajectory_sig = pd.read_csv('Output/Clustering/SensitivePoints/trajectory_significant_A_20_28_04.csv') 
r_trajectory_noisefiltered = pd.read_csv('Output/Clustering/NoiseFiltering/A_20_28_04_descriptivestatistics_binstimedifference_top250_ftdf_150kmh.csv') 
#%%
# df to gdf
gdf_sig = gpd.GeoDataFrame(
    #r_trajectory_sig, geometry=gpd.points_from_xy(r_trajectory_sig.centroid_lng, r_trajectory_sig.centroid_lat))
    r_trajectory_sig, geometry=gpd.points_from_xy(r_trajectory_sig.lng, r_trajectory_sig.lat))

gdf_sig = gdf.set_crs(4167, allow_override=True)
print(gdf_sig.crs)


gdf_nf = gpd.GeoDataFrame(
    r_trajectory_noisefiltered, geometry=gpd.points_from_xy(r_trajectory_noisefiltered.lng, r_trajectory_noisefiltered.lat))

gdf_nf = gdf_nf.set_crs(4167, allow_override=True)
print(gdf_nf.crs)
gdf_nf.head()



#%%
# select significant locations
print('number of points in gdf_nf: ', gdf_nf.shape[0]) #2,754,119
print('number of points in gdf_sig: ', gdf_sig.shape[0]) #21,486

significant_points = gdf_sig[gdf_sig.rank_5050 != 999] # only keep ranked cluster points (unranked data points were assigned 999 during ranking)
print('number of points after filtering out points with no rank: ',significant_points.shape[0] ) # 21,462
significant_points['raw_centroid_geometry'] = significant_points['geometry'] # copy the raw geometry column
print('ranks: ', significant_points.rank_5050.unique())
significant_points.head()


#%% plot all trajectory points
fig, ax = plt.subplots()

gdf_nf.plot(ax=ax, marker='o', markersize=5,)
gdf_sig.plot(ax=ax, marker='o', color='red', markersize=5, alpha = 0.5)

plt.legend(['trajectory sample', 'clustered points'])
plt.xlabel("Longitude")
plt.ylabel("Latitude")

plt.show()




#%%
# only interested in maskig the centroid = 1 data point per cluster_id
# find duplicate cluster_id's
#significant_loc_d = significant_points
#significant_loc_d['cluster_duplicate'] = significant_loc_d.cluster_id.duplicated() #  If we were interested in all occurances of the duplicate cluster_id we could set the parameter to keep=False
#significant_loc_d
# only keep one centroid per cluster
#significant_loc = significant_loc_d.loc[significant_loc_d['cluster_duplicate'] == False ]
#significant_loc = significant_loc.drop(columns=['cluster_duplicate'])
#significant_loc # centroids representing top 5 significant locations

#significant_loc.uid.nunique() # 1,140 users
#significant_loc.shape[0] # 1,531 significant locations




#%% CLOAKING - information loss
# number of data all data points (noise filtered in skmob)
total_trajectory_points = len(r_trajectory_noisefiltered)
print('number of raw trajectroy points', total_trajectory_points)

# number of clustered data points
print('number of clustered trajectroy points', len(r_trajectory_clusters))
print('% of raw clustered points removed', len(r_trajectory_clusters)/total_trajectory_points*100)


# number of significant data points
print('number of top 5 significant locations', len(significant_loc))
print('% of top 5 significant locations', len(significant_loc)/total_trajectory_points*100)



#%% CLOAKING: reomiving all significant poinst from df
# need of point_id
gdf_sig['point_id'] = gdf_sig['uid'] + '_' + gdf_sig['unix_timestamp'].astype(str)
gdf_nf['point_id'] = gdf_nf['uid'] + '_' + gdf_nf['unix_timestamp'].astype(str)
gdf_nf.head()

# list of sensitive points
point_id_sig_list = gdf_sig['point_id'].values.tolist() 
point_id_sig_list


#%%
# removing sensitive points from noise filtered data
gdf_nf_cloaked_ = gdf_nf
gdf_nf_cloaked_['stops'] = (~gdf_nf_cloaked_['point_id'].isin(point_id_sig_list)) 
gdf_nf_cloaked = gdf_nf_cloaked_.loc[gdf_nf_cloaked_['stops'] == True ]

print('before ', gdf_nf.shape[0]) # 2,754,119
print('after ', gdf_nf_cloaked.shape[0]) # 2,731,718
print('number of points removed, when all clustered points are taken into account: ', gdf_nf.shape[0] - gdf_nf_cloaked.shape[0]) # 22,401
#print('% of removed points', gdf_nf_cloaked.shape[0]/gdf_nf.shape[0]*100)

gdf_nf_cloaked.head()



#%%
r_trajectory_noisefiltered_cloaked.stops.unique()

#%%
# only removing top 2 most siginficant data points




#%% different privacy parameters for different ranks
DisplacementDistance = [100, 150, 200, 250, 300, ,350, 500, 750, 1000, 1300, 1500, 2000]














#%% basic DONUT MASKING with maskmypy
from maskmypy import Donut

#%%

donutmask = Donut(
    significant_loc, # Name of the sensitive geodataframe
    max_distance=250, # The maximum possible distance that points are displaced
    donut_ratio=0.1, # The ratio used to define the minimum distance points are displaced
    distribution='uniform', # The distribution to use when displacing points. Other options include 'gaussian' and 'areal'. 'Areal' distribution means points are more likely to be displaced further within the range.
    #container=container # Optional, a geodataframe used to ensure that points do not leave a particular area.
)
donutmask.execute()

masked = donutmask.masked

masked.to_csv('Output/Masking/MaskMyPy/BasicDonut.csv', index=False)  
masked


#%% DONUT MASKING - information loss
displaced_significantloc = masked
len(displaced_significantloc)
# number of cluster points represented by centroid/ significant location

#%%
significant_loc.dtypes




#%% different privacy parameters for different ranks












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