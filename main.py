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


#%% LOAD MINIMUM CONVEX HULL POLYGONS (95%, at least 5 observations per cluster)
# HERE 24 July 2024
#%% top 10 significnat locations
c_dist_stp_r10 = pd.read_csv('output/UberNear/displacement/mcp/c_dist_stp_r10.csv')
c_dist_stp_r10 = gpd.GeoDataFrame(c_dist_stp_r10, geometry = gpd.points_from_xy(c_dist_stp_r10.lng_2193, c_dist_stp_r10.lat_2193), crs='EPSG:2193') 
#%%
c_dist_stp_r10.head()
#%% 
print(list(c_dist_stp_r10.columns))
# uid
# cluster_id
print(len(c_dist_stp_r10))
print(c_dist_stp_r10.cluster_id.nunique())

#%% drop duplicate clusters, only need one point to represent the cluster centroid
cc_dist_stp_r10 = c_dist_stp_r10.drop_duplicates(subset=['cluster_id'])
print(len(cc_dist_stp_r10) == c_dist_stp_r10.cluster_id.nunique(), 'expected True')
# set geometry to centroid
cc_dist_stp_r10_2193 = gpd.GeoDataFrame(cc_dist_stp_r10, geometry = gpd.points_from_xy(cc_dist_stp_r10.centroid_lng_2193, cc_dist_stp_r10.centroid_lat_2193), crs='EPSG:2193') 
print(cc_dist_stp_r10_2193.crs)
# remove columns linked to individual stop points
cc_dist_stp_r10_2193.drop(columns=['stop_id', 'geometry_stoppoint', 'start_time', 'end_time','traj_id', 'duration_s', 'lng', 'lat', 'cluster', 'lng_2193', 'lat_2193'], inplace=True)
cc_dist_stp_r10_2193['centroid_type']='cluster_centroid'
cc_dist_stp_r10_2193.head()


#%% look at 95% MCPs
cp_gdf = gpd.read_file('output/UberNear/displacement/mcp/sfdf_cp_2.gpkg')
print(cp_gdf.crs)
print(cp_gdf.head())
print(cp_gdf.geometry)
#%% look at number of clusters
print(len(cc_dist_stp_r10_2193)) # 840
print(cp_gdf.id.nunique()) # 828, lost some clusters because minimum number of points was not met *i.e.,at least 5 points

#%% get maximum length of mcp
import c_mcp_displacement as mcp
#%% should all be imported as part of c_mcp_displacement...
#import geopandas as gpd
import shapely
from shapely import LineString, segmentize
from itertools import combinations

#%%
%%time
# remove MCP where area is 0 (geometry problems)
n_mcp_b = len(cp_gdf)
cp_gdf.drop(cp_gdf[cp_gdf['area'] == 0].index, inplace=True) # dropping 7 clusters because their MCP is 0
print('number of mcp with 0m2 removed:', n_mcp_b - len(cp_gdf))

#Create a column of densified geometry (vertices inserted every x distance).
#  Shorter length=more accurate longest line but longer computation time. Start with a high value and lower it,
#   until the accuracy of the longest line is acceptable. Otherwise the script will be very slow for large datasets.
cp_gdf['densified_geometry'] = cp_gdf.apply(
    lambda x: shapely.segmentize(geometry=x.geometry, max_segment_length=100), axis=1) #Insert extra vertices every 100 m.
cp_gdf['longestline'] = cp_gdf.densified_geometry.apply(mcp.get_longestline) #Apply the function
# get length of longest line
cp_gdf['length_ll_m'] = cp_gdf['longestline'].length

cp_gdf.head()
# %%
print(cp_gdf.id.nunique()) # 821
# number of clusteres not associated with a mcp
print('locations without a  mcp:', len(cc_dist_stp_r10_2193) - cp_gdf.id.nunique()) 

#%%
#cp_gdf.rename(columns={'id':'cluster_id'}, errors='raise', inplace='True')
cp_gdf['centroid_type']='95mcp_centroid'
cp_gdf.head()

#%% get centroid of mcp
cp_gdf['mcp_centroid_geometry'] = cp_gdf.centroid
cp_gdf_centroid = cp_gdf.copy()
cp_gdf_centroid.rename(columns={'geometry':'mcp_geometry'}, inplace=True) # rename original geometry colums
cp_gdf_centroid.set_geometry('mcp_centroid_geometry', inplace=True)
print(cp_gdf_centroid.crs)
cp_gdf_centroid.geometry

#%%  link MCP back to clusters
print(cc_dist_stp_r10_2193.cluster_id.nunique()) # 840 cluster id
print(cp_gdf_centroid.id.nunique()) # 821
#cp_gdf_centroid_ranked = cc_dist_stp_r10_2193.merge(cp_gdf_centroid,  left_on='cluster_id', right_on='id', how='left')
#cp_gdf_centroid_ranked.geometry # df obect has no attribute geometry
#type(cp_gdf_centroid_ranked) # pandas
# to maintain geometry
cp_gdf_centroid_ranked = cp_gdf_centroid.merge(cc_dist_stp_r10_2193,  left_on='id', right_on='cluster_id', how='right')
print(len(cp_gdf_centroid_ranked))
print(type(cp_gdf_centroid_ranked))
cp_gdf_centroid_ranked.geometry




#%% CLOAKING
# load noise filtered trajectories
traj_df_nf_a = pd.read_csv('output/UberNear/preprocessing/230524_150524_maike_test_all_noisefiltered.csv')
traj_gdf_nf_a = gpd.GeoDataFrame(traj_df_nf_a, geometry = gpd.points_from_xy(traj_df_nf_a.lng, traj_df_nf_a.lat), crs='EPSG:4326') 
traj_gdf_nf_a_2193 = traj_gdf_nf_a.to_crs(2193)
traj_gdf_nf_a_2193.crs
#%%
%%time
#import c_cloaking as clk
reload(clk)

cloaked_t_df = clk.get_cloaking_mcp_u(traj_gdf_nf_a_2193, cp_gdf_centroid_ranked, 100, 5)
cloaked_t_df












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