#%%
import pandas as pd
import geopandas as gpd
import numpy as np
import shapely
from shapely.geometry import MultiPoint

from datetime import date, datetime, timedelta
todaydate=date.today()
today = todaydate.strftime("%b-%d-%Y")


# set wd
#os.chdir('H:/DataProcessing/MovementAnonymisation/')
os.chdir('/Users/maikegatzlaff/Library/CloudStorage/OneDrive-TheUniversityofAuckland/DataProcessing/MovementAnonymisation/Cloaking_top100_alltime/')


#%%# load data - STOPS ONLY
stop_segments = pd.read_csv('Output_Cloaking_top100_alltime/stops/A_1_8_03_top100_ftdf_150kmh_noisefiltered_stopsegments_Mar-28-2024.csv') # includes info on stops 

# add datetime from unix timestamp
stop_segments['datetime_gmt'] = pd.to_datetime(stop_segments['unix_timestamp'], unit='s') 
print('currently no timezone assigned: ', stop_segments['datetime_gmt'].dt.tz is None, 'expect True')
stop_segments['datetime_gmt_tz'] = stop_segments['datetime_gmt'].dt.tz_localize('UTC')
stop_segments['datetime_akl_tz'] = stop_segments['datetime_gmt_tz'].dt.tz_convert('Pacific/Auckland') # works, start and end time in local time
print('currently no timezone assigned? ', stop_segments['datetime_akl_tz'].dt.tz is None, 'expect False')
print(stop_segments.dtypes)
stop_segments.head()

#%%
print(len(stop_segments))
print(stop_segments.uid.nunique())
print(stop_segments.tid.nunique())

#%% function for clustering
# based on 
# https://anitagraser.com/2020/01/12/movement-data-in-gis-27-extracting-trip-origin-clusters-from-movingpandas-trajectories/
# based on https://geoffboeing.com/2014/08/clustering-to-reduce-spatial-data-set-size/
# https://scikit-learn.org/stable/auto_examples/cluster/plot_dbscan.html#sphx-glr-auto-examples-cluster-plot-dbscan-py

import geopandas as gpd
import pandas as pd

import numpy as np
from sklearn.cluster import DBSCAN
from geopy.distance import great_circle
from shapely.geometry import MultiPoint

def get_cluster(gdf, radius, min_points): # radius in km
    # control input fulfills requirements
    # must be a gdf 
    # crs must be epsg 4326
    # must have lat and lng columns
    if isinstance(gdf, gpd.geodataframe.GeoDataFrame) and gdf.crs == 4326 and set(['lat','lng']).issubset(gdf.columns):
        # clustering

        matrix = gdf[['lat', 'lng']].to_numpy()

        kms_per_radian = 6371.0088
        epsilon = radius / kms_per_radian

        db = DBSCAN(eps=epsilon, min_samples=min_points, algorithm='ball_tree', metric='haversine').fit(np.radians(matrix))
        cluster_labels = db.labels_
        num_clusters = len(set(cluster_labels))
        n_noise_ = list(cluster_labels).count(-1)
        clusters_DBSCAN = pd.Series([matrix[cluster_labels == n] for n in range(num_clusters)])
        print('Number of clusters: {}'.format(num_clusters))
        print('Estimated number of noise points: %d' % n_noise_)

        # adding cluster labels to gdf
        cluster_gdf = gdf
        cluster_gdf['cluster'] = cluster_labels

        return(cluster_gdf)
    
    else:
        print('input gdf must be in epsg crs 4326, must have lat and lng columns')


#%% prep data
# get_cluster function requires lat lng columns IN DEGREES (4326)
# haversine requires co-ordinate pairs to be specified in radians, not degrees - https://towardsdatascience.com/lets-do-spatial-clustering-with-dbscan-c3dbfd9fc4d2
#stop_segments.rename(columns={'lon':'lng'}, inplace=True)
# create gdf of trajectory
stop_segments_gdf_4326 = gpd.GeoDataFrame(
    stop_segments, geometry=gpd.points_from_xy(stop_segments.lng, stop_segments.lat), crs='EPSG:4326'
)
print(stop_segments_gdf_4326.crs)
print(stop_segments_gdf_4326.geometry)
stop_segments_gdf_4326.head()



#%% saving memory by only looking at users with less than 100k trajectory points
#u_p_n = stop_segments_gdf_4326.groupby(['uid'])['nzl'].count().to_frame().reset_index()
#u_p_n_u100k = u_p_n[u_p_n['nzl'] <100000]
#u_p_n_u100k_list = u_p_n_u100k['uid'].values.tolist()
# filter df by users in list
#u_p_n_u100k_mask = stop_segments_gdf_4326['uid'].isin(u_p_n_u100k_list)
#u_p_n_u100k_df = stop_segments_gdf_4326[u_p_n_u100k_mask]
#print(u_p_n_u100k_df.uid.nunique()) # 22 uids, office computer: stops DBSCAN with loop 19, uid:e110ea3a61c5bb2984e1e4fe6f5fd4ef36762035, number of trajecory points by user 83668 - MemoryError: bad allocation - but worked for user uid:81f5ef2a49ed456cfbd0fb819af4ff019d09ed4d with 89818 points
#u_p_n_u100k_df


#%% working with lists
emptylist = []

grouped = stop_segments_gdf_4326.groupby(['uid'])  # kernel crashes on mac/ bad memory error on pc for users with over 100k points
n= 1

for u, g in grouped:
    print('loop count:', n)
    print('uid:' + str(u))
    #print(type(g)) # gdf
    print('number of trajecory points by user', len(g))
    #print(g)

    emptylist.append(get_cluster(g, 0.06, 4)) # must be overriding previous dictonary entries, as only the last user is stored
    n=n+1 

#list to df
stops_clustered = gpd.GeoDataFrame(pd.concat(emptylist, ignore_index=True), crs=emptylist[0].crs)
stops_clustered.head()

#%% create a cluster id which is unique for each user
stops_clustered['cluster_id'] = stops_clustered['uid'] + '_' + stops_clustered['cluster'].astype('str')
stops_clustered.head()

#%%
print(stops_clustered.crs)
print(stops_clustered.geometry)
#%% save clustered stop segments to csv 
stops_clustered.to_csv(f'Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_stop_segments_clustered_u100k_{today}.csv', index=False)  # less than 100k points per user, 22 users


#%% function to get cluster centroids
from shapely.geometry import MultiPoint

def get_cluster_centroid(gdf):
    # group stay points by cluster id
    grouped_stops = gdf.groupby('cluster_id')
    #grouped_stops.groups.keys()
    c_centroids = [] # list empty for centroids

    # Iterate over the grouped object (cluster)
    for key, group in grouped_stops:
        print('cluster_id:', key)
        print('Number of points in cluster:', len(group), "\n")
        print(type(group))
    
        # find centroid of cluster
        # c_centroid = shapely.geometry.MultiPoint(gdf.geometry).centroid.xy # runs much longer - about 35 minutes, centorid not as point geometry but as tuple: ([174.7776560434242], [-36.87243252447589])
        c_array = np.stack([group.lng, group.lat], axis=1)
        print(c_array) # array of xy of cluster points
        c_centroid = (MultiPoint(c_array).centroid.x, MultiPoint(c_array).centroid.y)
        print('centroid of cluster:', c_centroid)
    
        c_centroids.append((key , c_centroid)) # save centroid and cluster number to list

    # list to df
    c_centroids_df = pd.DataFrame(c_centroids, columns=['cluster_id', 'centroid'])
    # get latitude and longitude of centroids (for geopandas df)
    c_centroids_df[['centroid_lng', 'centroid_lat']] = c_centroids_df['centroid'].apply(lambda x: pd.Series(str(x).split(",")))
    c_centroids_df['centroid_lng'] = c_centroids_df['centroid_lng'].astype(str)
    c_centroids_df['centroid_lng'] = c_centroids_df['centroid_lng'].str[1:] 
    c_centroids_df['centroid_lat'] = c_centroids_df['centroid_lat'].str[:-1]
    c_centroids_df['centroid_lng'] = c_centroids_df['centroid_lng'].astype(float)
    c_centroids_df['centroid_lat'] = c_centroids_df['centroid_lat'].astype(float)

    # join centroid info to cluster data
    clustered_c_stop_segments_gdf_4326 = gdf.merge(c_centroids_df, on='cluster_id')
    print('Number of centroids', c_centroids_df.shape[0]) 
    print('Number of centroid ids', gdf.cluster_id.nunique()) 
    print('Number of clustered stop segments with centroid information', gdf.shape[0]) 
    return(clustered_c_stop_segments_gdf_4326)

#%% get CLUSTER CENTROIDS
stops_clustered_centroids = get_cluster_centroid(stops_clustered)
stops_clustered_centroids.head()

#%%
print(len(stops_clustered_centroids))
print(stops_clustered_centroids.uid.nunique())
print(stops_clustered_centroids.tid.nunique())
print(list(stops_clustered_centroids.columns))



#%% save as csv
stops_clustered_centroids.to_csv(f'Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_stop_segments_clustered_centroids_u100k_{today}.csv', index=False)  

#%%
stops_clustered_centroids.head()
#%%
stops_clustered_centroids.columns
#%%
len(stops_clustered_centroids)