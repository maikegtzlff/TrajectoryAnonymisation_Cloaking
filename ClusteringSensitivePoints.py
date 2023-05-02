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

sftdf.columns.values # for empty dataframe

#%% split df by uid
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
user = trajectory_clusters['uid'].value_counts().idxmax() # most common user id in df
trajectory_clusters_i = trajectory_clusters.loc[trajectory_clusters.uid == user] # subset dataframe for unique user id
trajectory_clusters_i

#%% ranking significance
#%% function for ranking
def get_ranking_points(df): # ranking based on the number of stay points in a cluster
    # calculate stop duraction
    #df['datetime_sftdf_nz_dt'] =  pd.to_datetime(df['datetime_sftdf_nz'], format='%Y-%m-%d %H:%M:%S%f')
    #df['leaving_datetime_sftdf_nz_dt'] =  pd.to_datetime(df['leaving_datetime_sftdf_nz'], format='%Y-%m-%d %H:%M:%S%f')
    #df['stop_duration'] = (df['leaving_datetime_sftdf_nz_dt']-df['datetime_sftdf_nz_dt']).astype('timedelta64[s]')

    # classify data point as day or night
    df['hour'] = df['datetime_sftdf_nz'].str[10:] # remove date
    df['hour'] = df['hour'].str[:-6].astype(int) # remove date
    df['day_night'] = np.where((df['hour'] >= 5) & (df['hour'] < 23), 'day', 'night')

    # count data points by day/ night time occurance by cluster
    df_daynight = df.groupby(['cluster_id', 'day_night']).count()
    df_daynight = df_daynight.reset_index() # to get cluster_id and day_night columns
    df_daynight = df_daynight[['cluster_id', 'day_night', 'uid']].copy() # only keep columns of interest
    df_daynight = df_daynight.rename(columns={'uid': 'n'}) # rename to meaningful column name

    # get cluster label
    df_daynight[['cluster', 'uid_drop']] = df_daynight['cluster_id'].str.split('_', expand=True) # split cluster id
    df_daynight = df_daynight.drop(columns=['uid_drop'])
    df_daynight['cluster'] = pd.to_numeric(df_daynight['cluster'])
    noise_label = df_daynight['cluster'].min() # get noise cluster (either -1 or -1.0)

    # remove noise cluster
    df_daynight_n = df_daynight[df_daynight.cluster != noise_label] 
    df_daynight_n.sort_values('n', ascending=False)

    # check if data frame is empty after removing noise clusters
    if not df_daynight_n.empty:
        # largest day and night time clusters
        df_daynight_n = df_daynight_n.set_index('cluster_id')
        df_top5 = df_daynight_n.groupby(by="day_night")["n"].nlargest(4) # returns 4 highest day and night time clusters
        df_top5 = df_top5.reset_index() # reset index to get hashed_id and say_night columns
        df_top5 = df_top5.rename(columns={"day_night": "cluster_day_night"})

        # get rank
        df_top5 = df_top5.reset_index(names=['rank']) # reset index to get index as rank
        df_top5['rank'] = df_top5['rank'] + 1
        # only interested in the highest ranking night cluster
        df_top5 = df_top5.iloc[0:5] # highest ranked nighttime cluster will always be at index 4 (0-3 for day time clusters, night time clusters begin at index 4)
    
        # add top 5 information to trajectory df
        df_top5i = df.merge(df_top5, on='cluster_id', how='left')

        # only keep data points that are in the top 5 = remove NaNs after join
        df_top5i = df_top5i.fillna(0) 
        df_top5i = df_top5i[df_top5i.cluster_day_night != 0]

        return(df_top5i)

    else:
        print('only noisy clusters')

#%%
trajectory_clusters.columns.values # for empty df

 #%% split df by uid
rnmb_trajectory_clusters = pd.DataFrame(columns = ['nzl', 'uid', 'lat', 'lng', 'unix_timestamp', 'geom',
       'datetime_unix', 'datetime', 'tid', 'datetime_nz_dt', 'week',
       'week_str', 'weeklyactivity_id', 'geometry', 'leaving_datetime',
       'datetime_sftdf_nz', 'leaving_datetime_sftdf_nz', 'cluster',
       'cluster_id', 'centroid']) # empty df

for i in trajectory_clusters.uid.unique():
    print('user id:', i)
    trajectory_clusters_s = trajectory_clusters.loc[trajectory_clusters.uid == i] # subset dataframe for unique user id
    #print(trajectory_clusters_s)

    # get clusters
    ranked_custers = get_ranking_points(trajectory_clusters_s) 
    print(ranked_custers)
    
    rnmb_trajectory_clusters = pd.concat([rnmb_trajectory_clusters, ranked_custers]) # append trajectory_clusters_s to rnmb_trajectory_clusters

#%%
rnmb_trajectory_clusters.head()


#%% export to csv
rnmb_trajectory_clusters.to_csv('Output/Clustering/trajectory_rankedclusters_A_20_28_04.csv', index=False)  
#rnmb_trajectory_clusters = pd.read_csv('Output/Clustering/trajectory_rankedclusters_A_20_28_04.csv') 



#%% RANKING BY TiME SPENT AT LOCATION
#%% function for ranking based on time spent at location
def get_ranking_time(df): # ranking based on the number of stay points in a cluster
    # calculate stop duraction
    df['datetime_sftdf_nz_dt'] =  pd.to_datetime(df['datetime_sftdf_nz'], format='%Y-%m-%d %H:%M:%S%f')
    df['leaving_datetime_sftdf_nz_dt'] =  pd.to_datetime(df['leaving_datetime_sftdf_nz'], format='%Y-%m-%d %H:%M:%S%f')
    df['stop_duration'] = (df['leaving_datetime_sftdf_nz_dt']-df['datetime_sftdf_nz_dt']).astype('timedelta64[s]')

    # classify data point as day or night
    df['hour'] = df['datetime_sftdf_nz'].str[10:] # remove date
    df['hour'] = df['hour'].str[:-6].astype(int) # remove date
    df['day_night'] = np.where((df['hour'] >= 5) & (df['hour'] < 23), 'day', 'night')

    # remove noisy clusters
    noise_label = df.cluster.min()
    df_daynight_n = df[df.cluster != noise_label] 

    # check if data frame is empty after removing noise clusters
    if not df_daynight_n.empty:
        # find clusters with longest stop durations (by day/night)
        df_daynight_time = df.set_index('cluster_id') # get info on cluster id
        df_top5 = df_daynight_time.groupby(by="day_night")["stop_duration"].nlargest(4) # returns 4 highest day and night time clusters
        df_top5 = df_top5.reset_index() # reset index to get hashed_id and day_night columns
        df_top5 = df_top5.rename(columns={"day_night": "cluster_day_night"})

        # only interested in the highest ranking night cluster
        df_top5 = df_top5.iloc[0:5] # highest ranked nighttime cluster will always be at index 4 (0-3 for day time clusters, night time clusters begin at index 4)
        # get rank
        df_top5 = df_top5.sort_values('stop_duration', ascending=False)
        df_top5 = df_top5.reset_index(drop=True) # reset index to get order
        df_top5 = df_top5.reset_index(names=['rank']) # reset index to get index as rank
        df_top5['rank'] = df_top5['rank'] + 1 # because index starts at 0
        df_top5 = df_top5.rename(columns={"stop_duration": "stop_duration_cluster"}) # longest stop duration in cluster, used for ranking

        # add top 5 information to trajectory df
        df_top5i = df.merge(df_top5, on='cluster_id', how='left')

        # only keep data points that are in the top 5 = remove NaNs after join
        df_top5i = df_top5i.fillna(0) 
        df_top5i = df_top5i[df_top5i.cluster_day_night != 0]

        return(df_top5i)

    else:
        print('only noisy clusters')

#%% get stop-duration based ranking by uid
trajectory_clusters.columns.values # for empty df

 #%% split df by uid
rstpd_trajectory_clusters = pd.DataFrame(columns = ['nzl', 'uid', 'lat', 'lng', 'unix_timestamp', 'geom',
       'datetime_unix', 'datetime', 'tid', 'datetime_nz_dt', 'week',
       'week_str', 'weeklyactivity_id', 'geometry', 'leaving_datetime',
       'datetime_sftdf_nz', 'leaving_datetime_sftdf_nz', 'cluster',
       'cluster_id', 'centroid']) # empty df

for i in trajectory_clusters.uid.unique():
    print('user id:', i)
    trajectory_clusters_s = trajectory_clusters.loc[trajectory_clusters.uid == i] # subset dataframe for unique user id
    #print(trajectory_clusters_s)

    # get clusters
    ranked_custers = get_ranking_time(trajectory_clusters_s) 
    #print(ranked_custers)
    
    rstpd_trajectory_clusters = pd.concat([rstpd_trajectory_clusters, ranked_custers]) # append trajectory_clusters_s to rnmb_trajectory_clusters

#%%
rstpd_trajectory_clusters





# %%
#%% combined ranking: 50/50 based on time spent at location and frequency of visits

def get_ranking(df):
    # prep data
    # classify data point as day or night
    df['hour'] = df['datetime_sftdf_nz'].str[10:] # remove date
    df['hour'] = df['hour'].str[:-6].astype(int) # remove date
    df['day_night'] = np.where((df['hour'] >= 5) & (df['hour'] < 23), 'day', 'night')

    # get cluster labels
    df[['cluster', 'uid_drop']] = df['cluster_id'].str.split('_', expand=True) # split cluster id
    df = df.drop(columns=['uid_drop'])
    df['cluster'] = pd.to_numeric(df['cluster'])

    # remove noisy clusters
    noise_label = df['cluster'].min() # get noise cluster (either -1 or -1.0)
    df_n = df[df.cluster != noise_label] 

    # check if data frame is empty after removing noise clusters
    if not df_daynight_n.empty:
        # get number of points by cluster
        df_daynight_n = df_n.groupby(['cluster_id', 'day_night']).count()
        df_daynight_n = df_daynight_n.reset_index() # to get cluster_id and day_night columns
        df_daynight_n = df_daynight_n[['cluster_id', 'day_night', 'uid']].copy() # only keep columns of interest
        df_daynight_n = df_daynight_n.rename(columns={'uid': 'n'}) # rename to meaningful column name

        # largest day and night time clusters
        df_daynight_n = df_daynight_n.set_index('cluster_id')
        df_top5 = df_daynight_n.groupby(by="day_night")["n"].nlargest(4) # returns 4 highest day and night time clusters
        df_top5 = df_top5.reset_index() # reset index to get hashed_id and say_night columns
        df_top5 = df_top5.rename(columns={"day_night": "cluster_day_night"})

        # get rank
        df_top5 = df_top5.reset_index(names=['rank_points']) # reset index to get index as rank
        df_top5['rank_points'] = df_top5['rank_points'] + 1
        # only interested in the highest ranking night cluster
        df_top5 = df_top5.iloc[0:5] # highest ranked nighttime cluster will always be at index 4 (0-3 for day time clusters, night time clusters begin at index 4)
    
        # add top 5 information to trajectory df
        df_top5_p = df_n.merge(df_top5, on='cluster_id', how='left')
  


        # get time spent at cluster
        # calculate stop duraction
        df_top5_p['datetime_sftdf_nz_dt'] =  pd.to_datetime(df_top5_p['datetime_sftdf_nz'], format='%Y-%m-%d %H:%M:%S%f')
        df_top5_p['leaving_datetime_sftdf_nz_dt'] =  pd.to_datetime(df_top5_p['leaving_datetime_sftdf_nz'], format='%Y-%m-%d %H:%M:%S%f')
        df_top5_p['stop_duration'] = (df_top5_p['leaving_datetime_sftdf_nz_dt']-df_top5_p['datetime_sftdf_nz_dt']).astype('timedelta64[s]')

        # find clusters with longest stop durations (by day/night)
        df_daynight_time = df_top5_p.set_index('cluster_id') # get info on cluster id
        df_top5_pt = df_daynight_time.groupby(by="day_night")["stop_duration"].nlargest(4) # returns 4 highest day and night time clusters
        df_top5_pt = df_top5_pt.reset_index() # reset index to get hashed_id and day_night columns
        df_top5_pt = df_top5_pt.rename(columns={"day_night": "cluster_day_night"})

        # only interested in the highest ranking night cluster
        df_top5_pt = df_top5_pt.iloc[0:5] # highest ranked nighttime cluster will always be at index 4 (0-3 for day time clusters, night time clusters begin at index 4)
        # get rank
        df_top5_pt = df_top5_pt.sort_values('stop_duration', ascending=False)
        df_top5_pt = df_top5_pt.reset_index(drop=True) # reset index to get order
        df_top5_pt = df_top5_pt.reset_index(names=['rank_time']) # reset index to get index as rank
        df_top5_pt['rank_time'] = df_top5_pt['rank_time'] + 1 # because index starts at 0
        df_top5_pt = df_top5_pt.rename(columns={"stop_duration": "stop_duration_cluster"}) # longest stop duration in cluster, used for ranking

        # add top 5 information to trajectory df
        df_top5_r = df_top5_p.merge(df_top5_pt, on='cluster_id', how='left')



        # weight 50/50 to get ranking
        # ranking value = 0.5 * number of points in cluster + 0.5 * time spent at cluster 
        df_top5_r['rank_5050'] = 0.5*df_top5_r['rank_points'] + 0.5*df_top5_r['rank_time'] 
        #print(df_top5_r.rank_5050.unique()) # ranks: 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5

        # only interested in the top 5 ranks
        df_top5_r = df_top5_r.fillna(0) 
        df_top5_r = df_top5_r[df_top5_r.rank_5050 != 0]
        
        return(df_top5_r)

    else:
        print('only noisy clusters')




#%% get ranking by uid
trajectory_clusters.columns.values # for empty df

 #%% split df by uid
r_trajectory_clusters = pd.DataFrame(columns = ['nzl', 'uid', 'lat', 'lng', 'unix_timestamp', 'geom',
       'datetime_unix', 'datetime', 'tid', 'datetime_nz_dt', 'week',
       'week_str', 'weeklyactivity_id', 'geometry', 'leaving_datetime',
       'datetime_sftdf_nz', 'leaving_datetime_sftdf_nz', 'cluster',
       'cluster_id', 'centroid']) # empty df

for i in trajectory_clusters.uid.unique():
    print('user id:', i)
    trajectory_clusters_s = trajectory_clusters.loc[trajectory_clusters.uid == i] # subset dataframe for unique user id
    #print(trajectory_clusters_s)

    # get clusters
    ranked_custers = get_ranking(trajectory_clusters_s) 
    #print(ranked_custers)
    
    r_trajectory_clusters = pd.concat([r_trajectory_clusters, ranked_custers]) # append trajectory_clusters_s to rnmb_trajectory_clusters

#%%
r_trajectory_clusters
# %% test rank by frequency (points)
print("ranks by frequency ", r_trajectory_clusters.rank_points.unique())
print("ranks by time spent at location ", r_trajectory_clusters.rank_time vf.unique())

