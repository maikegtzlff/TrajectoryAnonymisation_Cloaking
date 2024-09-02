#%%
import c_RandomBuffer_range as dicplcmt
from importlib import reload
reload(dicplcmt)
import c_mcp_displacement as mcp
#from shapely import LineString, segmentize
#from itertools import combinations

import geopandas as gpd
import shapely
from shapely import Point
import pandas as pd
import math
import random


#%% functions to cloak one user 
def get_cloaking_mcp(gdf_traj_nf: gpd.GeoDataFrame, gdf_mcp: gpd.GeoDataFrame, cloakingdist_m, expected_crs=2193): 
    # (0) check input requirements
    # trajectory must be a gdf in 2193
    if gdf_traj_nf.crs != expected_crs or gdf_mcp.crs != expected_crs: 
        print(f'gdf must be in {expected_crs}, but got {gdf_traj_nf.crs} for gdf_traj_nf, {gdf_mcp.crs} for gdf_mcp') 
        print('transforming crs')
        gdf_traj_nf.to_crs(expected_crs, inplace=True)
        print(gdf_traj_nf.crs)
        gdf_mcp.to_crs(expected_crs, inplace=True)
        print(gdf_mcp.crs)
    
    # (1) generate buffered random point
    gdf_cloakingarea = dicplcmt.get_cloakingbuffer_range(gdf_mcp, cloakingdist_m)

    # (2) ensure mcp is fully covered by cloaking area
    gdf_cloakingarea['mcp_covered'] = gdf_cloakingarea.apply(dicplcmt.check_mcp_fullycloaked, axis=1)
    # subset mcp's fully covered by cloaking area
    gdf_cloakingarea_covered = gdf_cloakingarea[gdf_cloakingarea['mcp_covered'] == True]
    gdf_cloakingarea_refresh = gdf_cloakingarea[gdf_cloakingarea['mcp_covered'] != True]
    # drop clusters with no MCP
    gdf_cloakingarea_refresh.dropna(subset=['cluster_id'], inplace=True)
    # genereate cloaking area until MCP is covered
    i_loop = 0
    while i_loop < 500 and not gdf_cloakingarea_refresh['mcp_covered'].all():
          i_loop = i_loop + 1
          print(f'iteration: {i_loop}')
          # (1a) generate random cloaking area
          gdf_cloakingarea_refresh = dicplcmt.get_cloakingbuffer_range(gdf_cloakingarea_refresh, cloakingdist_m)
          # (2a) make sure condition is met
          gdf_cloakingarea_refresh['mcp_covered'] = gdf_cloakingarea_refresh.apply(dicplcmt.check_mcp_fullycloaked, axis=1)
    # combine the two df if while loop was successful, otherwise increase cloaking distance
    if gdf_cloakingarea_refresh['mcp_covered'].all():
          gdf_cloakingarea_allc = pd.concat([gdf_cloakingarea_covered, gdf_cloakingarea_refresh], ignore_index=True)    
    # increase cloaking distance if while loop was not successful
    else:
          print('mcp not covered by input cloaking distance, creating new random cloaking distance within range and increasing by 50m')
          cloakingdist_m_inreased = random.choice(cloakingdist_m)
          while not gdf_cloakingarea_refresh['mcp_covered'].all():
                # increase cloaking distance
                #cloakingdist_m_inreased = cloakingdist_m_inreased + 50
                #print(f'cloaking at {cloakingdist_m_inreased}')
                # (1b) generate random cloaking area
                gdf_cloakingarea_refresh = dicplcmt.get_cloakingbuffer_range(gdf_cloakingarea_refresh, range(cloakingdist_m_inreased, cloakingdist_m_inreased+50)) # expects rang as input
                # (2b) make sure condition is met
                gdf_cloakingarea_refresh['mcp_covered'] = gdf_cloakingarea_refresh.apply(dicplcmt.check_mcp_fullycloaked, axis=1)
                gdf_cloakingarea_refresh['increased_cloaking_distance_m'] = cloakingdist_m_inreased
          gdf_cloakingarea_allc = pd.concat([gdf_cloakingarea_covered, gdf_cloakingarea_refresh], ignore_index=True)    

    # (3) cloaking: point in polygon
    points_intersect = gpd.sjoin(gdf_traj_nf, gdf_cloakingarea_allc, predicate='intersects') # returns pandas not gdf
    # drop points in polygon / only keep points not in polygon
    cloaked_t = gdf_traj_nf[~gdf_traj_nf.point_id.isin(points_intersect.point_id.unique())]
    # calculate information loss in percentage
    # info_loss_per = 100-((100/len(gdf_traj_nf))*(len(gdf_traj_nf)-len(cloaked_t)))
    # info_loss_per = (part/ whole) * 100
    # whole = len(gdf_traj_nf)
    # part = len(gdf_traj_nf) - len(cloaked_t)
    info_loss_per = ((len(gdf_traj_nf) - len(cloaked_t))/ len(gdf_traj_nf)) * 100

    print('per of trajectory points removed for user: ', info_loss_per)

    # (4) add info on cloaking to cloaked trajectory
    # get mcp percentage
    cloaked_t['mcp'] = gdf_mcp.centroid_type_x.dropna().unique()[0].split('_')[0]
    cloaked_t['range_cloaking_radius_m'] = str(cloakingdist_m)
    cloaked_t['u_info_loss_per'] = info_loss_per

    return(cloaked_t, info_loss_per, gdf_cloakingarea_allc)




#%% function to cloak multiple users
def get_cloaking_mcp_u(traj_gdf, mcp_gdf_ranked, cloaking_dist_m, siglvl):
    t_cloaked_list = [] # empty list for cloaked trajectories
    cloakingarea_list = [] # empty list for cloaking areas

    grouped = traj_gdf.groupby('uid')
    
    # 'subset' trajectories by user
    for u, t_u in grouped:
        print('name:', u) # uid
        print('number of points by user ', len(t_u))

        # select mcp for this user
        cloakingarea_u = mcp_gdf_ranked.loc[mcp_gdf_ranked['uid'] == u].reset_index(drop=True)
        # subset rank of significant location
        cloakingarea_u_r = cloakingarea_u.loc[cloakingarea_u['rank'] <= siglvl].reset_index(drop=True)
        print(f'number of buffers based on {siglvl} significant locations of user ', cloakingarea_u_r.shape[0]) # as many buffers as significant locations
        # these are not buffers yet, these are the input MCPs accprding to significance level

        # cloaking
        cloaked_trajectory, info_loss, cloakingarea_gdf = get_cloaking_mcp(t_u, cloakingarea_u_r, cloaking_dist_m)
        # different buffers have the same size, distance should be random for each buffer.

        # add info on significance level cloaked
        cloaked_trajectory['sig_rank_cloaked'] = siglvl

        # appending to list
        t_cloaked_list.append(cloaked_trajectory)
        cloakingarea_list.append(cloakingarea_gdf)

    cloaked_t_gdf = pd.concat(t_cloaked_list)
    cloakingarea_gdf = pd.concat(cloakingarea_list)

    # return cloakingarea_gdf?
    return(cloaked_t_gdf, cloakingarea_gdf)




#%% function to get centroid and maxium lenght of MCP/ width of MCP
def get_mcp_info(mcp_gdf):
    # remove MCP where area is 0 (geometry problems)
    n_mcp_b = len(mcp_gdf)
    mcp_gdf_d = mcp_gdf.drop(mcp_gdf[mcp_gdf['area'] == 0].index) # dropping clusters because their MCP is 0
    print('number of mcp with 0m2 removed:', len(mcp_gdf) - len(mcp_gdf_d))

    # Create a column of densified geometry (vertices inserted every x distance).
    # Shorter length = more accurate longest line but longer computation time. Start with a high value and lower it,
    # until the accuracy of the longest line is acceptable. Otherwise the script will be very slow for large datasets.
    mcp_gdf_d['densified_geometry'] = mcp_gdf_d.apply(
        lambda x: shapely.segmentize(geometry=x.geometry, max_segment_length=100), axis=1) #Insert extra vertices every 100 m.
    mcp_gdf_d['longestline'] = mcp_gdf_d.densified_geometry.apply(mcp.get_longestline) #Apply the function
    # get length of longest line
    mcp_gdf_d['length_ll_m'] = mcp_gdf_d['longestline'].length
    # rename columns to match other df
    mcp_gdf_d.rename(columns={'id':'cluster_id'}, errors='raise', inplace='True')
    # get info on mcp type
    mcp_gdf_d['centroid_type']='95mcp_centroid'

    # get centroid of mcp and set geometry to centroid
    mcp_gdf_d['mcp_centroid_geometry'] = mcp_gdf_d.centroid
    mcp_gdf_d.rename(columns={'geometry':'mcp_geometry'}, inplace=True) # rename original geometry colums
    mcp_gdf_d.set_geometry('mcp_centroid_geometry', inplace=True)

    return(mcp_gdf_d)

#%% function for cloaking
def get_cloaked_traj(traj_nf, clustered_ranked, mcp_gdf, cloaking_dist_m, siglvl):
    
    # (1) prep clusters for merging
    # drop duplicate clusters, only interested in one point represneting the cluster centroid and rank
    clustered_ranked_centroid = clustered_ranked.drop_duplicates(subset=['cluster_id'])
    # set geometry to centroid
    clustered_ranked_centroid['cluster_centroid_geom_2193'] = clustered_ranked_centroid.apply(lambda row: Point(row['centroid_lng_2193'], row['centroid_lat_2193']), axis=1)
    clustered_ranked_centroid.set_geometry('cluster_centroid_geom_2193')
    # clean up df
    # remove columns linked to individual stop points
    clustered_ranked_centroid.drop(columns=['stop_id', 'geometry_stoppoint', 'start_time', 'end_time','traj_id', 'duration_s', 'lng', 'lat', 'cluster', 'lng_2193', 'lat_2193'], inplace=True)
    clustered_ranked_centroid['centroid_type']='cluster_centroid'

    #(2) link MCP back to clusters to get info on cluster rank etc
    # get info on MCP - adds length of longest line in m and finds centroid
    mcp_info = get_mcp_info(mcp_gdf)
    # right join to maintain MCP geometry - aka point geometry of centroid
    mcp_ranked = mcp_info.merge(clustered_ranked_centroid,  on='cluster_id', how='right')

    # (3) cloaking noise filtered trajectories
    cloaked_t_df, cloakingarea_t_gdf = get_cloaking_mcp_u(traj_nf, mcp_ranked, cloaking_dist_m, siglvl)
    return(cloaked_t_df, cloakingarea_t_gdf)