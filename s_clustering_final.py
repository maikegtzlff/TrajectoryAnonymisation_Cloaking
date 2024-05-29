# function for clustering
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

        # removing noisy clusters
        cluster_gdf_nn = cluster_gdf[cluster_gdf.cluster != -1]


        return(cluster_gdf_nn)
    
    else:
        print('input gdf must be in epsg crs 4326, must have lat and lng columns')



# get_cluster_centroid(stops_clustered)
def get_cluster_centroid(stops_clustered_gdf, lcl_cart_crs):
 
    # centroid is based on mean, therefore crs must be cartesian
    # 2193 for NZ
    if stops_clustered_gdf.crs != lcl_cart_crs:
        stops_clustered_gdf = stops_clustered_gdf.to_crs(lcl_cart_crs)
        print(stops_clustered_gdf.crs)
    # get lat lng in 2193
    stops_clustered_gdf[f'lng_{lcl_cart_crs}'] = stops_clustered_gdf.geometry.x
    stops_clustered_gdf[f'lat_{lcl_cart_crs}'] = stops_clustered_gdf.geometry.y
    
    # find centroid
    cluster_centroids = stops_clustered_gdf.groupby(['uid', 'cluster_id'])[[f'lat_{lcl_cart_crs}', f'lng_{lcl_cart_crs}']].mean().reset_index()
    cluster_centroids.rename(columns={f'lat_{lcl_cart_crs}':f'centroid_lat_{lcl_cart_crs}', f'lng_{lcl_cart_crs}':f'centroid_lng_{lcl_cart_crs}'}, errors='raise', inplace=True)
    cluster_centroids = gpd.GeoDataFrame(cluster_centroids, geometry=gpd.points_from_xy(cluster_centroids[f'centroid_lng_{lcl_cart_crs}'], cluster_centroids[f'centroid_lat_{lcl_cart_crs}']), crs=lcl_cart_crs)
    cluster_centroids.rename_geometry('geometry_centroid', inplace=True)


    return(cluster_centroids)


# get cluster by user
def get_cluster_by_user(gdf, cluster_km, cluster_min_pts, lcl_cart_crs):

    # set crs
    # get_cluster function requires lat lng columns IN DEGREES (4326)

    # haversine requires co-ordinate pairs to be specified in radians, not degrees - https://towardsdatascience.com/lets-do-spatial-clustering-with-dbscan-c3dbfd9fc4d2
    if gdf.crs is None:
        gdf = gdf.set_crs('epsg:4326')
        print(gdf.crs)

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
    stops_clustered.head()

    # add cluster id, unique for each user
    stops_clustered['cluster_id'] = stops_clustered['uid'] + '_' + stops_clustered['cluster'].astype('str')

    # get centroids
    # crs must be cartesian as centroids are calculated as mean lat/lng
    cluster_centroids = get_cluster_centroid(stops_clustered, lcl_cart_crs)

    # add centroid info to stop points
    #%% merge centroids to clustered stop points
    stops_clustered.rename_geometry('geometry_stoppoint', inplace=True) 
    stops_clustered_centroids = stops_clustered.merge(cluster_centroids, on=['uid', 'cluster_id'])
    print('only as many cluster centroids as clusters?', stops_clustered_centroids['geometry_centroid'].nunique() == cluster_centroids['cluster_id'].nunique())
    #stops_clustered_centroids.geometry # gpd has the geometry of the stop points, not the centroids!

    return(stops_clustered_centroids, cluster_centroids)