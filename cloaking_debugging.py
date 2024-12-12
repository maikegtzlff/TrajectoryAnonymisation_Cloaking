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
%%time
import c_mcp_debugging as mcp
reload(mcp)

# ONLY NEED MCP FOR SIG LOC UP TO 10
rank_clustered_stppts = rank_clustered_stppts[rank_clustered_stppts['rank']<=10]

mcp_sigloc_poly = mcp.get_sigloc_mcp(rank_clustered_stppts, mcp_level = mcp_level)


#%% get randomly displaced centroid and buffer for each MCP
%%time
import c_cloaking_debugging as clk
reload(clk)
cloaking_dist = range(100,151)
mcp_covered =  clk.get_increased_cloaking_geom(mcp_sigloc_poly, cloaking_dist, n_iteration=100, dist_increase= 51, max_cloaking_dist = 5000)
mcp_covered



#%% cloaking: remove points within cloaking geometry
print(traj_gdf_nf_active_desc_stps_senpts_rmvd.crs)
print(mcp_covered.crs)
#%% cloaking at range 100, 151, sig loc = 2
mcp_covered_sigloc = mcp_covered[mcp_covered['rank']<=2]

#%% for each user
%%time
reload(clk)

u_clked = clk.get_cloaked_traj(traj_gdf_nf_active_desc_stps_senpts_rmvd, mcp_covered_sigloc, local_crs)
u_clked_df = pd.concat(u_clked)
u_clked_df.il_per_u.unique()
#%% scatterplot of information loss vs actual cloaking range
# only one information loss per user
import seaborn as sns
u_clked_df_u = u_clked_df.drop_duplicates('uid')
#%%
import matplotlib.pyplot as plt
sns.histplot(u_clked_df_u['il_per_u'], kde=False)
plt.xlabel("information loss by user")
plt.show()
#%% median information loss of users
print(u_clked_df_u['il_per_u'].median())
print(u_clked_df_u['il_per_u'].min())
print(u_clked_df_u['il_per_u'].max())

#%%
group_sizes = mcp_covered_sigloc.groupby('cloaking_range').size()
per = round((group_sizes / group_sizes.sum() * 100),2).reset_index()
per
#%% look at cloaking range
u_mcp_covered_sigloc = mcp_covered_sigloc[mcp_covered_sigloc['uid'].isin(u_traj_gdf_nf_active_desc_stps_senpts_rmvd.uid.unique())]
u_mcp_covered_sigloc.head()

#%% cloak one user manually
u = traj_gdf_nf_active_desc_stps_senpts_rmvd['uid'].sample(1).tolist()
u_traj_gdf_nf_active_desc_stps_senpts_rmvd = traj_gdf_nf_active_desc_stps_senpts_rmvd[traj_gdf_nf_active_desc_stps_senpts_rmvd['uid'].isin(u)]
u_mcp_covered_sigloc = mcp_covered_sigloc[mcp_covered_sigloc['uid'].isin(u)]
print(f'number of users {traj_gdf_nf_active_desc_stps_senpts_rmvd.uid.nunique()}')
print(f'number of significant locations {mcp_covered_sigloc.cluster_id.nunique()}')
print(f'looking at user {u_traj_gdf_nf_active_desc_stps_senpts_rmvd.uid.unique()}')
print(f'number of significant locations for this user {u_mcp_covered_sigloc.cluster_id.nunique()}')


# check crs is projected for all input gdf
u_traj_gdf_nf_active_desc_stps_senpts_rmvd = clk.crs_is_projected(u_traj_gdf_nf_active_desc_stps_senpts_rmvd, projected_crs=local_crs)
u_mcp_covered_sigloc = clk.crs_is_projected(u_mcp_covered_sigloc, projected_crs=local_crs)


#%% metrics
