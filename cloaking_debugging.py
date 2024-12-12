#%% import libraries and set working directory
import os 
#os.chdir(r'\\tsclient\R\AdvancedCloaking')
#os.chdir('R:/AdvancedCloaking/data/')
#os.chdir('/Volumes/ressci202400127-anonymisationdata/AdvancedCloaking/data/')
os.chdir('E:/')
print('current working directory:', os.getcwd())
import geopandas as gpd
import pandas as pd
import numpy as np


import movingpandas as mpd
import warnings
warnings.filterwarnings("ignore")

from importlib import reload
import p_preprocessing as pping
import datetime as dt




#%% data sample specific
#sample_loc = 'London, United Kingdom'
#sample_loc_dt = 'Europe/London'
sample_loc = 'Auckland, New Zealand'
sample_loc_dt = 'Pacific/Auckland'
mcp_level = 95
local_crs = 2193
# 2193 for nzgd2000 
# 27700 for OSGB36

#%% trajectories, sensitive points removed
traj_gdf_nf_active_desc_stps_senpts_rmvd = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_gdf_nf_active_desc_stps_senpts_rmvd_length_rog.parquet')
# 44GB of RAM when loaded, more while loading (over 60)
#%% CLUSTERING - cluster stop points, and ranking clusters for cloaking
%%time 
traj_stop_points = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_stop_points.parquet') 

import s_clustering as clst
reload(clst)
rank_clustered_stppts = clst.get_ranked_clusters(traj_stop_points, 0.06, 4)

import gc
traj_stop_points = pd.DataFrame()
del traj_stop_points
gc.collect()
# cluster_centroid_ranked # no function is referencing the centroid, no need for get_ranked_clusters to even calcualte the centroids

#%% CLOAKING
# prep data: only one uid column, crs in m
# remove duplicate columns
rank_clustered_stppts = pping.get_crs_projected(rank_clustered_stppts, expected_crs=local_crs)
rank_clustered_stppts['lng'] = rank_clustered_stppts.geometry.x
rank_clustered_stppts['lat'] = rank_clustered_stppts.geometry.y
print('cluster size (# of stop points):\n',rank_clustered_stppts.groupby('cluster_id')['stop_id'].size().reset_index())

rank_clustered_stppts.rename(columns={'uid_x': 'uid'}, inplace=True)
# store clustered stop points, i.e., no noise
l_rank_clustered_stppts = rank_clustered_stppts.stop_id.unique().tolist()
len(l_rank_clustered_stppts)


#####################################################
#%% get MCP of clustered stop points
#%%
rank_clustered_stppts.columns
#%%
%%time
import c_mcp_debugging as mcp
reload(mcp)

# ONLY NEED MCP FOR SIG LOC UP TO 10
rank_clustered_stppts = rank_clustered_stppts[rank_clustered_stppts['rank']<=10]

grouped = rank_clustered_stppts.groupby('cluster_id')
mcp_sigloc_poly_l =[]

for i, cluster in grouped:
    mcp_sigloc_poly = mcp.get_mcp(cluster, mcp_level) # returns MCP geometry, cluster_id and rank, mcp_level and mcp area
    mcp_sigloc_poly = mcp.get_mcp_info(mcp_sigloc_poly) # returns centroid geometry of MCP, as well as info on longest line

    mcp_sigloc_poly_l.append(mcp_sigloc_poly)
mcp_sigloc_poly = pd.concat(mcp_sigloc_poly_l)




#%% alternative approach
import c_mcp_debugging as mcp
reload(mcp)

# ONLY NEED MCP FOR SIG LOC UP TO 10
rank_clustered_stppts = rank_clustered_stppts[rank_clustered_stppts['rank']<=10]

# (a) get mcp
grouped = rank_clustered_stppts.groupby('cluster_id')
mcp_sigloc_poly_l =[]

for i, cluster in grouped:
    mcp_sigloc_poly = mcp.get_mcp(cluster, mcp_level) # returns MCP geometry, cluster_id and rank, mcp_level and mcp area
    mcp_sigloc_poly_l.append(mcp_sigloc_poly)
mcp_sigloc_poly = pd.concat(mcp_sigloc_poly_l)

# (b) get mcp geometry (based on users median MCP area) for those clusters that are represented by point or line geometry
mcp_sigloc_nopoly = mcp_sigloc_poly[mcp_sigloc_poly['sigloc_mcp_area_m2'] == 0]
mcp_sigloc_poly = mcp_sigloc_poly[mcp_sigloc_poly['sigloc_mcp_area_m2']!= 0]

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

#%% (c) add info on mcp geometries
mcp_sigloc_poly = mcp.get_mcp_info(mcp_sigloc_poly) # returns centroid geometry of MCP, as well as info on longest line
mcp_sigloc_poly.head()



#%% get randomly displaced centroid and buffer for each MCP
reload(clk)
cloaking_dist = range(100,150)
sigloc_buffered = clk.get_cloaking_geom(mcp_sigloc_poly, cloaking_dist)
sigloc_buffered.head()

#%% what if mcp is not covered fully

#%% repeat cloaking
def get_repeat_cloaking_geom(sigloc_buffered, cloaking_dist, n_iteration=100):
    sigloc_buffered_F = sigloc_buffered[sigloc_buffered['mcp_covered']==False]
    sigloc_covered = sigloc_buffered[sigloc_buffered['mcp_covered']==True]

    i_loop = 0
    covered_arefresh = []

    while i_loop <= n_iteration and not sigloc_buffered_F['mcp_covered'].all():
        # The loop will terminate when either i_loop reaches 100 or all values in 'mcp_covered' are True
        i_loop = i_loop + 1
        print(f'            iteration: {i_loop}')
        # (1a) generate random cloaking area
        # set geometry to MCP centroid
        sigloc_buffered_F.set_geometry('mcp_centroid_geometry', inplace=True)
        # generate cloaking area again
        sigloc_buffered_F = clk.get_cloaking_geom(sigloc_buffered_F, cloaking_dist)
        # store and remove MCPs that are covered
        sigloc_buffered_r = sigloc_buffered_F[sigloc_buffered_F['mcp_covered'] == True]
        sigloc_buffered_r['mcp_covered_loop'] = i_loop
        covered_arefresh.append(sigloc_buffered_r)
        print(f'number of MCPs covered in {i_loop}th try:', len(sigloc_buffered_r))
        sigloc_buffered_F = sigloc_buffered_F[sigloc_buffered_F['mcp_covered'] != True]
        print(f'number of MCPs not covered after {i_loop}th iteration: {len(sigloc_buffered_F)}')

    # add MCPs covered by cloaking area after repeated generation of random cloaking area to df 
    covered_arefresh_df = pd.concat(covered_arefresh)
    sigloc_covered = pd.concat([sigloc_covered, covered_arefresh_df])

    return sigloc_covered, sigloc_buffered_F

#%% increase cloaking distance for remaining MCPs

def get_increased_cloaking_geom(sigloc_buffered, cloaking_dist, n_iteration=100, dist_increase= 51, max_cloaking_dist = 5000):
    sigloc_buffered['og_cloaking_range'] = str(cloaking_dist)
    
    # repeat generation of cloaking geometry until MCP is covered
    sigloc_covered, sigloc_buffered_F = get_repeat_cloaking_geom(sigloc_buffered, cloaking_dist, n_iteration= n_iteration)


    # repeat cloaking with increased cloaking range
    covered_arefresh = []
    max_dist = max(cloaking_dist)

    while max_dist <= max_cloaking_dist and not sigloc_buffered_F['mcp_covered'].all():
        # increase cloaking distance
        min_dist = max(cloaking_dist)
        max_dist = max(cloaking_dist) + dist_increase

        cloaking_dist = range(min_dist, max_dist)
        print(f'increased cloaking distance: {str(cloaking_dist)}')

        # repeat cloaking geometry generation until MCP is fully covered
        sigloc_covered_increased, sigloc_buffered_F = get_repeat_cloaking_geom(sigloc_buffered_F, cloaking_dist, n_iteration=n_iteration)
        sigloc_covered_increased['increased_cloaking_range'] = str(cloaking_dist)
        covered_arefresh.append(sigloc_covered_increased)
    sigloc_covered_increased = pd.concat(covered_arefresh)
    sigloc_covered = pd.concat([sigloc_covered, sigloc_covered_increased])

    return sigloc_covered, sigloc_buffered_F

#%% TEST FUNCTION
%%time
cloaking_dist = range(100,151)
mcp_covered, mcp_not_covered =  get_increased_cloaking_geom(sigloc_buffered, cloaking_dist, n_iteration=100, dist_increase= 51, max_cloaking_dist = 5000)
mcp_covered







#%% test get_cloaking_geom_mcp function
u = rank_clustered_stppts.uid.sample(2).tolist()
# for two random users
sigloc_u = rank_clustered_stppts[rank_clustered_stppts['uid'].isin(u)]
# get matching clusters
c = sigloc_u.cluster_id.unique().tolist()
mcp_sigloc_poly_u = mcp_sigloc_poly[mcp_sigloc_poly['cluster_id'].isin(c)]

# for sig level one
sigloc_u = sigloc_u[sigloc_u['rank'] == 1]
#%%
%%time
import c_cloaking_debugging as clk
reload(clk)
cloakinggeom = clk.get_cloaking_geom_mcp(sigloc_gdf = sigloc_u, mcp_siglocs_centroid_gdf = mcp_sigloc_poly_u, cloakingdist = [range(400,500)], expected_crs = local_crs)
cloakinggeom.head()
#%%
m=sigloc_u.explore(tiles='CartoDB Positron', color='red')
mcp_sigloc_poly_u_mcpgeom = mcp_sigloc_poly_u.set_geometry('mcp_geometry')
mcp_sigloc_poly_u_mcpgeom.explore(m=m, color = 'black', alpha=.7)
cloakinggeom.explore(m=m)

#####################################################






#%% repeat cloaking 100 times to look at median information (and other metrics)
%%time
import c_cloaking_debugging as clk
ni = 100
cloaked_t_final, t_cloaked_rpt_il_raw_df, t_cloaked_rpt_il_df, t_cloaked_rpt_chngL_raw_df, t_cloaked_rpt_chngMCP_raw_df, t_cloaked_rpt_chngRoG_raw_df, t_cloaked_rpt_JSDduration_df, t_cloaked_rpt_JSDLocNum_df, t_cloaked_rpt_JSDrank_sametop10_df, t_cloaked_rpt_JSDrank_newtop10_df  = clk.cloaking_traj(ni, traj_gdf_nf_active_desc_stps_senpts_rmvd, rank_clustered_stppts, [2, 5, 10], mcp_level, [range(100,151), range(200,301), range(400,501)], expected_crs = local_crs)

#%% not automatically exported

