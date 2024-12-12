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

# (c) add info on mcp geometries
mcp_sigloc_poly = mcp.get_mcp_info(mcp_sigloc_poly) # returns centroid geometry of MCP, as well as info on longest line
mcp_sigloc_poly.head()



#%% get randomly displaced centroid and buffer for each MCP
%%time
reload(clk)
cloaking_dist = range(100,151)
mcp_covered =  clk.get_increased_cloaking_geom(mcp_sigloc_poly, cloaking_dist, n_iteration=100, dist_increase= 51, max_cloaking_dist = 5000)
mcp_covered








#####################################################






#%% cloaking (and metrics)

