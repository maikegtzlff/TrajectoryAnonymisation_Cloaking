#%% load libraries and set wd
import os
import pandas as pd
import geopandas as gpd
import numpy as np

import skmob


# set working directory
os.chdir('H:/DataProcessing/MovementAnonymisation/')
os.getcwd()


# %% load data
df = pd.read_csv('raw_data/top250users/A_20_28_04_top250.csv') 
df = df.rename(columns={'datetime': 'datetime_unix'})
df.head()



#%% creating trajectory ids and point_ids
# remove hours from datetime, stroing dates as string, removing "-" from dates
# combining dates and hashed_id
df = df.drop_duplicates() # removing duplicate rows
df['trajectory_id'] = pd.to_datetime(df['datetime_nz']).dt.date.astype(str).str.replace(r'-', '') + '_' + df['hashed_id'] # one user and one day = one trajectory
df['point_id'] = df['unix_timestamp'].astype(str) + '_' + df['hashed_id'] + '_' + df['latitude'].astype(str) + '_' + df['longitude'].astype(str) # unique point id for every use, assumption user has only one point per second
print(df.shape[0])
print(df.point_id.nunique()) # same as df length
df.head()

#%% NOISE FILTERING in skmob
gdf_4326 = gpd.GeoDataFrame(
    df, geometry=gpd.points_from_xy(df.longitude, df.latitude), crs='EPSG:4326'
)
#%%
#gdf_2193 = gdf_4326.to_crs(2193)
#print(gdf_2193.crs)
#gdf_2193.geometry

#%% preprocessing: create trajectories (TrajDaTaFrame in skmob)
tdf_4326 = skmob.TrajDataFrame(gdf_4326, latitude='latitude', longitude = 'longitude', datetime='datetime_nz', user_id='hashed_id', trajectory_id='trajectory_id', crs={'init':'epsg:4326'}) 
print(tdf_4326.crs)
print(tdf_4326.geometry)
tdf_4326.head()

#%% noise filtering
from skmob.preprocessing import filtering
# filter out all points with a speed (in km/h) from the previous point higher than 150 km/h - double the speed limit
ftdf = filtering.filter(tdf_4326, max_speed_kmh=150)
print(ftdf.parameters)

n_deleted_points = len(tdf_4326) - len(ftdf) # number of deleted points
print('points deleted:', n_deleted_points) # 303,728 in skmob vs 306,076 manually
print('points after noise filtering (max speed = 150 km/h) sample:', len(ftdf)) # after skmob noise filtering manually: 2746628 skmob: 2754119
print(ftdf.crs)
#%% 
ftdf.to_csv('Output_210623/preprocessing/A_20_28_04_top250_ftdf_150kmh_noisefiltered.csv', index=False)



#%% removing users with less than 70 points
pt_count = ftdf.groupby(['uid']).count()
print(pt_count.median())
pt_count.describe()



#%% calculate SAMPLING RATE - time between consecutive trajectory points 
#%% time intervals between trajectory points
# order trajectory points by user and timestamp - interested in calculating the difference between consecutive points by user
akl_s = ftdf.sort_values(by=['uid', 'unix_timestamp'], ascending = [True, True])
# calculate difference between timestamps between rows
akl_td = akl_s
akl_td['time_diff_s'] = akl_td['unix_timestamp'].diff() # difference in seconds, because timestamp information is in seconds (unix)
# find duplicate hashed_id, to locate the change to a different hashed_id
akl_td['hashed_id_d'] = akl_td.uid.duplicated()
# False = first time this value appears, not a duplicate
# False identifies the first point of a user in the data set
# True = duplicate value
# "not interested" in False, as this is is the first point of a user, there cannot be a time difference to a previous point
# change time difference to NaN for the first point of every user
# difference between trajectory points is only valid for the same user, therefore replace invalid time differences with NaN
akl_td['sampling_rate_s'] = np.where(akl_td['hashed_id_d']==False, np.NaN, akl_td['time_diff_s'])
print(akl_td.head())
akl_td.drop(columns=['time_diff_s', 'hashed_id_d'], inplace=True)
akl_td
#%%
min_td = akl_td.sampling_rate_s.min() # 0
len(akl_td[akl_td['sampling_rate_s'] == min_td]) # 219 trajectory points with 0 seconds to previous trajectory point 

#%% get median sampling rate by user
median_samplingr = akl_td.groupby(['uid'])['sampling_rate_s'].median()
median_samplingr_df = median_samplingr.to_frame()
median_samplingr_df.reset_index(inplace=True)
median_samplingr_df.rename(columns={'sampling_rate_s': 'u_median_samplingr_s'}, inplace =True)
# add median sampling rate to trajectories
print(akl_td.shape[0])
print(median_samplingr_df.shape[0])
akl = akl_td.merge(median_samplingr_df, left_on='uid', right_on='uid')
print(akl_td.shape[0]-akl.shape[0])
# add a column to keep nz datetime
akl['datetime_nz'] = akl['datetime']
print(akl.crs)
akl.head()

#%%
akl.to_csv('Output_210623/preprocessing/A_20_28_04_top250_nf150km_samplingrate.csv', index=False)



#%% STOP DETECTION IN SKMOB in epsg 4326
# stops within 0.5km and 20 minutes
from skmob.preprocessing import detection
sftdf_4326 = detection.stay_locations(akl, stop_radius_factor=0.5, minutes_for_a_stop=20.0, spatial_radius_km=0.2, leaving_time=True)
sftdf_4326.rename(columns={'datetime': 'datetime_skmob_sftdf'}, inplace=True)
print('Number of points of the original filtered trajectory:\t%s'%len(akl)) # 878,974
print('Number of points representing a stop:\t\t\t%s'%len(sftdf_4326)) # 6419
print(len(sftdf_4326.index))
print(sftdf_4326.crs)
sftdf_4326.head() # df of STOPS ONLY, changes datetime column

#%%
sftdf_4326.to_csv('Output_210623/preprocessing/stops_A_20_28_04_top250_nf150km_samplingrate.csv', index=False)


#%% CLUSTERING STOPS
#%% function for clustering
# based on 
# https://anitagraser.com/2020/01/12/movement-data-in-gis-27-extracting-trip-origin-clusters-from-movingpandas-trajectories/
# based on https://geoffboeing.com/2014/08/clustering-to-reduce-spatial-data-set-size/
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

#%% load stops to set crs to 2193
# loading stops from csv
sftdf_4326_df = pd.read_csv('Output_210623/preprocessing/stops_A_20_28_04_top250_nf150km_samplingrate.csv') 
sftdf_4326_df['dateime_nz_dt'] = pd.to_datetime(sftdf_4326_df['datetime_nz'])
sftdf_4326_df.dtypes
# creating gdf
sftdf_4326_gdf = gpd.GeoDataFrame(
    sftdf_4326_df, geometry=gpd.points_from_xy(sftdf_4326_df.lng, sftdf_4326_df.lat), crs='EPSG:4326'
)
print(sftdf_4326_gdf.crs)
print(sftdf_4326_gdf.geometry)
# setting crs to 2193
sftdf_2193_gdf = sftdf_4326_gdf.to_crs(2193)
print(sftdf_2193_gdf.crs)
print(sftdf_2193_gdf.geometry)


#%%
sftdf_2193_gdf.columns.values # for empty dataframe

#%% clustering

# split df by uid
csftdf = pd.DataFrame(columns = ['nzl', 'uid', 'lat', 'lng', 'unix_timestamp', 'geom',
       'datetime_unix', 'datetime_skmob_sftdf', 'tid', 'point_id',
       'geometry', 'sampling_rate_s', 'u_median_samplingr_s',
       'datetime_nz', 'leaving_datetime', 'dateime_nz_dt']) # empty df

# clustering by user
for i in sftdf_2193_gdf.uid.unique():
    print('user id:', i)
    sftdf_s_2193 = sftdf_2193_gdf.loc[sftdf_2193_gdf.uid == i] # subset dataframe for unique user id
    # print(sftdf_s)

    # get clusters
    get_cluster(sftdf_s_2193, 0.1, 5) # sftdf_s now has column for cluster information
    #print(type(sftdf_s)) # <class 'skmob.core.trajectorydataframe.TrajDataFrame'>
    #print(sftdf_s)

    csftdf = pd.concat([csftdf,sftdf_s_2193]) # append subdf to df

# cluster id will not be unique in full dataset: # create unique cluster id per uid
csftdf['cluster_id'] = csftdf['cluster'].astype(str) + '_' + csftdf['uid']

print(type(csftdf)) # outputs a df, has no crs
print(csftdf.shape[0]) # 6419
csftdf.head()
#%%
csftdf.to_csv('Output_210623/preprocessing/clustered_stops_A_20_28_04_top250_ftdf_150kmh_noisefiltered.csv', index=False)

#%% get CLUSTER CENTROIDS
import shapely
from shapely.geometry import MultiPoint

# grouping stay points by cluster
grouped_stops = csftdf.groupby('cluster_id')

c_centroids = [] # empty list

# Iterate over the grouped object (cluster)
for key, group in grouped_stops:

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

# c_centroids_df: cluster_id, centroid, centroid_lng_centroid_lat

#%% joining centroids to stops
csftdf_c = csftdf.merge(c_centroids_df, on='cluster_id')
print(c_centroids_df.shape[0]) # 554 centroids
print(csftdf.shape[0]) # 6419 clustered stop points
print(csftdf.cluster_id.nunique()) # 554 centroid ids
print(csftdf_c.shape[0]) # 6419 clustered stop points with centroid information
csftdf_c.head()
#%%
csftdf_c.rename(columns={'datime_nz_dt': 'datetime_nz_dt'}, inplace=True) 


#%%
csftdf_c.to_csv('Output_210623/preprocessing/CentoidCluster_A_20_28_04_top250_ftdf_150kmh_noisefiltered.csv', index=False)



#%% ranking significance of clusters
#%% combined ranking: 50/50 based on time spent at location and frequency of visits
def get_ranking(df):
    """
    Ranks clusters by significane based on:
    * 50% frequency of stops, 50% time spent at location 
    * the four highest ranking day time locations and the highest ranking night time location (as a proxy for home locations)
    """

    # prep data
    # classify data point as day or night
    df['hour'] = df['datetime_nz_dt'].dt.hour
    df['day_night'] = np.where((df['hour'] >= 5) & (df['hour'] < 23), 'day', 'night')

    # get cluster labels
    df[['cluster', 'uid_drop']] = df['cluster_id'].str.split('_', expand=True) # split cluster id
    df = df.drop(columns=['uid_drop'])
    df['cluster'] = pd.to_numeric(df['cluster'])

    # remove noisy clusters
    noise_label = df['cluster'].min() # get noise cluster (either -1 or -1.0)
    df_n = df[df.cluster != noise_label] 

    print('added date/night info to df and removed noise')

    # check if data frame is empty after removing noise clusters
    if not df_n.empty:
        print('ranking by frequency')

        # RANKING BY FREQUENCY
        # get number of points by cluster
        df_count = df_n.groupby(['cluster_id', 'day_night']).count()
        df_count_id = df_count.reset_index() # to get cluster_id and day_night columns  
        df_count_i = df_count_id[['cluster_id', 'day_night', 'uid']].copy() # only keep columns of interest
        df_count_i = df_count_i.rename(columns={'uid': 'n_pntsclstr'}) # rename to meaningful column name
        print('got number of points by cluster')


        # largest day and night time clusters
        df_count_i_id = df_count_i.set_index('cluster_id')
        df_count_dn = df_count_i_id.groupby(by='day_night')['n_pntsclstr'].nlargest(4) # returns 4 highest day and night time clusters
        df_count_dn_id = df_count_dn.reset_index() # reset index to get cluster_id and day_night columns
        df_count_dn_id = df_count_dn_id.rename(columns={"day_night": "cluster_day_night_count"})
        print('got largest day/night cluster')


        # get rank
        df_count_dn_rank = df_count_dn_id.reset_index(names=['rank_points']) # reset index to get index as rank
        df_count_dn_rank['rank_points'] = df_count_dn_rank['rank_points'] + 1
        print('got rank by points')


        # only interested in the highest ranking night cluster
        df_count_dn_top5 = df_count_dn_rank.iloc[0:5] # highest ranked nighttime cluster will always be at index 4 (0-3 for day time clusters, night time clusters begin at index 4)
        print('got top 5 ranks by points')


        # check for data points that have been assigned two different ranks and only keep the highest rank
        df_count_dn_top5_duplicates = df_count_dn_top5
        # find duplicate cluster_id's
        df_count_dn_top5_duplicates['rank_mulitple'] = df_count_dn_top5_duplicates.cluster_id.duplicated() # clusters are sorted by rank, and we want to keep the highest rank. therefore the lower rank should be classed as duplicate. If we were interested in all occurances of the duplicate cluster_id we could set the parameter to keep=False
        df_count_dn_top5_duplicates_id = df_count_dn_top5_duplicates.loc[df_count_dn_top5_duplicates['rank_mulitple'] == True, 'cluster_id']
        night_list = df_count_dn_top5_duplicates_id.values.tolist()
        df_count_dn_top5_duplicates["night_points"] = np.where(df_count_dn_top5_duplicates['cluster_id'].isin(night_list), "highest night rank", "other")
        # update cluster_day_night column to day & night for home location?
        # drop the lower rank
        df_count_dn_top5_tidy = df_count_dn_top5_duplicates.loc[df_count_dn_top5_duplicates['rank_mulitple'] == False ]
        df_count_dn_top5_tidy = df_count_dn_top5_tidy.drop(columns=['rank_mulitple']) 
        print('removed duplicate clusters')

        # re-rank
        df_count_dn_top5_tidy_o = df_count_dn_top5_tidy.reset_index(drop=True) # reset index to get order
        df_count_dn_top5_tidy_r = df_count_dn_top5_tidy_o.reset_index(names=['rerank_points']) # reset index to get index as rank
        df_count_dn_top5_tidy_r['rerank_points'] = df_count_dn_top5_tidy_r['rerank_points'] + 1 # because index starts at 0
        print('reranked')


        # add top 5 information to trajectory df
        df_top5_count = df_n.merge(df_count_dn_top5_tidy_r, on='cluster_id', how='left') # merge to input data with no noise
        print('added frequency rank info to df')

        # RANKING BY TIME SPENT AT LOCATION
        print('ranking by time spent at location')
        # get time spent at cluster
        # calculate stop duration
        df_top5_count['stop_duration'] = (df_top5_count['leaving_datetime_dt']-df_top5_count['datetime_nz_dt'])
        # stop during day or night time: 'day_night' columns
        print('calculated stop duration')

        # get total time spent at cluster
        # TypeError: datetime64 type does not support sum operations
        # drop datetime columns - get dropped automatically
        # df_top5_count_ndt = df_top5_count.drop(columns=['datetime_nz_dt', 'leaving_datetime_dt'])

        # turn stop_duration into seconds and integer
        #df_top5_count['stop_duration_s'] = df_top5_count['stop_duration'].astype('timedelta64[s]').astype(np.int32)
        df_top5_count['stop_duration_s'] = df_top5_count['stop_duration'].astype('int64')
        print('calculated stop duration in seconds')

        # sum cannot handle datetime, timedelta, and geometry columns
        df_top5_count.drop(columns=['geometry', 'datetime_nz_dt', 'leaving_datetime_dt'], inplace=True)

        df_top5_count_s = df_top5_count.groupby(['cluster_id', 'day_night']).sum() # drops all datetime and timedelta columns
        df_top5_count_s_id = df_top5_count_s.reset_index() # reset index to get cluster_id and day_night as columns
        print('got total time spent at cluster')

        # largest day and night time clusters
        df_top5_count_s_cid = df_top5_count_s_id.set_index('cluster_id')
        df_time_r = df_top5_count_s_cid.groupby('day_night')['stop_duration_s'].nlargest(4) # returns 4 highest day and night time clusters
        df_time_r_id = df_time_r.reset_index() # reset index to get cluster_id and day_night columns
        df_time_r_id = df_time_r_id.rename(columns={"day_night": "cluster_day_night_time"})
        # only intersted in the highest ranking night time cluster as a proxy for home location
        # keeping the top 4 day time clusters, and the highest ranking night time location
        df_time_top5_dn = df_time_r_id.iloc[0:5] # highest ranked nighttime cluster will always be at index 4 (0-3 for day time clusters, night time clusters begin at index 4)

   
        #ranking
        #df_top5 = df_time_top5.nlargest(5, 'stop_duration_s', keep = 'all') # returns 5 highest day and night time clusters
        df_time_top5_dn = df_time_top5_dn.sort_values('stop_duration_s', ascending=False)
        df_time_top5_dn_o = df_time_top5_dn.reset_index(drop=True) # reset index to get order
        df_time_top5_dn_r = df_time_top5_dn_o.reset_index(names=['rank_time']) # reset index to get index as rank   
        df_time_top5_dn_r['rank_time'] = df_time_top5_dn_r['rank_time'] + 1 # because index starts at 0
        df_time_top5_dn_r = df_time_top5_dn_r.rename(columns={"stop_duration_s": "stop_duration_s_cluster_time_rank"}) # longest stop duration in cluster, used for ranking
        print('got top 5 clusters by time spent at location')

        # check for data points that have been assigned two different ranks and only keep the highest rank
        # find duplicate cluster_id's
        df_time_top5_dn_r['rank_mulitple'] = df_time_top5_dn_r.cluster_id.duplicated() # clusters are sorted by rank, and we want to keep the highest rank. therefore the lower rank should be classed as duplicate. If we were interested in all occurances of the duplicate cluster_id we could set the parameter to keep=False
        # keep night information as a proxy for home location
        df_time_top5_dn_r_d = df_time_top5_dn_r.loc[df_time_top5_dn_r['rank_mulitple'] == True, 'cluster_id']
        home_list = df_time_top5_dn_r_d.values.tolist()
        df_time_top5_dn_r["night_time"] = np.where(df_time_top5_dn_r['cluster_id'].isin(home_list), 'highest night rank', 'other')
        # update cluster_day_night column to day & night for home location?
        # drop duplicates
        df_time_dn_top5_tidy = df_time_top5_dn_r.loc[df_time_top5_dn_r['rank_mulitple'] == False ]
        df_time_dn_top5_tidy = df_time_dn_top5_tidy.drop(columns=['rank_mulitple'])     
        print('removed duplicate clusters')

        # re-rank
        df_time_dn_top5_tidy_o = df_time_dn_top5_tidy.reset_index(drop=True) # reset index to get order
        df_time_dn_top5_tidy_r = df_time_dn_top5_tidy_o.reset_index(names=['rerank_time']) # reset index to get index as rank
        df_time_dn_top5_tidy_r['rerank_time'] = df_time_dn_top5_tidy_r['rerank_time'] + 1 # because index starts at 0
        print('reranked')

        # add top 5 information to trajectory df
        df_top5_combined = df_top5_count.merge(df_time_dn_top5_tidy_r, on='cluster_id', how='left')
        print('added ranks by time spent at location to df')


        # COMBINED RANKING: weight 50/50 to get ranking
        print('combining ranks')
        df_top5_r0 = df_top5_combined
        df_top5_r0[['rerank_points', 'rerank_time']] = df_top5_r0[['rank_points', 'rank_time']].fillna(0) # setting nan to 0 for ranking
        # ranking value = 0.5 * number of points in cluster + 0.5 * time spent at cluster 
        df_top5_r5050 = df_top5_r0
        df_top5_r5050['rank_5050'] = 0.5*df_top5_r0['rerank_points'] + 0.5*df_top5_r0['rerank_time'] 

        # differenting between rank 0 and unranked data points (999)
        df_top5_r5050['rank_5050'] = np.where((df_top5_r5050['rerank_points'] == 0) & (df_top5_r5050['rerank_time'] == 0), 999, df_top5_r5050['rank_5050'] )
        print('combined ranks: ', df_top5_r5050.rank_5050.unique()) # 999 when both reranks are 0, nan when both reranks are nan
  
        return(df_top5_r5050)

    else:
        print('only noisy clusters')


#%% get ranking by uid
csftdf_c.columns.values # for empty df
#%%
csftdf_c['leaving_datetime_dt'] = pd.to_datetime(csftdf_c['leaving_datetime'])

#%% split df by uid
r_csftdf_c = pd.DataFrame(columns = ['nzl', 'uid', 'lat', 'lng', 'unix_timestamp', 'geom',
       'datetime_unix', 'datetime_skmob_sftdf', 'tid', 'point_id',
       'geometry', 'sampling_rate_s', 'u_median_samplingr_s',
       'datetime_nz', 'leaving_datetime', 'dateime_nz_dt', 'cluster',
       'cluster_id', 'centroid', 'centroid_lng', 'centroid_lat',
       'leaving_datetime_dt']) # empty df

for i in csftdf_c.uid.unique():
    print('user id:', i)
    csftdf_c_s = csftdf_c.loc[csftdf_c.uid == i] # subset dataframe for unique user id

    # get ranking of clusters
    ranked_clusters = get_ranking(csftdf_c_s) 
    
    r_csftdf_c = pd.concat([r_csftdf_c, ranked_clusters]) # append trajectory_clusters_s to rnmb_trajectory_clusters

r_csftdf_c.head()


#%%
r_csftdf_c.to_csv('Output_210623/preprocessing/RankedClusteredStops_A_20_28_04_top250_ftdf_150kmh_noisefiltered.csv', index=False)  




#%% COMBINIG CLUSTERS WITH unranked clusters
r_csftdf_c.shape[0] # 4,639 expected 6,419 -> lost 1,780clustered points
noise_label = csftdf_c['cluster'].min() # get noise cluster (either -1 or -1.0)
csftdf_n = csftdf_c[csftdf_c.cluster == noise_label] # 1,408 noisy clusters, 372 remain unexplained for now - probably removed on purpose, must be ranks under top 5 
csftdf_n

#%%
r_csftdf_c.head()
#%%
csftdf_n.head()

#%%
# find point_ids with no ranking
ranked_pid = r_csftdf_c.point_id.unique() # list of ranked point ids
unranked_c = csftdf_c.query('point_id not in @ranked_pid')
# add missing points to df or ranked cluster points
clustered_stops = pd.concat([r_csftdf_c, unranked_c])
clustered_stops.rename(columns={'rank_5050': 'top5_rank_5050'}, inplace=True)
#%% fill NaN ranks
clustered_stops['rank5050'] = clustered_stops['top5_rank_5050']
clustered_stops['rank5050'] = clustered_stops['rank5050'].fillna('stop not in top 5')
clustered_stops['rank5050'] = np.where(clustered_stops['cluster']==-1, 'noise cluster', clustered_stops['rank5050'])
clustered_stops

#%%
clustered_stops.to_csv('Output_210623/preprocessing/RankedAndUnrankedClusteredStops_A_20_28_04_top250_ftdf_150kmh_noisefiltered.csv', index=False)  


#% combining clustered stops with rest of trajectories
# info on stops: clustered_stops # 6419 
# akl # 878974 
# only merge new information, based on point id - copy these columns
#clustered_stops.columns

clustered_stops_info = clustered_stops[['point_id', 'cluster', 'cluster_id', 'centroid', 'centroid_lng', 'centroid_lat', 'leaving_datetime_dt', 'day_night', 'rerank_points', 'rank_points',
       'cluster_day_night_count', 'n_pntsclstr', 'night_points', 'stop_duration', 'stop_duration_s', 'rerank_time', 'rank_time',
       'cluster_day_night_time', 'stop_duration_s_cluster_time_rank', 'night_time', 'top5_rank_5050', 'rank5050']].copy()
print(clustered_stops_info.shape[0]) # 6419 rows

# merge to trajectories
akl_t_c = akl.merge(clustered_stops_info, left_on='point_id', right_on='point_id', how='left') # 878974  
akl_t_c

#%%
akl_t_c.to_csv('Output_210623/preprocessing/trajectories_incl_Cluster_A_20_28_04_top250_ftdf_150kmh_noisefiltered.csv', index=False)  

