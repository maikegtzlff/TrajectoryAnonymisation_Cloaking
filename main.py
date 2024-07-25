#%% load libraries and data
import os
import pandas as pd
import geopandas as gpd
import datetime

import skmob # for noise filtering

import warnings
warnings.filterwarnings('ignore')

# set wd
os.chdir('D:/DataProcessing/CloakingTrajectories/')


#%% ##### loading and preprocessing data #####
import preprocessing as pp
#%% noise filtering data and making sure users are active on at least 14 days
%%time
df_nf_a, df_rsts = pp.preprocess_traj('D:/RawData/MobilePhoneData/top100users_alltime/maike_test_all.csv', 'UberMediaNear100', 
                 'hashed_id', 'unix_timestamp', 'longitude', 'latitude', 
                 maxspeedkmh=150, ndaysactive=14, aminhour=8, amaxhour=20, npointsactive=12)

df_nf_a
#%%
df_rsts.head()
#%%
#%% saving as csv
df_nf_a.to_csv('output/UberNear/preprocessing/240524_maike_test_all_noisefiltered.csv', index=False)
df_rsts.to_csv('output/UberNear/preprocessing/240524_maike_test_all_noisefiltered_rsts.csv', index=False)


#%% get stop points
%%time
import movingpandas as mpd
import s_stopdetection_2 as stpdt

from importlib import reload
reload(stpdt)

# split this into two tasks: 1st stop detection, 2nd clustered stops with centroid and rank
t_stop_points = stpdt.get_mpd_stop_points(df=df_nf_a, stay_lenght_s=180, stay_diameter_m=65)
#%% saving stops as csv
%%time
t_stop_points.to_csv('output/UberNear/stoppoints/250524_maike_test_all_t_stoppoints_1802_65m.csv', index=False)


#%%cluster stop points, and ranking clusters for cloaking
%%time 
#import s_clustering_final as clst
#from importlib import reload
reload(clst)
rank_clustered_stppts, ranks = clst.get_ranked_clusters(t_stop_points, 0.06, 4)

#%% find cluster centroid and max distance of any stop point within cluster to centroid
#%% cloaking and displacement = find centroid
cluster_c = clst.get_cluster_centroid(rank_clustered_stppts, 2193)
# add info on rank to centroid
cluster_c_ranked = cluster_c.merge(ranks, on=['uid', 'cluster_id'])
cluster_c_ranked

#%% find max distance to centroid


#%% look at median maximum distance between a cluster stop point and the cluster centroid 
c_dist_stp_max = c_dist_stp.loc[c_dist_stp['max_dist_centroid_m'] == True]
c_dist_stp_max['distance_stpc_m'].agg(['median','min', 'max', 'std'])


# %% make a histogram of the distirbution
import seaborn as sns
from matplotlib import pyplot as plt
plt.style.use('ggplot') 
#%%
sns.histplot(data=c_dist_stp_max, x='distance_stpc_m', binwidth=10)
plt.xlabel('distance (m) to centroid')
median_maxdist = c_dist_stp_max['distance_stpc_m'].median()
plt.axvline(median_maxdist, color='blue', ls='--') 
min_ylim, max_ylim = plt.ylim()
plt.text(median_maxdist*1.1, max_ylim*0.9, 'median: {:.1f}m'.format(median_maxdist))
plt.savefig('output/UberNear/displacement/centroid_distance/maxdist_hist.png') 
plt.show()

#%%
print('number of clusters with a max distance over 60m:', len(c_dist_stp_max[c_dist_stp_max.distance_stpc_m>60]))
print('number of clusters with a max distance over 120m:', len(c_dist_stp_max[c_dist_stp_max.distance_stpc_m>120]))
print('number of clusters with a max distance over 200m:', len(c_dist_stp_max[c_dist_stp_max.distance_stpc_m>200]))
print('number of clusters with a max distance over 300m:', len(c_dist_stp_max[c_dist_stp_max.distance_stpc_m>300]))
print('number of clusters with a max distance over 400m:', len(c_dist_stp_max[c_dist_stp_max.distance_stpc_m>400]))
print('number of clusters with a max distance over 500m:', len(c_dist_stp_max[c_dist_stp_max.distance_stpc_m>500]))
print('number of clusters with a max distance over 600m:', len(c_dist_stp_max[c_dist_stp_max.distance_stpc_m>600]))



#%% convex hull for top 10 significant locations
c_dist_stp_r10 = c_dist_stp.loc[c_dist_stp['rank'] <= 10]
c_dist_stp_r10['lng_2193'] = c_dist_stp_r10.geometry.x
c_dist_stp_r10['lat_2193'] = c_dist_stp_r10.geometry.y
c_dist_stp_r10.to_csv('output/UberNear/displacement/mcp/c_dist_stp_r10.csv', index=False)
#%% cloaking will be based on MCP centroid, how to handle the clusters with no MCP?
# MCP dropped when area = 0, do not need to be cloaked in the first place
# other clusters: less than 5 stop points, might not need be to be cloaked?
# some have more than five stops though!


######################################################################
############################## CLOAKING ##############################

#%% LOAD MINIMUM CONVEX HULL POLYGONS (95%, at least 5 observations per cluster)
#%% load data - input for cloaking
# noise filtered trajectories
traj_df_nf_a = pd.read_csv('output/UberNear/preprocessing/230524_150524_maike_test_all_noisefiltered.csv')
traj_gdf_nf_a = gpd.GeoDataFrame(traj_df_nf_a, geometry = gpd.points_from_xy(traj_df_nf_a.lng, traj_df_nf_a.lat), crs='EPSG:4326') 
traj_gdf_nf_a_2193 = traj_gdf_nf_a.to_crs(2193)
traj_gdf_nf_a_2193.crs

# ranked clusteres of stopped
c_dist_stp_r10 = pd.read_csv('output/UberNear/displacement/mcp/c_dist_stp_r10.csv')
c_dist_stp_r10 = gpd.GeoDataFrame(c_dist_stp_r10, geometry = gpd.points_from_xy(c_dist_stp_r10.lng_2193, c_dist_stp_r10.lat_2193), crs='EPSG:2193') 

#%% MCP (90,95, or 99%)
# 95% MCP
cp_gdf = gpd.read_file('output/UberNear/displacement/mcp/sfdf_cp_2.gpkg')
cp_gdf['centroid_type']='95mcp_centroid'

print(cp_gdf.crs)
print(cp_gdf.geometry)
# look at number of clusters
print(len(c_dist_stp_r10.drop_duplicates(subset=['cluster_id']))) # 840
print(cp_gdf.id.nunique()) # 828, lost some clusters because minimum number of points was not met *i.e.,at least 5 points

#%%
%%time

#import c_cloaking as clk
from importlib import reload
reload(clk)

# cp gdf must be 'raw', i.e., load again if already used to ensure function works (geometry error otherwise, might be because geometry is changed from polygon to centroid)
#cp_gdf = gpd.read_file('output/UberNear/displacement/mcp/sfdf_cp_2.gpkg')
#cp_gdf['centroid_type']='95mcp_centroid'

# apply function: cloak trajectories
t_cloaked_95mcp_100_5 = clk.get_cloaked_traj(traj_gdf_nf_a_2193, c_dist_stp_r10, cp_gdf, 100, 2)
t_cloaked_95mcp_100_5










######################################################################
######################################################################

#%% distribution of 95% minimum convex hull maximum width
import seaborn as sns
from matplotlib import pyplot as plt
plt.style.use('ggplot') 
#%%
sns.histplot(data=mcp_ranked, x='length_ll_m', binwidth=10)
plt.xlabel('maximum width (m) of 95% minimum convex hull')
median_maxlength = mcp_ranked['length_ll_m'].median()
plt.axvline(median_maxlength, color='blue', ls='--') 
min_ylim, max_ylim = plt.ylim()
plt.text(median_maxlength*1.1, max_ylim*0.9, 'median: {:.1f}m'.format(median_maxlength))
plt.text(median_maxlength*1.1, max_ylim*0.9, 'median: {:.1f}m'.format(median_maxlength))
plt.savefig('output/UberNear/displacement/mcp/maxlength_hist.png') 
plt.show()
######################################################################