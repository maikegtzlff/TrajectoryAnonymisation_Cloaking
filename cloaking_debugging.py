#%% import libraries and set working directory
import os 
import gc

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
#%%
u_clked_df.to_parquet('E:/data/output/top100users_alltime_maike_test_all/cloaking/u_clked_sig2_100150m.parquet')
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

#%% look at information loss by tid vs trajectory length
traj_gdf_nf_active_desc_stps_senpts_rmvd.groupby('uid')['n_pts_raw'].unique().reset_index().head() # 'n_pts_raw' is by user, not trajectory
#%% get n_pts_raw by trajectory id (to compare information loss to trajectory length)
traj_gdf_nf_active_desc_stps = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_gdf_nf_active_desc_stps.parquet')
traj_gdf_nf_active_desc_stps['n_pts_tid_raw'] = traj_gdf_nf_active_desc_stps.groupby('tid')['point_id'].transform('count')
#%% look at trajectory length
print(traj_gdf_nf_active_desc_stps['t_l_m'].isna().unique()) # True, why
l_0 = traj_gdf_nf_active_desc_stps[traj_gdf_nf_active_desc_stps['t_l_m'].isna()]
n_l_0 = l_0.groupby(['tid'])['point_id'].size().reset_index() # trajectories with only 1 of two points
n_l_0
# tid = date + uid, --> user only had one location recorded that day
#%%
group_sizes = l_0.groupby(['tid'])['point_id'].size()
# Step 2: Get the unique values of the group sizes
unique_sizes = group_sizes.unique()
# Step 3: Count how often each unique size occurs
size_counts = group_sizes.value_counts()
size_counts
#point_id
#1    411
#2     14
#%% trajectory length for trajecories with 1 point can be set to 0
n_l_0.rename(columns={'point_id':'tid_n_point_id'}, inplace=True) # equals n_pts_tid_raw, no merge required
l_0 = l_0.merge(n_l_0, on='tid', how='left')
l_0

#%% look at trajectories with 2 points but nan length
l_0_2 = l_0[l_0['n_pts_tid_raw']==2]
l_0_2
#%% are points duplicates?
duplicates_check = l_0_2.groupby('tid')['geom'].nunique()
# Step 2: Check if all values in 'point_id' are duplicates (i.e., only one unique value in the group)
all_duplicates = duplicates_check == 1
all_duplicates # true if duplicate
#%% map points, coloured by tid
l_0_2.explore(tiles='CartoDB Positron', column='tid')
#%% look at trajectory by trajectory
import matplotlib.pyplot as plt

grouped = l_0_2.groupby('tid')

for t, group in grouped:
    # Create a new figure for each group to avoid overlapping
    fig, ax = plt.subplots(figsize=(8, 8))  # Adjust the size as needed
    group.plot(ax=ax, color='red', legend=True)  # Plot the group
    ax.set_title(f"Group {t}")  # Set the title as the tid value
    plt.show()  # Show the plot for this group
#%%
import geopandas as gpd
from shapely.geometry import Point

# Assuming l_0_2 is your GeoDataFrame and 'tid' is the grouping column

grouped = l_0_2.groupby('tid')

for t, group in grouped:
    # Ensure the geometry column is of type Point and has a CRS set (e.g., WGS84 or UTM)
    if group.crs is None:
        print(f"Group {t} doesn't have a CRS set.")
        continue
    
    # Calculate distance between every pair of points in the group
    distances = []
    for i, point1 in group.iterrows():
        for j, point2 in group.iterrows():
            if i < j:  # To avoid double-counting (e.g., (i,j) and (j,i))
                dist = point1.geometry.distance(point2.geometry)
                distances.append((i, j, dist))
    
    # Print the distances or process further
    print(f"Distances within group {t}:")
    for i, j, dist in distances:
        print(f"Distance between point {i} and point {j}: {dist} units")

# distances are close to 0, replace nan with 0


#%%
#%% replace t_l_m nan with 0
traj_gdf_nf_active_desc_stps['t_l_m_0'] = traj_gdf_nf_active_desc_stps['t_l_m'].fillna(0)
tid_npts = traj_gdf_nf_active_desc_stps[['tid', 'n_pts_tid_raw', 't_l_m_0']].copy() # also require information on trajectory length
traj_gdf_nf_active_desc_stps= pd.DataFrame()
del traj_gdf_nf_active_desc_stps
import gc
gc.collect()

tid_npts = tid_npts.drop_duplicates(subset='tid')
tid_npts.to_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/raw_tid_npts.parquet')
#%% add count of points per trajectory to df
#traj_gdf_nf_active_desc_stps_senpts_rmvd = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/traj_gdf_nf_active_desc_stps_senpts_rmvd_length_rog.parquet')
u_clked_df = gpd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/cloaking/u_clked_sig2_100150m.parquet')
tid_npts = pd.read_parquet('E:/data/output/top100users_alltime_maike_test_all/preprocessing/raw_tid_npts.parquet')
tid_npts.rename(columns={'t_l_m_0':'t_l_m_raw_bc'}, inplace=True)

print(len(u_clked_df))
u_clked_df_il = u_clked_df.merge(tid_npts, on='tid', how='outer') # want to keep info on both to identify tid's where infromation loss is 100%
print(len(u_clked_df_il))
# calculate information loss by tid
u_clked_df_il['n_pts_tid_clkd'] = u_clked_df_il.groupby('tid')['point_id'].transform('count')
u_clked_df_il.head()
#%% # calculate information loss by tid
u_clked_df_il.drop_duplicates(subset='tid', inplace = True)
u_clked_df_il['il_tid'] = round(((u_clked_df_il['n_pts_tid_clkd'] - u_clked_df_il['n_pts_tid_raw']) / u_clked_df_il['n_pts_tid_raw']) * 100, 2)*-1
u_clked_df_il.head()
#%% # length in km
u_clked_df_il['t_l_km_raw_bc'] = u_clked_df_il['t_l_m_raw_bc']/1000
#%% scatter plot information loss vs trajectory length
import seaborn as sns

sns.scatterplot(data=u_clked_df_il, x='t_l_km_raw_bc', y='il_tid', alpha=0.5)
plt.title('cloaking two significant locations at 100 to 150m')
plt.xlabel('trajectory length (km)')
plt.ylabel('information loss (%) by trajectory')




#%% get change in points per trajectory (i.e., information loss)
n_pts_tid_senptsrmvd = traj_gdf_nf_active_desc_stps_senpts_rmvd.groupby('tid').size().reset_index()
n_pts_tid_clkd = u_clked_df.groupby('tid').size().reset_index()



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
