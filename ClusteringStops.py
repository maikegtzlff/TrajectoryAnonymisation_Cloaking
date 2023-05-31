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



#%% function for clustering
# based on 
# https://anitagraser.com/2020/01/12/movement-data-in-gis-27-extracting-trip-origin-clusters-from-movingpandas-trajectories/
# https://scikit-learn.org/stable/auto_examples/cluster/plot_dbscan.html#sphx-glr-auto-examples-cluster-plot-dbscan-py

import numpy as np
from sklearn.cluster import DBSCAN
from geopy.distance import great_circle
from shapely.geometry import MultiPoint

def get_cluster(gdf, radius, min_points):
    matrix = gdf[["lat", "lng"]].to_numpy()

    kms_per_radian = 6371.0088
    epsilon = radius / kms_per_radian

    db = DBSCAN(eps=epsilon, min_samples=min_points, algorithm='ball_tree', metric='haversine').fit(np.radians(matrix))
    cluster_labels = db.labels_
    num_clusters = len(set(cluster_labels))
    n_noise_ = list(cluster_labels).count(-1)
    clusters_DBSCAN = pd.Series([matrix[cluster_labels == n] for n in range(num_clusters)])
    print('Number of clusters: {}'.format(num_clusters))
    print("Estimated number of noise points: %d" % n_noise_)

    # adding cluster labels to gdf
    gdf['cluster'] = cluster_labels





#%% data
#sftdf = pd.read_csv('Output/Clustering/StopDetection/A_20_28_04_descriptivestatistics_binstimedifference_top250_ftdf_150kmh_stops.csv') 
#sftdf['datetime_nz_dt_dt'] = pd.to_datetime(sftdf_df['datetime_nz_dt'])

print(sftdf.dtypes)
sftdf.head() # datetime_nz_dt and leaving_datetime


#%%
sftdf.columns.values # for empty dataframe

#%% split df by uid
csftdf = pd.DataFrame(columns = ['nzl', 'uid', 'lat', 'lng', 'unix_timestamp', 'geom', 'datetime',
       'datetime_nz_dt', 'n', 'min_time_diff_s_id', 'max_time_diff_s_id',
       'std_time_diff_s_id', 'mean_time_diff_s_id',
       'median_time_diff_s_id', 'bin_median_time_diff_s_id', 'geometry',
       'date', 'tid', 'leaving_datetime']) # empty df


for i in sftdf.uid.unique():
    print('user id:', i)
    sftdf_s = sftdf.loc[sftdf.uid == i] # subset dataframe for unique user id
    # print(sftdf_s)

    # get clusters
    get_cluster(sftdf_s, 0.1, 5) # sftdf_s now has column for cluster information
    #print(type(sftdf_s)) # <class 'skmob.core.trajectorydataframe.TrajDataFrame'>
    #print(sftdf_s)

    csftdf = pd.concat([csftdf,sftdf_s]) # append subdf to df

# cluster id will not be unique in full dataset: # create unique cluster id per uid
csftdf['cluster_id'] = csftdf['cluster'].astype(str) + '_' + csftdf['uid']

#%%
csftdf.head()



#%% CLUSTER CENTROIDS
import shapely
from shapely.geometry import MultiPoint

# grouping stay points by cluster
grouped = csftdf.groupby('cluster_id')

c_centroids = [] # empty list

# Iterate over the grouped object (cluster)
for key, group in grouped:

    print('Cluster number:', key)
    print('Number of points in cluster:', len(group), "\n")
    print(type(group))
    
    # find centroid of cluster
    #c_centroid = shapely.geometry.MultiPoint(gdf.geometry).centroid.xy # runs much longer - about 35 minutes, centorid not as point geometry but as tuple: ([174.7776560434242], [-36.87243252447589])
    c_array = np.stack([group.lng, group.lat], axis=1)
    print(c_array) # array of xy of cluster points
    c_centroid = (MultiPoint(c_array).centroid.x, MultiPoint(c_array).centroid.y)
    print('centroid of cluster:', c_centroid)
    
    c_centroids.append((key , c_centroid)) # save centroid and cluster number to list
    
# list to df
c_centroids_df = pd.DataFrame(c_centroids, columns=['cluster_id', 'centroid'])
# get latitude and longitude of centroids (for geopandas df)
c_centroids_df[['centroid_lng', 'centroid_lat']] = c_centroids_df["centroid"].apply(lambda x: pd.Series(str(x).split(",")))
c_centroids_df['centroid_lng'] = c_centroids_df['centroid_lng'].astype(str)
c_centroids_df['centroid_lng'] = c_centroids_df['centroid_lng'].str[1:] 
c_centroids_df['centroid_lat'] = c_centroids_df['centroid_lat'].str[:-1]
c_centroids_df['centroid_lng'] = c_centroids_df['centroid_lng'].astype(float)
c_centroids_df['centroid_lat'] = c_centroids_df['centroid_lat'].astype(float)

# joining centroids to trajectories
trajectory_clusters = csftdf.merge(c_centroids_df, on='cluster_id', how='left')
trajectory_clusters.head()


#%%
trajectory_clusters.to_csv('Output/Clustering/A_20_28_04_descriptivestatistics_binstimedifference_top250_ftdf_150kmh_stops_clusters.csv', index=False)  
