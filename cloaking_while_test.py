#%% test for user with biggest MCPs
cp_gdf.sort_values('area', ascending = False).head()
# '53d2729719dbdd937dc6ce9785d507034fc5ade0'
#%% a smaller mcp for this user
u_mcp = cp_gdf[cp_gdf['id'].str.startswith('53d2729719dbdd937dc6ce9785d507034fc5ade0')]
u_mcp.sort_values('area').head(10) # all areas are too large to be covered by 100 to 150m cloaking...


#%%  look at one user and 2 large clusters locations
# cluster_id 20 and 5
# '53d2729719dbdd937dc6ce9785d507034fc5ade0_20'
# '53d2729719dbdd937dc6ce9785d507034fc5ade0_5'
t_u = traj_gdf_nf_a_2193[traj_gdf_nf_a_2193['uid'] == '53d2729719dbdd937dc6ce9785d507034fc5ade0']
l_mcp_u = cp_gdf[cp_gdf['id'].isin(['53d2729719dbdd937dc6ce9785d507034fc5ade0_20', '53d2729719dbdd937dc6ce9785d507034fc5ade0_5', '53d2729719dbdd937dc6ce9785d507034fc5ade0_3', '53d2729719dbdd937dc6ce9785d507034fc5ade0_10'])]

# prep mcp for function - aka at mcp centroid geometry etc
l_mcp_u_info = get_mcp_info_f(l_mcp_u)
l_mcp_u_info.head()





#%% functions to cloak one user 
def get_cloaking_mcp_iteration(gdf_mcp, cloakingdist_m, n_iteration = 500): 
    
    # (1) generate buffered random point aka 'cloaking_geometry'
    gdf_cloakingarea = dicplcmt.get_cloakingbuffer_range(gdf_mcp, cloakingdist_m)

    # (2) ensure mcp is fully covered by cloaking area
    gdf_cloakingarea['mcp_covered'] = gdf_cloakingarea.apply(dicplcmt.check_mcp_fullycloaked, axis=1)
    # subset mcp's fully covered by cloaking area
    gdf_cloakingarea_covered = gdf_cloakingarea[gdf_cloakingarea['mcp_covered'] == True]
    gdf_cloakingarea_covered['mcp_covered_loop'] = 0

    print('number of MCPs covered in first try:', len(gdf_cloakingarea_covered))
    print(' ')

    gdf_cloakingarea_refresh = gdf_cloakingarea[gdf_cloakingarea['mcp_covered'] != True]
    # drop clusters with no MCP
    gdf_cloakingarea_refresh.dropna(subset=['cluster_id'], inplace=True)
    
    # (3) genereate cloaking area until MCP is covered
    i_loop = 0
    covered_arefresh = []
    while i_loop < n_iteration and not gdf_cloakingarea_refresh['mcp_covered'].all():
          # The loop will terminate when either i_loop reaches 500 or all values in 'mcp_covered' are True
          i_loop = i_loop + 1
          print(f'iteration: {i_loop}')
          # (1a) generate random cloaking area
          gdf_cloakingarea_refresh = dicplcmt.get_cloakingbuffer_range(gdf_cloakingarea_refresh, cloakingdist_m)
          # (2a) make sure condition is met
          gdf_cloakingarea_refresh['mcp_covered'] = gdf_cloakingarea_refresh.apply(dicplcmt.check_mcp_fullycloaked, axis=1)
          # store and remove MCPs that are covered
          gdf_cloakingarea_coveredarefresh = gdf_cloakingarea_refresh[gdf_cloakingarea_refresh['mcp_covered'] == True]
          gdf_cloakingarea_coveredarefresh['mcp_covered_loop'] = i_loop
          covered_arefresh.append(gdf_cloakingarea_coveredarefresh)
          print(f'number of MCPs covered in {i_loop}th try:', len(gdf_cloakingarea_coveredarefresh))
          gdf_cloakingarea_refresh = gdf_cloakingarea_refresh[gdf_cloakingarea_refresh['mcp_covered'] != True]

          print('mcp covered', gdf_cloakingarea_refresh['mcp_covered'].all())
          print(' ')
          if i_loop == n_iteration:
               print(f'stopped while loop after {i_loop}th iteration')
    # add MCPs covered in while loop to df
    covered_arefresh_df = pd.concat(covered_arefresh, ignore_index=True)
    gdf_cloakingarea_covered_final = pd.concat([gdf_cloakingarea_covered, covered_arefresh_df], ignore_index=True)
    gdf_cloakingarea_covered_final['mcp_covered_witin_input_range'] = True

    return(gdf_cloakingarea_covered_final, gdf_cloakingarea_refresh)


#%% increase cloaking distance if needed
def get_cloaking_mcp_covered(gdf_mcp: gpd.GeoDataFrame, cloakingdist_m, n_increase = 50, n_iteration = 500):
    
    gdf_cloakingarea_covered_final, gdf_cloakingarea_refresh = get_cloaking_mcp_iteration(gdf_mcp, cloakingdist_m, n_iteration)
    print('inital buffering done')
    
    # (4) increase cloaking distance after 500 iterations
    #if not gdf_cloakingarea_refresh.empty:

    # keep increasing until all MCP are covered
    # while - must be covered at some point, right?
    mcp_covered = []
    og_cloakingdist_m = cloakingdist_m
    while not gdf_cloakingarea_refresh['mcp_covered'].all():
        print(f'mcp not covered by input cloaking distance, creating new random cloaking distance within range and increasing by {n_increase}m')
        # increase the maximum input range to the new minimum, add n_increase (i.e., 50m) as the new maximum
        min_cloakingdist =  max(cloakingdist_m) 
        max_cloakingdist =  min_cloakingdist + n_increase
        cloakingdist_m = range(min_cloakingdist, max_cloakingdist)
        print('range of increased cloaking distance', cloakingdist_m)
        # range not updating as acpected, stays at 

        # check whether MCP is covered by buffer
        gdf_cloakingarea_covered_final_increased, gdf_cloakingarea_refresh = get_cloaking_mcp_iteration(gdf_cloakingarea_refresh, cloakingdist_m, n_iteration)
        print('mcps now covered', len(gdf_cloakingarea_covered_final_increased))
        gdf_cloakingarea_covered_final_increased['mcp_covered_witin_input_range'] = False
        mcp_covered.append(gdf_cloakingarea_covered_final_increased)
        print('mcps that require increased cloaking range', len(gdf_cloakingarea_refresh))

    mcp_covered_increased = pd.concat(mcp_covered, ignore_index=True)

    gdf_cloakingarea_covered_final = pd.concat([gdf_cloakingarea_covered_final, mcp_covered_increased], ignore_index=True)
    gdf_cloakingarea_covered_final['og_input_range'] = str(og_cloakingdist_m)
  
    return(gdf_cloakingarea_covered_final)


#%%
%%time 
# 50 seconds for one user and 4 large MCPs
# range does not include stop value, hence add 1m to range
# same for increasement interval + 1
t_u_cloakingarea_covered_1  = get_cloaking_mcp_covered(gdf_mcp=l_mcp_u_info, cloakingdist_m=range(100,151),  n_increase = 51, n_iteration = 500)
t_u_cloakingarea_covered_1



#%% next: cloaking aka point in polygon
def get_cloaked_traj(gdf_traj_nf: gpd.GeoDataFrame, gdf_mcp: gpd.GeoDataFrame, cloakingdist_m, n_increase = 51, n_iteration = 500):
 
    # (1) generate buffer (within range) around randomly displaced MCP centroid
    cloakingarea_covered  = get_cloaking_mcp_covered(gdf_mcp=gdf_mcp, cloakingdist_m=cloakingdist_m,  n_increase = n_increase, n_iteration = n_iteration)

    # (1) cloaking: point in polygon
    # identify points to remove from trajectory
    points_intersect = gpd.sjoin(gdf_traj_nf, cloakingarea_covered, predicate='intersects') 
    print('points to remove:', type(points_intersect))
    # removing points from trajectory
    cloaked_t = gdf_traj_nf[~gdf_traj_nf.point_id.isin(points_intersect.point_id.unique())]

    # want to keep information on how many trajectories/MCPs have been cloaked at an increased ranged

    return(cloaked_t, points_intersect)

    
#%%
%%time
cloaked_t_u, points_intersect_u = get_cloaked_traj(t_u, l_mcp_u_info, range(100,151))
points_intersect_u #uid

#%% number of trajectory points cloaked by different cloaking distances
# Group by cloaking range and count occurrences
points_intersect_u_ranges = points_intersect_u.groupby(['uid', 'range_cloaking_distance_m']).size()

# Calculate the percentage for each range
ranges_percentages = (points_intersect_u_ranges / points_intersect_u_ranges.sum()) * 100

# Combine the counts and percentages into a DataFrame
result = pd.DataFrame({
    'Count': points_intersect_u_ranges,
    'Percentage': ranges_percentages
})

result

#%%
m = u_mcp.explore(color='red')
points_intersect_u.explore(m=m, style_kwds={"fillOpacity": 0.01})
l_mcp_u_info.geometry.explore(m=m, color='black')
#%% update get info on mcp function
def get_mcp_info_f(mcp_gdf):
    # remove MCP where area is 0 (geometry problems)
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
    
    # not needed as we dropped the id column
    # rename columns to match other df
    # mcp_gdf_d.rename(columns={'id':'cluster_id'}, errors='raise', inplace='True')
    
    # get info on mcp type
    mcp_gdf_d['centroid_type']= mcp_gdf.MCP_type.unique()[0] 

    # get centroid of mcp and set geometry to centroid
    mcp_gdf_d['mcp_centroid_geometry'] = mcp_gdf_d.centroid
    mcp_gdf_d.rename(columns={'geometry':'mcp_geometry'}, inplace=True) # rename original geometry colums
    mcp_gdf_d.set_geometry('mcp_centroid_geometry', inplace=True)

    return(mcp_gdf_d)


#%% function to apply cloaking to each users individually
def get_cloaked_traj_final(gdf_traj_nf: gpd.GeoDataFrame, 
                           gdf_mcp: gpd.GeoDataFrame, clustered_ranked, siglvl, 
                           cloakingdist_m, n_increase = 51, n_iteration = 500, 
                           expected_crs=2193):
    
    # (0) check input requirements
    # trajectory must be a gdf in 2193
    if gdf_traj_nf.crs != expected_crs or gdf_mcp.crs != expected_crs: 
        print(f'gdf must be in {expected_crs}, but got {gdf_traj_nf.crs} for gdf_traj_nf, {gdf_mcp.crs} for gdf_mcp') 
        print('transforming crs')
        gdf_traj_nf.to_crs(expected_crs, inplace=True)
        print(gdf_traj_nf.crs)
        gdf_mcp.to_crs(expected_crs, inplace=True)
        print(gdf_mcp.crs)
        print(' ')

    # (1a) prep clusters for merging
    # drop duplicate clusters, only interested in one point represneting the cluster centroid and rank
    clustered_ranked_centroid = clustered_ranked.drop_duplicates(subset=['cluster_id'])

    # set geometry to centroid
    clustered_ranked_centroid['cluster_centroid_geom_2193'] = clustered_ranked_centroid.apply(lambda row: Point(row['centroid_lng_2193'], row['centroid_lat_2193']), axis=1)
    clustered_ranked_centroid.set_geometry('cluster_centroid_geom_2193')
    # clean up df
    # remove columns linked to individual stop points
    clustered_ranked_centroid.drop(columns=['stop_id', 'geometry_stoppoint', 'start_time', 'end_time','traj_id', 'duration_s', 'lng', 'lat', 'cluster', 'lng_2193', 'lat_2193'], inplace=True)
    clustered_ranked_centroid['centroid_type']='cluster_centroid'

    # (1b) link MCP back to clusters to get info on cluster rank etc
    # left join to maintain MCP geometry - aka point geometry of centroid
    # left join to only maintain info on clusters with an MCP
    # rename geometry column, so that geometry of MCP remains as geometry for gpd after merge
    clustered_ranked_centroid.rename(columns={'geometry': 'cluster_geometry'}, inplace=True)
    mcp_ranked = gdf_mcp.merge(clustered_ranked_centroid,  left_on='id', right_on='cluster_id', how='left')
    print(type(gdf_mcp))
    print(type(clustered_ranked_centroid))
    print(type(mcp_ranked))


    # (1c) subset MCPs based on level of significance
    mcp_sig = mcp_ranked.loc[mcp_ranked['rank'] <= siglvl].reset_index(drop=True)

    # (1d) pre-process MCPs (find width and centroid)
    l_mcp_u_info = get_mcp_info_f(mcp_sig)
    print('got MCP length and centroid')



    # (2) apply cloaking by user
    t_cloaked_list = [] # empty list for cloaked trajectories
    t_ptsintersect_list = [] # empty list for cloaked points

    grouped = gdf_traj_nf.groupby('uid')
    
    # 'subset' trajectories by user
    for u, t_u in grouped:
        print('name:', u) # uid
        print('number of points by user ', len(t_u))

        # select mcp for this user
        cloakingarea_u = l_mcp_u_info.loc[l_mcp_u_info['uid'] == u].reset_index(drop=True)

        # CLOAKING
        cloaked_t_u, points_intersect_u = get_cloaked_traj(t_u, cloakingarea_u, cloakingdist_m, n_increase, n_iteration)

        # add info on significance level cloaked
        cloaked_t_u['sig_rank_cloaked'] = siglvl
        cloaked_t_u['og_cloaking_range'] = str(cloakingdist_m)
        points_intersect_u['sig_rank_cloaked'] = siglvl

        # appending to list
        t_cloaked_list.append(cloaked_t_u)
        t_ptsintersect_list.append(points_intersect_u)

    cloaked_t_gdf = pd.concat(t_cloaked_list)
    ptscloaked_gdf = pd.concat(t_ptsintersect_list)


    return(cloaked_t_gdf, ptscloaked_gdf)

#%%
import c_RandomBuffer_range as dicplcmt
from importlib import reload
reload(dicplcmt)
import c_mcp_displacement as mcp

import geopandas as gpd
import shapely
from shapely import Point
import pandas as pd
import math
import random
#%% test on bigger sample
%%time
t_cloaked_t_gdf, t_ptscloaked_gdf = get_cloaked_traj_final(t_u, l_mcp_u, c_dist_stp_r10, 5, range(100, 151))
t_cloaked_t_gdf.head()
#%%
t_ptscloaked_gdf.columns
#%% rename columns
t_ptscloaked_gdf_cr = t_ptscloaked_gdf.copy()
t_ptscloaked_gdf_cr.reset_index(inplace=True)

# New column names
new_column_names = [['nzl', 'uid_left', 'lat', 'lng', 'unix_timestamp', 'geom',
       'datetime_gmt', 'datetime_gmt_tz', 'datetime', 'date', 'tid',
       'point_id', 'geometry', 'hour', 'proxy_poi', 's_to_previous_point',
       'index_right', 'cluster_id_17', 'area', 'mcp_geometry', 'centroid_type_x',
       'uid_right', 'cluster_id_22', 'sum_time_cluster_sec',
       'sum_time_allclusters_sec', 'ratio_duration_cluster',
       'n_visits_total_cluster', 'n_visits_total_u', 'ratio_freq_cluster',
       'w_average', 'rank', 'centroid_lat_2193', 'centroid_lng_2193',
       'geometry_centroid', 'distance_stpc_m', 'max_dist_centroid_m',
       'cluster_geometry', 'cluster_centroid_geom_2193', 'centroid_type_y',
       'densified_geometry', 'longestline', 'length_ll_m', 'centroid_type',
       'mcp_centroid_geometry', 'randPoint_2193', 'range_cloaking_distance_m',
       'cloaking_distance_m', 'mcp_covered', 'mcp_covered_loop',
       'mcp_covered_witin_input_range', 'og_input_range', 'sig_rank_cloaked']]

# Rename columns
t_ptscloaked_gdf_cr.columns = new_column_names

t_ptscloaked_gdf_cr['cluster_id_17'].equals(t_ptscloaked_gdf_cr['cluster_id_22'])
#%%
t_ptscloaked_gdf_cr['cluster_id_17'].reset_index(drop=True).equals(t_ptscloaked_gdf_cr['cluster_id_22'].reset_index(drop=True))
#%%
mask = t_ptscloaked_gdf_cr['cluster_id_17'] != t_ptscloaked_gdf_cr['cluster_id_22']
#%%
df_not_equal = t_ptscloaked_gdf_cr[t_ptscloaked_gdf_cr['cluster_id_17'] != t_ptscloaked_gdf_cr['cluster_id_22']]
df_not_equal
#%%
# Use the mask to filter the DataFrame
df_not_equal = t_ptscloaked_gdf_cr[mask]
df_not_equal

#%%
c17 = t_ptscloaked_gdf_cr['cluster_id_17'].copy().reset_index(drop=True)
c22 = t_ptscloaked_gdf_cr['cluster_id_22'].copy().reset_index(drop=True)
print(type(c17))
print(type(c22))
#%%
c17.equals(c22) # False
#%%
print(c17.columns) #MultiIndex([('cluster_id_17',)],

c17.rename(columns={'cluster_id_17':'cluster_id'}, errors='raise', inplace='True') #KeyError: "['cluster_id_17'] not found in axis"

c22.rename(columns={'cluster_id_22':'cluster_id'}, errors='raise', inplace='True')


c17 == c22 #ValueError: Can only compare identically-labeled (both index and columns) DataFrame objects



#%% two cluster_id columns for some reason
t_ptscloaked_gdf.groupby(['uid_left', 'cluster_id'])['cloaking_distance_m'].apply(lambda x: x.unique())


######################################
######################################
######################################
#%%#
#%%
import c_RandomBuffer_range as dicplcmt
from importlib import reload
reload(dicplcmt)
import c_mcp_displacement as mcp

import geopandas as gpd
import shapely
from shapely import Point
import pandas as pd
import math
import random

# %% function to apply cloaking to each users individually
def get_cloaked_traj_final_prep(gdf_traj_nf: gpd.GeoDataFrame, 
                           gdf_mcp: gpd.GeoDataFrame, clustered_ranked, siglvl, 
                           cloakingdist_m, n_increase = 51, n_iteration = 500, 
                           expected_crs=2193):
    
    # (0) check input requirements
    # trajectory must be a gdf in 2193
    if gdf_traj_nf.crs != expected_crs or gdf_mcp.crs != expected_crs: 
        print(f'gdf must be in {expected_crs}, but got {gdf_traj_nf.crs} for gdf_traj_nf, {gdf_mcp.crs} for gdf_mcp') 
        print('transforming crs')
        gdf_traj_nf.to_crs(expected_crs, inplace=True)
        print(gdf_traj_nf.crs)
        gdf_mcp.to_crs(expected_crs, inplace=True)
        print(gdf_mcp.crs)
        print(' ')

    # (1a) prep clusters for merging
    # drop duplicate clusters, only interested in one point represneting the cluster centroid and rank
    clustered_ranked_centroid = clustered_ranked.drop_duplicates(subset=['cluster_id'])
    # set geometry to centroid
    clustered_ranked_centroid['cluster_centroid_geom_2193'] = clustered_ranked_centroid.apply(lambda row: Point(row['centroid_lng_2193'], row['centroid_lat_2193']), axis=1)
    clustered_ranked_centroid.set_geometry('cluster_centroid_geom_2193')
    # clean up df
    # remove columns linked to individual stop points
    clustered_ranked_centroid.drop(columns=['stop_id', 'geometry_stoppoint', 'start_time', 'end_time','traj_id', 'duration_s', 'lng', 'lat', 'cluster', 'lng_2193', 'lat_2193'], inplace=True)
    clustered_ranked_centroid['centroid_type']='cluster_centroid'

    # (1b) link MCP back to clusters to get info on cluster rank etc
    # left join to maintain MCP geometry - aka point geometry of centroid
    # left join to only maintain info on clusters with an MCP
    # rename geometry column, so that geometry of MCP remains as geometry for gpd after merge
    clustered_ranked_centroid.rename(columns={'geometry': 'cluster_geometry'}, inplace=True)
    mcp_ranked = gdf_mcp.merge(clustered_ranked_centroid,  left_on='id', right_on='cluster_id', how='left')
    print(type(gdf_mcp))
    print(type(clustered_ranked_centroid))
    print(type(mcp_ranked))


    # (1c) subset MCPs based on level of significance
    mcp_sig = mcp_ranked.loc[mcp_ranked['rank'] <= siglvl].reset_index(drop=True)

    # tidy up df
    print(mcp_sig['id'].equals(mcp_sig['cluster_id']), 'expected True')
    if mcp_sig['id'].equals(mcp_sig['cluster_id']):
        mcp_sig.drop(columns=['id'], inplace=True)
    mcp_sig.rename(columns={'centroid_type_x':'MCP_type'}, errors='raise', inplace='True')
    mcp_sig.drop(columns=['centroid_type_y'], inplace=True)

    # (1d) pre-process MCPs (find width and centroid)
    l_mcp_u_info = get_mcp_info_f(mcp_sig)
    print('got MCP length and centroid')

    return(clustered_ranked_centroid, mcp_ranked, mcp_sig, l_mcp_u_info)



#%% test generated inputs for 
%%time
A_clustered_ranked_centroid, B_mcp_ranked, C_mcp_sig, D_l_mcp_u_info = get_cloaked_traj_final_prep(t_u, l_mcp_u, c_dist_stp_r10, 5, range(100, 151))
#%%
print(type(A_clustered_ranked_centroid))
print(A_clustered_ranked_centroid.columns)
A_clustered_ranked_centroid.head()
#%%
print(type(B_mcp_ranked))
print(B_mcp_ranked.columns) # centroid_type_x, centroid_type_y
B_mcp_ranked.head()
#%%
print(type(C_mcp_sig))
print(C_mcp_sig.columns) 
C_mcp_sig.head()
# why is cluster_geometry a point?

#%% output of get_mcp_info_f function
print(type(D_l_mcp_u_info))
print(D_l_mcp_u_info.columns) 
D_l_mcp_u_info.head()



#%% 
def get_cloaked_traj_final_prep_(gdf_traj_nf: gpd.GeoDataFrame, 
                           gdf_mcp: gpd.GeoDataFrame, clustered_ranked, siglvl, 
                           cloakingdist_m, n_increase = 51, n_iteration = 500, 
                           expected_crs=2193):
    
    # (0) check input requirements
    # trajectory must be a gdf in 2193
    if gdf_traj_nf.crs != expected_crs or gdf_mcp.crs != expected_crs: 
        print(f'gdf must be in {expected_crs}, but got {gdf_traj_nf.crs} for gdf_traj_nf, {gdf_mcp.crs} for gdf_mcp') 
        print('transforming crs')
        gdf_traj_nf.to_crs(expected_crs, inplace=True)
        print(gdf_traj_nf.crs)
        gdf_mcp.to_crs(expected_crs, inplace=True)
        print(gdf_mcp.crs)
        print(' ')

    # (1a) prep clusters for merging
    # drop duplicate clusters, only interested in one point represneting the cluster centroid and rank
    clustered_ranked_centroid = clustered_ranked.drop_duplicates(subset=['cluster_id'])
    # set geometry to centroid
    clustered_ranked_centroid['cluster_centroid_geom_2193'] = clustered_ranked_centroid.apply(lambda row: Point(row['centroid_lng_2193'], row['centroid_lat_2193']), axis=1)
    clustered_ranked_centroid.set_geometry('cluster_centroid_geom_2193')
    # clean up df
    # remove columns linked to individual stop points
    clustered_ranked_centroid.drop(columns=['stop_id', 'geometry_stoppoint', 'start_time', 'end_time','traj_id', 'duration_s', 'lng', 'lat', 'cluster', 'lng_2193', 'lat_2193'], inplace=True)
    clustered_ranked_centroid['centroid_type']='cluster_centroid'

    # (1b) link MCP back to clusters to get info on cluster rank etc
    # left join to maintain MCP geometry - aka point geometry of centroid
    # left join to only maintain info on clusters with an MCP
    # rename geometry column, so that geometry of MCP remains as geometry for gpd after merge
    clustered_ranked_centroid.rename(columns={'geometry': 'cluster_geometry'}, inplace=True)
    mcp_ranked = gdf_mcp.merge(clustered_ranked_centroid,  left_on='id', right_on='cluster_id', how='left')
    print(type(gdf_mcp))
    print(type(clustered_ranked_centroid))
    print(type(mcp_ranked))


    # (1c) subset MCPs based on level of significance
    mcp_sig = mcp_ranked.loc[mcp_ranked['rank'] <= siglvl].reset_index(drop=True)

    # tidy up df
    print(mcp_sig['id'].equals(mcp_sig['cluster_id']), 'expected True')
    if mcp_sig['id'].equals(mcp_sig['cluster_id']):
        mcp_sig.drop(columns=['id'], inplace=True)
    mcp_sig.rename(columns={'centroid_type_x':'MCP_type'}, errors='raise', inplace='True')
    mcp_sig.drop(columns=['centroid_type_y'], inplace=True)

    # (1d) pre-process MCPs (find width and centroid)
    l_mcp_u_info = get_mcp_info_f(mcp_sig)
    print('got MCP length and centroid')


    # (2) apply cloaking by user
    t_cloaked_list = [] # empty list for cloaked trajectories
    t_ptsintersect_list = [] # empty list for cloaked points

    grouped = gdf_traj_nf.groupby('uid')
    
    # 'subset' trajectories by user
    for u, t_u in grouped:
        print('name:', u) # uid
        print('number of points by user ', len(t_u))

        # select mcp for this user
        cloakingarea_u = l_mcp_u_info.loc[l_mcp_u_info['uid'] == u].reset_index(drop=True)

        # CLOAKING
        cloaked_t_u, points_intersect_u = get_cloaked_traj(t_u, cloakingarea_u, cloakingdist_m, n_increase, n_iteration)

        # add info on significance level cloaked
        cloaked_t_u['sig_rank_cloaked'] = siglvl
        cloaked_t_u['og_cloaking_range'] = str(cloakingdist_m)
        points_intersect_u['sig_rank_cloaked'] = siglvl

        # appending to list
        t_cloaked_list.append(cloaked_t_u)
        t_ptsintersect_list.append(points_intersect_u)

    cloaked_t_gdf = pd.concat(t_cloaked_list)
    ptscloaked_gdf = pd.concat(t_ptsintersect_list)


    return(cloaked_t_gdf, ptscloaked_gdf)
#%%
%%time
t_cloaked_t_gdf_, t_ptscloaked_gdf_ = get_cloaked_traj_final_prep_(t_u, l_mcp_u, c_dist_stp_r10, 5, range(100, 151))
t_cloaked_t_gdf_.head()
#%%
print(t_ptscloaked_gdf_.columns)
t_ptscloaked_gdf_.head()



#%%
%%time






    #%%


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