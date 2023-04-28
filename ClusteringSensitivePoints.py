# %% load libraries and set wd
import pandas as pd
import geopandas as gpd
import matplotlib as plt
import numpy as np

import os

# set working directory
os.chdir('H:/DataProcessing/MovementAnonymisation/')
os.getcwd()



#%% load data and transform to NZGD200
df_filtered = pd.read_csv('Output/Filtering/A_20_28_04_top250_over70ppw.csv') 

# df to gdf
gdf = gpd.GeoDataFrame(
    df_filtered, geometry=gpd.points_from_xy(df_filtered.longitude, df_filtered.latitude))

gdf = gdf.set_crs(4167, allow_override=True)
gdf.crs

print(len(gdf))
gdf.plot()



#%% preprocessing: stop detection in skmob
## create trajectories (TrajDaTaFrame in Scikit)
import skmob
#tdf = skmob.TrajDataFrame(gdf, latitude='latitude', longitude = 'longitude', datetime='datetime_nz', user_id='hashed_id', trajectory_id='trajectory_id', crs={'init':'epsg:4167'}) 
tdf = skmob.TrajDataFrame(gdf, latitude='latitude', longitude = 'longitude', datetime='unix_timestamp', user_id='hashed_id', trajectory_id='trajectory_id', timestamp=True, crs={'init':'epsg:4167'}) 

print('number of users: ', len(tdf.uid.unique()))
print('number of trajectories: ', len(tdf.tid.unique()))


## noise filtering

from skmob.preprocessing import filtering
# filter out all points with a speed (in km/h) from the previous point higher than 500 km/h
ftdf = filtering.filter(tdf, max_speed_kmh=500.)
print(ftdf.parameters)

n_deleted_points = len(tdf) - len(ftdf) # number of deleted points
print('points deleted:', n_deleted_points)

# counting points per user per week
wcount = ftdf.groupby(["uid", "week"]).count()
print('minimum points per user per week after noise filtering:', wcount['datetime_nz_dt'].min())
wcount.sort_values(by=['datetime_nz_dt'])

## stop detection after noise filtering
# stops within 0.5km and 20 minutes
from skmob.preprocessing import detection
sftdf = detection.stay_locations(ftdf, stop_radius_factor=0.5, minutes_for_a_stop=20.0, spatial_radius_km=0.2, leaving_time=True)
sftdf.head()
sftdf = sftdf.drop(columns=['Unnamed: 0'])

print('Points of the original filtered trajectory:\t%s'%len(ftdf))
print('Points of stops:\t\t\t%s'%len(sftdf))
len(sftdf.index)

# visualising stops for all users
#m = sftdf.plot_trajectory(max_users=250, start_end_markers=False)
#sftdf.plot_stops(max_users=250, map_f=m)


#%% export as csv
sftdf = pd.DataFrame(sftdf)
sftdf.to_csv('Output/Clustering/StopDetection/trajectory_stops_A_20_28_04.csv', index=False)  
##### CHANGING TIME ZONE TO AUCKLAND IN R #####


#%% CLUSTERING per user (maximum radius 100m, minimum points 5)


#%% minimum and maximum number of stops
# counting points per user per week
#wcount = sftdf.groupby(["uid", "week"]).count()
#wcount = wcount.reset_index() # reset index to get hashed_id column

#print('number of users in sample: ', wcount['uid'].nunique())
#print('minimum number of stops per user per week:', wcount['datetime_nz_dt'].min())
#print('maximum number stops per user per week:', wcount['datetime_nz_dt'].max())
#print('median number of stops per user per week:', wcount['datetime_nz_dt'].median())
#print('mean number of stops per user per week:', wcount['datetime_nz_dt'].mean())
#print('number of users with more than 70 stay points per week', len(wcount[wcount["datetime_nz_dt"]>= 70])) # not unique users
#print('number of users with more than 5 stay points per week', len(wcount[wcount["datetime_nz_dt"]>= 5])) # not unique users, as only 250 unique users 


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



#%% load data with correct time zone
sftdf =  pd.read_csv('Output/Clustering/StopDetection/trajectory_stops_tz_A_20_28_04.csv')
#sftdf = gpd.GeoDataFrame(sftdf, crs='epsg:4167') # convert df to gdf
sftdf = sftdf.drop(columns=['X'])

sftdf.columns.values

#%% split df by uid
# based on Psiodom Sep 25, 2017
# https://stackoverflow.com/questions/46411031/create-subsets-in-a-loop-according-to-a-column-values-in-pandas-dataframe


csftdf = pd.DataFrame(columns = ['nzl', 'uid', 'lat', 'lng', 'unix_timestamp', 'geom',
       'datetime_unix', 'datetime', 'tid', 'datetime_nz_dt', 'week',
       'week_str', 'weeklyactivity_id', 'geometry', 'leaving_datetime',
       'datetime_sftdf_nz', 'leaving_datetime_sftdf_nz']) # empty df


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



#%% CLUSTER CENTROIDS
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
    # c_centroid = shapely.geometry.MultiPoint(gdf.geometry).centroid.xy # runs much longer
    c_array = np.stack([group.lng, group.lat], axis=1)
    print(c_array) # array of xy of cluster points
    c_centroid = (MultiPoint(c_array).centroid.x, MultiPoint(c_array).centroid.y)
    print('centroid of cluster:', c_centroid)
    
    c_centroids.append((key , c_centroid)) # save centroid and cluster number to list
    
# list to df
c_centroids_df = pd.DataFrame(c_centroids, columns=['cluster_id', 'centroid'])
c_centroids_df
# joining centroids to trajectories
trajectory_clusters = csftdf.merge(c_centroids_df, on='cluster_id', how='left')
trajectory_clusters.head()



#%% saving data
print(os.getcwd())
trajectory_clusters.to_csv('Output/Clustering/trajectory_clusters_A_20_28_04.csv', index=False)  






#%% RANKING SIGNIFICANCE OF CLUSTERS
#%% load data
#trajectory_clusters = pd.read_csv('Output/Clustering/trajectory_clusters_A_20_28_04.csv') 
#trajectory_clusters = trajectory_clusters.drop(columns=['Unnamed: 0'])


#%% ranking significance
# calculate stop duraction
trajectory_clusters['datetime_sftdf_nz_dt'] =  pd.to_datetime(trajectory_clusters['datetime_sftdf_nz'], format='%Y-%m-%d %H:%M:%S%f')
trajectory_clusters['leaving_datetime_sftdf_nz_dt'] =  pd.to_datetime(trajectory_clusters['leaving_datetime_sftdf_nz'], format='%Y-%m-%d %H:%M:%S%f')
trajectory_clusters['stop_duration_sec'] = (trajectory_clusters['leaving_datetime_sftdf_nz_dt']-trajectory_clusters['datetime_sftdf_nz_dt']).astype('timedelta64[s]')

# class as night time (23 to 5 ) or day time (5 to 23) based on stop start time
# trajectory_clusters['Time'] = pd.to_datetime(trajectory_clusters['datetime_nz_dt']).dt.time
trajectory_clusters['hour'] = trajectory_clusters['datetime_sftdf_nz'].str[10:] # remove date
trajectory_clusters['hour'] = trajectory_clusters['hour'].str[:-6].astype(int) # remove date
trajectory_clusters['day_night'] = np.where((trajectory_clusters['hour'] >= 5) & (trajectory_clusters['hour'] < 23), 'day', 'night')

trajectory_clusters.head()


#%%
# count data points by day/ night time occurance by cluster
trajectory_clusters_daynight = trajectory_clusters.groupby(['cluster_id', 'day_night']).count()
trajectory_clusters_daynight = trajectory_clusters_daynight.reset_index() # to get cluster_id and day_night columns
trajectory_clusters_daynight = trajectory_clusters_daynight[['cluster_id', 'day_night', 'uid']].copy() # only keep columns of interest
trajectory_clusters_daynight = trajectory_clusters_daynight.rename(columns={'uid': 'n'}) # rename to meaningful column name

# get cluster label
trajectory_clusters_daynight[['cluster', 'uid_drop']] = trajectory_clusters_daynight['cluster_id'].str.split('_', expand=True) # split cluster id
trajectory_clusters_daynight = trajectory_clusters_daynight.drop(columns=['uid_drop'])
trajectory_clusters_daynight['cluster'] = pd.to_numeric(trajectory_clusters_daynight['cluster'])
noise_label = trajectory_clusters_daynight['cluster'].min() # get noise cluster (either -1 or -1.0)

# remove noise cluster
trajectory_clusters_daynight_n = trajectory_clusters_daynight[trajectory_clusters_daynight.cluster != noise_label] 
trajectory_clusters_daynight_n.sort_values('n', ascending=False)

#check some day/night cluster assignments
#trajectory_clusters_daynight.head()
#trajectory_clusters.loc[(trajectory_clusters['cluster_id'] == '-1.0_05001957978e7d64c4c542c191feb5e9d5365a13') & (trajectory_clusters['day_night'] == 'night')]

# largest day and night time clusters
trajectory_clusters_daynight_n = trajectory_clusters_daynight_n.set_index('cluster_id')
trajectory_clusters_top10 = trajectory_clusters_daynight_n.groupby(by="day_night")["n"].nlargest(5) 
trajectory_clusters_top10 = trajectory_clusters_top10.reset_index() # reset index to get hashed_id and say_night columns
trajectory_clusters_top10 = trajectory_clusters_top10.rename(columns={"day_night": "cluster_day_night"})

# get rank
trajectory_clusters_top10 = trajectory_clusters_top10.reset_index() # reset index to get hashed_id and say_night columns
trajectory_clusters_top10 = trajectory_clusters_top10.rename(columns={"index": "rank"})
trajectory_clusters_top10['rank'] = trajectory_clusters_top10['rank'] + 1

trajectory_clusters_top10



#%%
# add top 10 information to trajectory df
trajectory_clusters_top10i = trajectory_clusters.merge(trajectory_clusters_top10, on='cluster_id', how='left')

# only keep data points that are in the top 10 = remove NaNs after join
trajectory_clusters_top10i = trajectory_clusters_top10i.fillna(0) 
trajectory_clusters_top10i = trajectory_clusters_top10i[trajectory_clusters_top10i.cluster_day_night != 0]

trajectory_clusters_top10i.head()



#%% export to csv
trajectory_clusters_top10i.to_csv('Output/Clustering/trajectory_rankedclusters_A_20_28_04.csv', index=False)  





