import geopandas as gpd
import numpy as np
import pandas as pd

def get_max_dist_to_centroid_test(rankedstpptscluster_gdf, centroid_gdf, cart_crs):
    # measurement will be in meters, therefore crs has to be local cartesian
    if rankedstpptscluster_gdf.crs != 2193:
        rankedstpptscluster_gdf = rankedstpptscluster_gdf.to_crs(2193)
        print(rankedstpptscluster_gdf.crs)

    if centroid_gdf.crs != 2193:
        centroid_gdf = centroid_gdf.to_crs(2193)
        print(centroid_gdf.crs)

    # add centroid info sto stop points
    rankedstpptscluster_gdf.rename_geometry('geometry_stoppoint', inplace=True) 
    stops_clustered_centroids = rankedstpptscluster_gdf.merge(centroid_gdf, on =['uid', 'cluster_id'])

    # group stay points by cluster id
    grouped_stops = stops_clustered_centroids.groupby('cluster_id')
    c_distcentroid = [] # list empty for centroids
    # Iterate over the grouped object (cluster)
    for key, group in grouped_stops:
        #print('cluster_id:', key)
        centroid = group['geometry_centroid'].iloc[0] 
        group['distance_stpc_m'] = group['geometry_stoppoint'].hausdorff_distance(centroid) 
        group['max_dist_centroid_m'] = np.where(group['distance_stpc_m'] == group['distance_stpc_m'].max(), True, False)
        c_distcentroid.append(group)
    #list to df
    c_distcentroid_df = pd.concat(c_distcentroid)
    c_distcentroid_gdf = gpd.GeoDataFrame(c_distcentroid_df, geometry=gpd.points_from_xy(c_distcentroid_df.geometry_stoppoint.x, c_distcentroid_df.geometry_stoppoint.y), crs='EPSG:2193')

    return(c_distcentroid_gdf)


