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

    # removing noisy clusters
    cluster_gdf_nn = cluster_gdf[cluster_gdf.cluster != -1]


    return(cluster_gdf_nn)
    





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
    #c_centroids_df[['centroid_lng', 'centroid_lat']] = c_centroids_df['centroid'].apply(lambda x: pd.Series(str(x).split(",")))
    print("Before splitting:")
    print(c_centroids_df) # empty dataframe
    c_centroids_df[['centroid_lat', 'centroid_lng']] = c_centroids_df['centroid'].str.split(',', expand=True)
    print(c_centroids_df.head())
    #c_centroids_df['centroid_lng'] = c_centroids_df['centroid_lng'].astype(str)
    #c_centroids_df['centroid_lng'] = c_centroids_df['centroid_lng'].str[1:] 
    #c_centroids_df['centroid_lat'] = c_centroids_df['centroid_lat'].str[:-1]
    #c_centroids_df['centroid_lng'] = c_centroids_df['centroid_lng'].astype(float)
    #c_centroids_df['centroid_lat'] = c_centroids_df['centroid_lat'].astype(float)

    # join centroid info to cluster data
    clustered_c_stop_segments_gdf_4326 = gdf.merge(c_centroids_df, on='cluster_id')
    print('Number of centroids', c_centroids_df.shape[0]) 
    print('Number of centroid ids', gdf.cluster_id.nunique()) 
    print('Number of clustered stop segments with centroid information', gdf.shape[0]) 


    return(clustered_c_stop_segments_gdf_4326)


#%%
def get_cluster_by_user(gdf, cluster_km, cluster_min_pts,):

    # get_cluster function requires lat lng columns IN DEGREES (4326)
    # haversine requires co-ordinate pairs to be specified in radians, not degrees - https://towardsdatascience.com/lets-do-spatial-clustering-with-dbscan-c3dbfd9fc4d2  

    # cluster by uid
    emptylist = []

    grouped = gdf.groupby(['uid'])  
    n= 1

    for u, g in grouped:
        print('loop count:', n)
        print('uid:' + str(u))
        #print(type(g)) # gdf
        print('number of trajecory points by user', len(g))
        #print(g)

        emptylist.append(get_cluster(g, cluster_km, cluster_min_pts)) 
        n=n+1 
    #list to df
    stops_clustered = gpd.GeoDataFrame(pd.concat(emptylist, ignore_index=True), crs=emptylist[0].crs)
    if stops_clustered.empty:
        raise ValueError('only noise cluster detected. no meaningful clutsers, df is empty. Stopping execution')
    else:
        # add cluster id, unique for each user
        stops_clustered['cluster_id'] = stops_clustered['uid'] + '_' + stops_clustered['cluster'].astype('str')
        print('stops clustered: ')
        print(type(stops_clustered))
        print(stops_clustered.head()) # empty gdf
        # get centroids
        stops_clustered_centroid = get_cluster_centroid(stops_clustered)
    
        return(stops_clustered_centroid)


#%% ################# rank clusters #################
# we are looking at locations as stop, i.e., not the number of stay segments building a cluster, but the unique stop_ids in a cluster
# as we are interested in the frequency of visits to a location and the time spent
# one point represents a stop

# ranking: total time spent at cluster*0.5 + frequency of stops to cluster*0.5

#%%
def ranking_clusters(gdf):
    # A get ratio of time spent at cluster
    # get time spent at each cluster
    totaltime_cluster = gdf.groupby(['uid', 'cluster_id'])['duration_s'].sum().to_frame().reset_index() 
    totaltime_cluster.rename(columns={'duration_s': 'sum_time_cluster_sec'}, inplace=True)   
    # get total time spent at any cluster by user
    totaltime_allclusters = gdf.groupby(['uid'])['duration_s'].sum().to_frame().reset_index() 
    totaltime_allclusters.rename(columns={'duration_s': 'sum_time_allclusters_sec'}, inplace=True)   
    # join total duration by user to duration at cluster
    TimeSpentAtLoc = totaltime_cluster.merge(totaltime_allclusters, on= 'uid')
    TimeSpentAtLoc['ratio_duration_cluster'] = TimeSpentAtLoc['sum_time_cluster_sec']/TimeSpentAtLoc['sum_time_allclusters_sec']
    # column for weighted average TimeSpentAtLoc['ratio_duration_cluster']

    # B get frequency of visits ratio
    totalvisits_u = gdf.groupby(['uid'])['duration_s'].count().to_frame().reset_index() 
    totalvisits_u.rename(columns={'duration_s': 'n_visits_total_u'}, inplace=True)
    # to cluster
    totalvisits_cluster = gdf.groupby(['uid', 'cluster_id'])['duration_s'].count().to_frame().reset_index() 
    totalvisits_cluster.rename(columns={'duration_s': 'n_visits_total_cluster'}, inplace=True)
    # get ratio of frequencies
    FreqVisitToLoc = totalvisits_cluster.merge(totalvisits_u, on= 'uid')
    FreqVisitToLoc['ratio_freq_cluster'] = FreqVisitToLoc['n_visits_total_cluster']/FreqVisitToLoc['n_visits_total_u']
    # column for average FreqVisitToLoc['ratio_freq_cluster'] 

    # C add visitation frequency to time spent at cluster
    clusters_ratio = TimeSpentAtLoc.merge(FreqVisitToLoc, on=['uid', 'cluster_id'])

    # D rank clusters
    # calculate weighted average
    clusters_ratio['w_average'] = (clusters_ratio['ratio_duration_cluster']*0.5 + clusters_ratio['ratio_freq_cluster']*0.5)
    # rank by uid
    clusters_ratio['rank'] = clusters_ratio.groupby(['uid'])['w_average'].rank('dense', ascending=False)
    
    # add cluster centroid info


    return(clusters_ratio)

#%%
def get_ranked_clusters(gdf, cluster_km, cluster_min_pts, lat_col='lat', lng_col='lng'):

    # check that input is a gdf
    if not isinstance(gdf, gpd.GeoDataFrame):
        raise ValueError('input must be a GeoDataFrame')
    # check crs requirements
    if gdf.crs is None:
        raise ValueError('no crs set')
    if gdf.crs.to_epsg() != 4326:
        # transform to WGS84
        gdf.to_crs(epsg=4326, inplace=True)
    # check lat lng columns
    if lat_col not in gdf.columns or lng_col not in gdf.columns:
        raise ValueError(f'columns {lat_col} and/or {lng_col} not found')
    # rename columns for easier processing in next functions
    gdf['lat'] = gdf[lat_col]
    gdf['lng'] = gdf[lng_col]

    # get clustered stops
    stops_clustered_centroid = get_cluster_by_user(gdf, cluster_km, cluster_min_pts)
    # rank clusters
    ranked_clustered = ranking_clusters(stops_clustered_centroid)
    # add ranking to clustered stops
    cluster_id_centroid_1 = stops_clustered_centroid.drop_duplicates(subset=['cluster_id'])
    cluster_id_centroid_2 = cluster_id_centroid_1[['cluster_id','centroid', 'centroid_lng', 'centroid_lat', 'geometry']].copy()

    ranked_clustered_centroid = cluster_id_centroid_2.merge(ranked_clustered, on='cluster_id')
    ranked_clustered_stoppoints = stops_clustered_centroid.merge(ranked_clustered, on='cluster_id')


    return(ranked_clustered_stoppoints, ranked_clustered_centroid)
