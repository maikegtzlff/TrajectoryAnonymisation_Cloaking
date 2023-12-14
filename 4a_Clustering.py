#%%
import pandas as pd
import geopandas as gpd
import numpy as np
import shapely
from shapely.geometry import MultiPoint

# set wd
os.chdir('H:/DataProcessing/MovementAnonymisation/')

#%%# load data - STOPS ONLY
stop_segments = pd.read_csv('Output_291123/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg_stops.csv') # includes info on stops and trajectory length etc

# add datetime
stop_segments['datetime_akl_tz_dt'] = pd.to_datetime(stop_segments['datetime_akl_tz']) 
print('currently no timezone assigned? ', stop_segments['datetime_akl_tz_dt'].dt.tz)
stop_segments['datetime_akl_tz_dt'] = stop_segments['datetime_akl_tz_dt'].dt.tz_convert('Pacific/Auckland')
print('currently no timezone assigned? ', stop_segments['datetime_akl_tz_dt'].dt.tz)
print(stop_segments.dtypes)
stop_segments.head(1)

#%%
print(len(stop_segments))
print(stop_segments.uid.nunique())
print(stop_segments.tid.nunique())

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

#%% prep data
# get_cluster function requires lat lng columns IN DEGREES (4326)
# haversine requires co-ordinate pairs to be specified in radians, not degrees - https://towardsdatascience.com/lets-do-spatial-clustering-with-dbscan-c3dbfd9fc4d2
stop_segments.rename(columns={'lon':'lng'}, inplace=True)
# create gdf of trajectory
stop_segments_gdf_4326 = gpd.GeoDataFrame(
    stop_segments, geometry=gpd.points_from_xy(stop_segments.lng, stop_segments.lat), crs='EPSG:4326'
)
print(stop_segments_gdf_4326.crs)
print(stop_segments_gdf_4326.geometry)
stop_segments_gdf_4326.head()



#%% columns for empty df
print(stop_segments_gdf_4326.columns)


#%%
#stops_clustered = pd.DataFrame(columns = ['datetime_akl_tz_dt', 'nzl', 'uid', 'unix_timestamp', 'geom',
#       'datetime_gmt', 'datetime_gmt_tz', 'datetime_akl_tz', 'date', 'tid',
#       'point_id', 'n', 'datetime', 'geom_staypoint',
#       'radius_of_gyration_u_km', 'lng', 'lat', 'stop_id',
#       'geom_stop_median_loc', 'stop_start', 'stop_end', 'stop_duration_s',
#       'geometry']) # empty df
stops_clustered = pd.DataFrame(columns = ['datetime_akl_tz_dt', 'nzl', 'uid', 'unix_timestamp', 'geom',
       'datetime_gmt', 'datetime_gmt_tz', 'datetime_akl_tz', 'date', 'tid',
       'point_id', 'tpts_u_raw', 'datetime', 'geom_staypoint',
       'radius_of_gyration_u_km', 'tpts_u', 'tpts_t', 't_si', 't_l_m',
       'traj_sampling_s', 'traj_length_km', 'u_min_traj_sampling_s',
       'u_min_traj_length_km', 'u_max_traj_sampling_s', 'u_max_traj_length_km',
       'u_median_traj_sampling_s', 'u_median_traj_length_km', 'lng', 'lat',
       'stop_id', 'geom_stop_median_loc', 'stop_start', 'stop_end',
       'stop_duration_s', 'geometry']) # empty df
    

# clustering by USER - based on stop points
for i in stop_segments_gdf_4326.uid.unique():
    print('uid:', i)
    stop_segments_gdf_4326_s = stop_segments_gdf_4326.loc[stop_segments_gdf_4326.uid == i] # subset dataframe for unique user id

    # get clusters for user
    cluster_u = get_cluster(stop_segments_gdf_4326_s, 0.06, 4) # RADIUS IN KM (5 meters less than stop detection, based on Lucchini et al. (2021)), min 4 points 
    stops_clustered = pd.concat([stops_clustered, cluster_u]) # append subdf to df

stops_clustered.head()

# cluster id will not be unique in full dataset: # create unique cluster id per uid
stops_clustered['cluster_id'] = stops_clustered['cluster'].astype(str) + '_' + stops_clustered['uid']

print(type(stops_clustered)) # outputs a df, has no crs
print(stops_clustered.shape[0]) 

# create geodataframe
clustered_stop_segments_gdf_4326 = gpd.GeoDataFrame(
    stops_clustered, geometry=stops_clustered.geometry, crs='EPSG:4326')
print(clustered_stop_segments_gdf_4326.crs)
print(clustered_stop_segments_gdf_4326.geometry)

# setting crs to 2193
clustered_stop_segments_gdf_2193 = clustered_stop_segments_gdf_4326.to_crs(2193)
print(clustered_stop_segments_gdf_2193.crs)
print(clustered_stop_segments_gdf_2193.geometry)

clustered_stop_segments_gdf_2193.head()

#%%
print(len(clustered_stop_segments_gdf_2193))
print(clustered_stop_segments_gdf_2193.uid.nunique())
print(clustered_stop_segments_gdf_2193.tid.nunique())

#%% function to get cluster centroids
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
    print('Number of clustered stop points', gdf.shape[0]) 
    print('Number of clustered stop points with centroid information', gdf.shape[0]) 
    return(clustered_c_stop_segments_gdf_4326)

#%% get CLUSTER CENTROIDS
clustered_stop_segments_centroids_gdf_4326 = get_cluster_centroid(clustered_stop_segments_gdf_4326)
clustered_stop_segments_centroids_gdf_4326.head()

#%%
print(len(clustered_stop_segments_centroids_gdf_4326))
print(clustered_stop_segments_centroids_gdf_4326.uid.nunique())
print(clustered_stop_segments_centroids_gdf_4326.tid.nunique())
print(list(clustered_stop_segments_centroids_gdf_4326.columns))



#%% save as csv
clustered_stop_segments_centroids_gdf_4326.to_csv('Output_291123/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg_stops_clustered.csv', index=False)  

