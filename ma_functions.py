#%% define function to get descriptive statitics
def get_stats(df, trajcollection):
    # some descriptive statistics for data sample by trajectory
    t_descr_l = [] # empty list

    for tid in df.tid.unique():
        print(tid)

        # get trajectory
        t = trajcollection.get_trajectory(tid)
        print(t.crs)
        #print(t)
        # get trajectory length in m
        l_m = t.get_length()
        print(l_m)
        # get sampling rate of trajectory
        si = t.get_sampling_interval() # "computed as the median time difference between consecutice rows in th the trajectory's df"
        # same result as t.df.timedelta.median()
        print(si)
        # median radius of gyration
        #   SKMOB

        t_descr_l.append((tid, l_m , si)) # save centroid and cluster number to list
    
    # list to df
    t_descr_df = pd.DataFrame(t_descr_l, columns=['tid', 'traj_length_m', 'traj_sampling'])
    
    # convert timedelta to seconds and m to km
    t_descr_df['traj_sampling_s'] = t_descr_df['traj_sampling'] /np.timedelta64(1,'s')
    t_descr_df['traj_length_km'] = t_descr_df['traj_length_m'] / 1000
    t_descr_df.head()
    
    # get min, max, median
    t_descr_stats = pd.DataFrame(np.array(  [['min', t_descr_df['traj_sampling_s'].min(), round(t_descr_df['traj_length_km'].min(), 3)], 
                            ['max', t_descr_df['traj_sampling_s'].max(), round(t_descr_df['traj_length_km'].max(), 3)],
                            ['median', t_descr_df['traj_sampling_s'].median(), round(t_descr_df['traj_length_km'].median(),3)]]),
                columns=['traj_stats', 'traj_sampling_s', 'traj_length_km'])
    return(t_descr_stats)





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