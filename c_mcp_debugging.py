
#%%
import pandas as pd
import geopandas as gpd
import numpy as np
import matplotlib.pyplot as plt
import shapely
from shapely.geometry import Point, Polygon
from shapely import LineString, segmentize
from itertools import combinations

import p_preprocessing as pping

#%% function to get mcp
def get_mcp(gdf, mcp_level):

    # ensure that the mcp level is given in 0.95 and not as 95
    if mcp_level > 1:
        mcp_level = mcp_level/100
    if not (0.5 <= mcp_level <= 0.95):
        raise ValueError(f'{mcp_level}: MCP level must be between 0.5 and 0.95')
    
    # store information on significant location
    # input MUST only have one cluster id to store cluster id information    
    if gdf.cluster_id.nunique()> 1:
        raise ValueError('input df must only have one unique value for cluster_id. \napply function to grouped df instead')
    
    cluster_id = gdf.cluster_id.unique()[0] 
    #print(f'    getting MCP of significant location: {cluster_id}')


    # MCP is the convex hull of those cluster points closest to the centroid
    # get centroid of cluster
    #sigloc_centroid = gdf.geometry.union_all().centroid  # shapely union_all() to create a single MultiPoint geometry
    # AttributeError: 'GeoSeries' object has no attribute 'union_all'
    sigloc_centroid = gdf.geometry.unary_union.centroid # apply geopandas unary_union instead
    #print(sigloc_centroid)
    # get distances to centroid
    stp_points = np.array([point.coords[0] for point in gdf.geometry])
    dist_to_centroid = np.linalg.norm(stp_points - np.array([sigloc_centroid.x, sigloc_centroid.y]), axis=1)
    sorted_indices = np.argsort(dist_to_centroid)
    # subset points within MCP level
    n_stp_points = len(stp_points)
    n_stp_points_mcp = int(mcp_level * n_stp_points)  # MCP % of the points
    mcp_stp_points_gdf = gdf.iloc[sorted_indices[:n_stp_points_mcp]] 
    #print(f'len of subset {len(mcp_stp_points_gdf)}')
    #print(f'len before {n_stp_points}')

    # get time spent within MCP
    mcp_duration = mcp_stp_points_gdf['duration_s'].sum()
    

    # get convex hull for subset of points
    #mcp = mcp_stp_points_gdf.geometry.union_all().convex_hull
    mcp = mcp_stp_points_gdf.geometry.unary_union.convex_hull
    mcp_gdf = gpd.GeoDataFrame(geometry=[mcp], crs=mcp_stp_points_gdf.crs)

    # add info on cluster to mcp
    mcp_gdf['cluster_id'] = cluster_id
    mcp_gdf['rank'] = gdf['rank'].unique()[0]
    mcp_gdf['sigloc_mcp_level'] = mcp_level
    mcp_gdf[f'sum_time_{mcp_level}MCP_sec'] = mcp_duration
    # list of stop_ids within MCP 
    #l_stppts_mcp =  mcp_stp_points_gdf.stop_id.unique().tolist() 
    #mcp_gdf[f'stp_pts_{mcp_level}MCP'] = [l_stppts_mcp]
    
    # get duration after cloaking
    if 'duration_s_aclkng' in mcp_stp_points_gdf.columns:
        mcp_duration_aclkng = mcp_stp_points_gdf['duration_s_aclkng'].sum()
        mcp_gdf[f'sum_time_aclkng_{mcp_level}MCP_sec'] = mcp_duration_aclkng

    
    # calculate area of mcp
    mcp_gdf['sigloc_mcp_area_m2'] = mcp_gdf.geometry.area # in units of crs

    return mcp_gdf





#%%
def get_mcp_user(gdf, mcp_level, expected_crs):

    # ensure that the mcp level is given in 0.95 and not as 95
    if mcp_level > 1:
        mcp_level = mcp_level/100
    if not (0.5 <= mcp_level <= 0.95):
        raise ValueError('MCP level must be between 0.5 and 0.95')
    
    # crs must be projected for measurements in m
    gdf = pping.get_crs_projected(gdf, expected_crs=expected_crs)
    
    grouped = gdf.groupby('uid')
    u_mcp_l = []

    for uid, group in grouped:
        # MCP is the convex hull of those cluster points closest to the centroid
        # get centroid of users movements
        u_centroid = group.geometry.unary_union.centroid # apply geopandas unary_union instead
        # get distances to centroid
        t_points = np.array([point.coords[0] for point in group.geometry])
        dist_to_centroid = np.linalg.norm(t_points - np.array([u_centroid.x, u_centroid.y]), axis=1)
        sorted_indices = np.argsort(dist_to_centroid)
        # subset points within MCP level
        n_t_points = len(t_points)
        n_t_points_mcp = int(mcp_level * n_t_points)  # MCP % of the points
        mcp_t_points_gdf = group.iloc[sorted_indices[:n_t_points_mcp]] 

        # get convex hull for subset of points
        mcp = mcp_t_points_gdf.geometry.unary_union.convex_hull
        mcp_gdf_u = gpd.GeoDataFrame(geometry=[mcp], crs=group.crs)

        # add info on cluster to mcp
        mcp_gdf_u['uid'] = uid
        mcp_gdf_u['u_mcp_level'] = mcp_level

        # calculate area of mcp
        mcp_gdf_u['u_mcp_area_m2'] = mcp_gdf_u.geometry.area # in units of crs
        mcp_gdf_u['u_mcp_area_km2'] = round((mcp_gdf_u['u_mcp_area_m2']/ 1000000),2)
        
        u_mcp_l.append(mcp_gdf_u)
    mcp_gdf = pd.concat(u_mcp_l)

    return mcp_gdf

#%% function to get maxium length of mcp (width)
# https://gis.stackexchange.com/questions/370394/getting-maximum-length-inside-polygon-using-geopandas
# BERA Aug 3, 2020
#def get_longestline(polygongeometry):
#    """A function which finds the approximate longest line in an input polygon geometry"""
    #List all coordinates in the polygon exterior
#    all_vertex_coordinates = list(polygongeometry.exterior.coords)
    #Create line between all combinations of them
#    all_lines = [LineString(vertexpair) for vertexpair in combinations(all_vertex_coordinates, 2)]
    #Intersect/clip each of them with the input polygon geometry
#    clipped = [polygongeometry.intersection(line) for line in all_lines]
    #Extract the lines, other possible intersection outputs can be geometry collections and points
#    clipped = [line for line in clipped if isinstance(line, LineString)]
    #Find the longest line    
#    longest_line = max(clipped, key=lambda x: x.length)
#    return longest_line    


#%%
#%%
from shapely.geometry import Polygon, LineString
from itertools import combinations
from shapely.geometry import LineString

def get_longestline(geometry):
    """Function that finds the longest line in a geometry (polygon or line)."""
    if isinstance(geometry, Polygon):
        # For Polygon, use the exterior to get all vertices
        all_vertex_coordinates = list(geometry.exterior.coords)
    elif isinstance(geometry, LineString):
        # For LineString, use its coordinates directly
        all_vertex_coordinates = list(geometry.coords)
    else:
        # Handle other types (e.g., MultiPolygon, MultiLineString, etc.)
        return None
    
    # Create all line combinations between the coordinates
    all_lines = [LineString(vertexpair) for vertexpair in combinations(all_vertex_coordinates, 2)]
    
    # Find the longest line by length
    longest_line = max(all_lines, key=lambda line: line.length)
    return longest_line


#%% function to get centroid and width of MCP
def get_mcp_info(mcp_gdf):
    # Create a column of densified geometry (vertices inserted every x distance)
    # Shorter length = more accurate longest line but longer computation time
    mcp_gdf['densified_geometry'] = mcp_gdf.apply(
        lambda x: shapely.segmentize(geometry=x.geometry, max_segment_length=100), axis=1) # insert extra vertices every 100 m.
    mcp_gdf['longestline'] = mcp_gdf.densified_geometry.apply(get_longestline)
    # get length of longest line
    mcp_gdf['length_ll_m'] = mcp_gdf['longestline'].length
   
    # get centroid of mcp and set geometry to centroid
    mcp_gdf['mcp_centroid_geometry'] = mcp_gdf.centroid
    mcp_gdf.rename(columns={'geometry':'mcp_geometry'}, inplace=True) # rename original geometry colums
    mcp_gdf.set_geometry('mcp_centroid_geometry', inplace=True)

    return mcp_gdf


#%% final mcp of sig loc function
import p_preprocessing as pping

def get_sigloc_mcp(rank_clustered_stppts, mcp_level = 95, expected_crs = 3857):
    
    # crs must be in m
    rank_clustered_stppts = pping.get_crs_projected(rank_clustered_stppts, expected_crs=expected_crs)

    # (a) get mcp
    grouped = rank_clustered_stppts.groupby('cluster_id')
    mcp_sigloc_poly_l =[]

    for i, cluster in grouped:
        mcp_sigloc_poly = get_mcp(cluster, mcp_level) # returns MCP geometry, cluster_id and rank, mcp_level and mcp area
        mcp_sigloc_poly_l.append(mcp_sigloc_poly)
    mcp_sigloc_poly = pd.concat(mcp_sigloc_poly_l)

    # (b) get mcp geometry (based on users median MCP area) for those clusters that are represented by point or line geometry
    mcp_sigloc_nopoly = mcp_sigloc_poly[mcp_sigloc_poly['sigloc_mcp_area_m2'] == 0]
    mcp_sigloc_poly = mcp_sigloc_poly[mcp_sigloc_poly['sigloc_mcp_area_m2']!= 0]

    if not mcp_sigloc_nopoly.empty:
        # get median MCP area by user
        # get user id
        mcp_sigloc_poly[['uid', 'u_cluster']] = mcp_sigloc_poly['cluster_id'].str.split('_', n=1, expand=True)
        # get median mcp area by user
        u_mcp_area_median = mcp_sigloc_poly.groupby('uid')['sigloc_mcp_area_m2'].median().reset_index()
        u_mcp_area_median.rename(columns={'sigloc_mcp_area_m2':'u_median_sigloc_mcp_area_m2'}, inplace=True)

        # add median mcp area to clusters with the same coordinates
        rank_clustered_stppts_issues_id = mcp_sigloc_nopoly['cluster_id'].unique().tolist()
        rank_clustered_stppts_issues = rank_clustered_stppts[rank_clustered_stppts['cluster_id'].isin(rank_clustered_stppts_issues_id)]
        # only need one point representing the cluster
        rank_clustered_stppts_issues = rank_clustered_stppts_issues.drop_duplicates(subset='cluster_id')
        rank_clustered_stppts_issues = rank_clustered_stppts_issues.merge(u_mcp_area_median, on='uid', how='left')
        # get radius for buffer to have the same area as the median MCP of the user
        # radius = squareroot of area/pi
        rank_clustered_stppts_issues['b_radius'] = np.sqrt((rank_clustered_stppts_issues['u_median_sigloc_mcp_area_m2']/np.pi))
        # buffer to get a replacement MCP geometry
        rank_clustered_stppts_issues = rank_clustered_stppts_issues.set_geometry('geometry')
        rank_clustered_stppts_issues['mcp_geometry_basedon_median_area'] = rank_clustered_stppts_issues.buffer(rank_clustered_stppts_issues['b_radius'])
        rank_clustered_stppts_issues = rank_clustered_stppts_issues.set_geometry('mcp_geometry_basedon_median_area')
        rank_clustered_stppts_issues['mcp_area_m2'] = rank_clustered_stppts_issues.area 
        # only interested in cluster_id and mcp_geometry
        rank_clustered_stppts_issues = rank_clustered_stppts_issues[['cluster_id', 'mcp_geometry_basedon_median_area']].copy()

        # combine final mcp_sigloc_poly
        mcp_sigloc_nopoly = mcp_sigloc_nopoly.merge(rank_clustered_stppts_issues, on= 'cluster_id', how='left')
        # tidy up df
        mcp_sigloc_nopoly.drop(columns='geometry', inplace=True)
        mcp_sigloc_nopoly.set_geometry('mcp_geometry_basedon_median_area', inplace=True)
        mcp_sigloc_nopoly.rename_geometry('geometry', inplace=True)
        # recalulate area
        mcp_sigloc_nopoly['sigloc_mcp_area_m2'] = mcp_sigloc_nopoly.area

        # join no poly back to poly
        mcp_sigloc_poly = pd.concat([mcp_sigloc_poly, mcp_sigloc_nopoly])
        # print(mcp_sigloc_poly.geom_type.unique())

    # (c) add info on mcp geometries
    mcp_sigloc_poly = get_mcp_info(mcp_sigloc_poly) # returns centroid geometry of MCP, as well as info on longest line
    
    return mcp_sigloc_poly
