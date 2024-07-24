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


