
#%% import packages and set working directory
import os
import numpy as np
import pandas as pd 
import geopandas as gpd

# set wd
os.chdir('H:/DataProcessing/MovementAnonymisation/')
#os.chdir('/Users/maikegatzlaff/Desktop/trajectories')
#%%
#%%# load data
cloaked_t2_b200 = pd.read_csv('Output_141223/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_t2_b100.csv')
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
cloaked_t2_b200_s.rename(columns={'cluster':'cluster_1', 'cluster_id':'cluster_id_1'}, errors='raise', inplace=True) # rename 1st cluster lavel
cloaked_t2_b200_s['cloaking_method'] = 'top2_b200'

# get_cluster function requires lat lng columns IN DEGREES (4326)
# haversine requires co-ordinate pairs to be specified in radians, not degrees - https://towardsdatascience.com/lets-do-spatial-clustering-with-dbscan-c3dbfd9fc4d2
# create gdf of trajectory
cloaked_stops_4326 = gpd.GeoDataFrame(
    cloaked_t2_b200_s, geometry=gpd.points_from_xy(cloaked_t2_b200_s.lng, cloaked_t2_b200_s.lat), crs='EPSG:4326'
)
print(cloaked_stops_4326.crs)
print(cloaked_stops_4326.geometry)
cloaked_stops_4326.head()

#%% plot stops after cloaking
#cloaked_stops_4326.explore(column='uid', tiles='CartoDB positron', legend=False)

#%% count number of points in remaining clusters and compare to number of points in cluster before cloaking
# number of points in "remaining" clusters must be lower, because they are not detected as clusters anymore.
print(cloaked_stops_4326.cluster_1.unique())
cloaked_stops_4326_n = cloaked_stops_4326.groupby(['cluster_id_1'])['point_id'].count().reset_index()
cloaked_stops_4326_n.rename(columns={'point_id':'n_points'}, errors='raise', inplace=True)
cloaked_stops_4326_n.n_points.max() # only one point in original clusters left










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
cloaked_stops_clustered = pd.DataFrame(columns = ['nzl', 'uid', 'lat', 'lng', 'unix_timestamp', 'geom', 'datetime_gmt',
       'datetime_gmt_tz', 'datetime_akl_tz', 'date', 'tid', 'point_id',
       'tpts_u_raw', 'datetime', 'geometry', 'radius_of_gyration_u_km',
       'tpts_u', 'tpts_t', 't_si', 't_l_m', 'traj_sampling_s',
       'traj_length_km', 'u_min_traj_sampling_s', 'u_min_traj_length_km',
       'u_max_traj_sampling_s', 'u_max_traj_length_km',
       'u_median_traj_sampling_s', 'u_median_traj_length_km',
       'tid_sampling_rate_u60s', 'tid_sampling_rate_u10s',
       'tid_sampling_rate_u30s', 'tid_sampling_rate_u5s',
       'tid_traj_length_km_u105km', 'tid_traj_length_km_u50km',
       'tid_traj_length_km_u25km', 'tid_traj_length_km_u10km',
       'tid_traj_length_km_u5km', 'tid_traj_length_km_u1km',
       'datetime_akl_tz_dt', 'geom_staypoint', 'stop_id',
       'geom_stop_median_loc', 'stop_start', 'stop_end', 'stop_duration_s',
       'cluster_1', 'cluster_id_1', 'centroid', 'centroid_lng', 'centroid_lat',
       'hour', 'day', 'n_weekly_visits', 'pot_loc', 'c_sum_stop_duration_s',
       'proxy_home_work', 'proxy_home_work_final', 'time_cluster',
       'freq_stops_cluster', 'sig_rank', 'uid_rank',
       'num_of_clusters_assigned_rank', 'num_of_clusters_by_uid', 'sigloc5',
       'sigloc10', 'rank_5050', 'cloaking_method'])

# clustering by USER - based on stop points
for i in cloaked_stops_4326.uid.unique():
    print('uid:', i)
    cloaked_stops_4326_u = cloaked_stops_4326.loc[cloaked_stops_4326.uid == i] # subset dataframe for unique user id

    # get clusters for user
    cluster_u = get_cluster(cloaked_stops_4326_u, 0.06, 4) # RADIUS IN KM (60m = 5 meters less than stop detection, based on Lucchini et al. (2021)), min 4 points 
    cloaked_stops_clustered = pd.concat([cloaked_stops_clustered, cluster_u]) # append subdf to df

print(cloaked_stops_clustered.cluster.unique())
cloaked_stops_clustered.head()

#%% add cluster_id
cloaked_stops_clustered['cluster_id']= cloaked_stops_clustered['cluster'].astype('str') + '_' + cloaked_stops_clustered['uid'].astype('str') 
cloaked_stops_clustered

#%%
cloaked_stops_clustered.to_csv('Output_141223/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_t2_b100_reclustered.csv', index=False)  
