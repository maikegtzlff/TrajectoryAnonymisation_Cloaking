
#%%
import pandas as pd
import geopandas as gpd
import numpy as np
import matplotlib.pyplot as plt
from shapely.geometry import Point, Polygon

#%% function to get mcp
def get_mcp(gdf, mcp_level, projected_crs = 3395):

    # ensure that the mcp level is given in 0.95 and not as 95
    if mcp_level > 1:
        mcp_level = mcp_level/100
    if not (0.5 <= mcp_level <= 0.95):
        raise ValueError('MCP level must be between 0.5 and 0.95')

    # ensure crs is projected so that measurements are in meters
    if gdf.crs.is_geographic:
        print(f'Reprojecting to EPSG:{projected_crs}')
        gdf_projected = gdf.to_crs(epsg=projected_crs )  
    else:
        gdf_projected = gdf  
    
    # store information on significant location
    cluster_id = gdf.cluster_id.unique()[0]
    print(f'getting MCP of significant location: {cluster_id}')


    # MCP is the convex hull of those cluster points closest to the centroid
    # get centroid of cluster
    sigloc_centroid = gdf_projected.geometry.union_all().centroid  # union_all() to create a single MultiPoint geometry
    # get distances to centroid
    stp_points = np.array([point.coords[0] for point in gdf_projected.geometry])
    dist_to_centroid = np.linalg.norm(stp_points - np.array([sigloc_centroid.x, sigloc_centroid.y]), axis=1)
    sorted_indices = np.argsort(dist_to_centroid)
    # subset points within MCP level
    n_stp_points = len(stp_points)
    n_stp_points_mcp = int(mcp_level * n_stp_points)  # MCP % of the points
    mcp_stp_points_gdf = gdf_projected.iloc[sorted_indices[:n_stp_points_mcp]] 
    print(f'len of subst {len(mcp_stp_points_gdf)}')
    print(f'len before {n_stp_points}')


    # get convex hull for subset of points
    mcp = mcp_stp_points_gdf.geometry.union_all().convex_hull
    mcp_gdf = gpd.GeoDataFrame(geometry=[mcp], crs=gdf_projected.crs)

    # add info on cluster to mcp
    mcp_gdf['cluster_id'] = cluster_id
    mcp_gdf['rank'] = gdf_projected['rank'].unique()[0]
    mcp_gdf['mcp_level'] = mcp_level

    # calculate area of mcp
    mcp_gdf['mcp_area_m2'] = mcp_gdf.geometry.area # in units of crs

    return(mcp_gdf)


#%% function to get mcp for each significant location of a user
def get_mcp_u(gdf_u, mcp_level, projected_crs = 3395, cluster_id = 'cluster_id'):
    grouped = gdf_u.groupby(cluster_id)
    mcp_l = []
    n_sigloc = gdf_u.cluster_id.nunique()
    n = 0

    for cluster_id, group in grouped:
        n = n + 1
        print(f'processing ignificant location {cluster_id}, {n}/{n_sigloc}')

        mcp_sigloc = get_mcp(group, mcp_level, projected_crs)
        mcp_l.append(mcp_sigloc)
    mcp_u = pd.concat(mcp_l)
    return(mcp_u)
