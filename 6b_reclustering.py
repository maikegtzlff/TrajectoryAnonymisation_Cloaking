
#%% import packages and set working directory
import os
import numpy as np
import pandas as pd 
import geopandas as gpd

# set wd
os.chdir('H:/DataProcessing/MovementAnonymisation/Output_041223/trajectories')
#os.chdir('/Users/maikegatzlaff/Desktop/trajectories')
#%%
#%%# load data
cloaked_t2_b200 = pd.read_csv('Output_Cloaking/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_t2_b200.csv')
print(cloaked_t2_b200.cluster.unique())

print(len(cloaked_t2_b200))
print(cloaked_t2_b200.point_id.nunique()== len(cloaked_t2_b200))
print(cloaked_t2_b200.uid.nunique())
print(cloaked_t2_b200.tid.nunique())

cloaked_t2_b200.head()

#%% only interested in stops
cloaked_t2_b200_s = cloaked_t2_b200.dropna(subset=['stop_id'])

print(len(cloaked_t2_b200_s))
print(cloaked_t2_b200_s.point_id.nunique()== len(cloaked_t2_b200_s))
print(cloaked_t2_b200_s.uid.nunique())
print(cloaked_t2_b200_s.tid.nunique())
print(cloaked_t2_b200_s.stop_id.unique())
print(cloaked_t2_b200_s.cluster.unique())

cloaked_t2_b200_s.head()

#%% reduce columns
cloaked_stops = cloaked_t2_b200_s[['uid', 'point_id', 'stop_id','lat', 'lng', 'unix_timestamp', 'cluster', 'cluster_id','proxy_home_work_final', 'sig_rank']]
cloaked_stops.rename(columns={'cluster':'cluster_1', 'cluster_id':'cluster_id_1'}, errors='raise', inplace=True) # rename 1st cluster lavel
cloaked_stops['cloaking_method'] = 'top2_b200'
print(len(cloaked_stops))
print(cloaked_stops['proxy_home_work_final'].unique())
print(cloaked_stops['sig_rank'].min())
cloaked_stops

# get_cluster function requires lat lng columns IN DEGREES (4326)
# haversine requires co-ordinate pairs to be specified in radians, not degrees - https://towardsdatascience.com/lets-do-spatial-clustering-with-dbscan-c3dbfd9fc4d2
# create gdf of trajectory
cloaked_stops_4326 = gpd.GeoDataFrame(
    cloaked_stops, geometry=gpd.points_from_xy(cloaked_stops.lng, cloaked_stops.lat), crs='EPSG:4326'
)
print(cloaked_stops_4326.crs)
print(cloaked_stops_4326.geometry)
cloaked_stops_4326.head()

#%% plot stops after cloaking
cloaked_stops_4326.explore(column='uid', tiles='CartoDB positron', legend=False)

#%% count number of points in remaining clusters and compare to number of points in cluster before cloaking
# number of points in "remaining" clusters must be lower, because they are not detected as clusters anymore.














#%% function for clustering
# based on 
# https://anitagraser.com/2020/01/12/movement-data-in-gis-27-extracting-trip-origin-clusters-from-movingpandas-trajectories/
# based on https://geoffboeing.com/2014/08/clustering-to-reduce-spatial-data-set-size/
# https://scikit-learn.org/stable/auto_examples/cluster/plot_dbscan.html#sphx-glr-auto-examples-cluster-plot-dbscan-py

import numpy as np
from sklearn.cluster import DBSCAN
from geopy.distance import great_circle
from shapely.geometry import MultiPoint

def get_cluster(gdf, radius, min_points): # radius in km
    print('input gdf must be in epsg crs 4326, must have lat and lng columns')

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
    cluster_gdf = gdf
    cluster_gdf['cluster'] = cluster_labels

    return(cluster_gdf)

#%%
#%% columns for empty df
print(cloaked_stops_4326.columns)
#%%
cloaked_stops_clustered = pd.DataFrame(columns = ['uid', 'point_id', 'stop_id', 'lat', 'lng', 'unix_timestamp',
       'cluster_1', 'cluster_id_1', 'proxy_home_work_final', 'sig_rank',
       'cloaking_method', 'geometry'])

# clustering by USER - based on stop points
for i in cloaked_stops_4326.uid.unique():
    print('uid:', i)
    cloaked_stops_4326_u = cloaked_stops_4326.loc[cloaked_stops_4326.uid == i] # subset dataframe for unique user id

    # get clusters for user
    cluster_u = get_cluster(cloaked_stops_4326_u, 0.06, 4) # RADIUS IN KM (60m = 5 meters less than stop detection, based on Lucchini et al. (2021)), min 4 points 
    cloaked_stops_clustered = pd.concat([cloaked_stops_clustered, cluster_u]) # append subdf to df

print(cloaked_stops_clustered.cluster.unique())
cloaked_stops_clustered.head()
