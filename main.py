#%% load libraries and data
import os
import pandas as pd
import geopandas as gpd
import datetime

import skmob # for noise filtering

import warnings
warnings.filterwarnings('ignore')

# set wd
os.chdir('D:/DataProcessing/CloakingTrajectories/substeps_exported')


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
#import c_displacement as dicplcmt
reload(dicplcmt)
c_dist_stp = dicplcmt.get_max_dist_to_centroid_test(rank_clustered_stppts, cluster_c, 2193)
c_dist_stp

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
#%%
c_dist_stp_r10 = pd.read_csv('output/UberNear/displacement/mcp/c_dist_stp_r10.csv')
#%% 
c_dist_stp_r10 = gpd.GeoDataFrame(c_dist_stp_r10, geometry = gpd.points_from_xy(c_dist_stp_r10.lng_2193, c_dist_stp_r10.lat_2193), crs='EPSG:2193') 

#%% LOAD MINIMUM CONVEX HULL POLYGONS (95%, at least 5 observations per cluster)
%%time
cp_gdf = gpd.read_file('output/UberNear/displacement/mcp/sfdf_cp_2.gpkg')
print(cp_gdf.crs)
print(cp_gdf.head())
print(cp_gdf.geometry)
cp_gdf.explore()

#%% get maximum length of mcp
# https://gis.stackexchange.com/questions/370394/getting-maximum-length-inside-polygon-using-geopandas
# BERA Aug 3, 2020
#import geopandas as gpd
from shapely import LineString, segmentize
from itertools import combinations

def longestline(polygongeometry):
    """A function which finds the approximate longest line in an input polygon geometry"""
    #List all coordinates in the polygon exterior
    all_vertex_coordinates = list(polygongeometry.exterior.coords)
    #Create line between all combinations of them
    all_lines = [LineString(vertexpair) for vertexpair in combinations(all_vertex_coordinates, 2)]
    #Intersect/clip each of them with the input polygon geometry
    clipped = [polygongeometry.intersection(line) for line in all_lines]
    #Extract the lines, other possible intersection outputs can be geometry collections and points
    clipped = [line for line in clipped if isinstance(line, LineString)]
    #Find the longest line    
    longest_line = max(clipped, key=lambda x: x.length)
    return longest_line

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
    lambda x: segmentize(geometry=x.geometry, max_segment_length=100), axis=1) #Insert extra vertices every 100 m.
cp_gdf['longestline'] = cp_gdf.densified_geometry.apply(longestline) #Apply the function
# get length of longest line
cp_gdf['length_ll_m'] = cp_gdf['longestline'].length

cp_gdf.head()

#%% get centroid of mcp
cp_gdf['mcp_centroid_geometry'] = cp_gdf.centroid
cp_gdf.head().head()

#%% link MCP info back to clusters




#%%
print(c_dist_stp_r10.cluster_id.nunique())
print(cp_gdf.id.nunique()) 
print('number of clusters lost by creating convex hull (i.e., clusters with less than 5 stop points)', c_dist_stp_r10.cluster_id.nunique()-cp_gdf.id.nunique())


#%%
cluster_c_ranked_r10 = cluster_c_ranked.loc[cluster_c_ranked['rank'] <= 10]
#%%
cp_gdf.rename(columns={'id':'cluster_id'}, inplace=True)
cp_gdf['uid'] = cp_gdf['cluster_id'].str.split('_').str[0]
cp_gdf.head()

#%%
import folium
from folium.plugins import MeasureControl
#%% look at a random user
#c_dist_stp_r10.groupby(['uid'])['uid'].count()
c_dist_stp_r10_u = c_dist_stp_r10.loc[c_dist_stp_r10['uid'] =='0d5010abd3d6f0bcd8cee8c66cb58784af4357a1']
cp_gdf_u = cp_gdf.loc[cp_gdf['uid'] =='0d5010abd3d6f0bcd8cee8c66cb58784af4357a1']

#%%
m = c_dist_stp_r10_u.explore( name= 'clustered stop points', color='red')
cp_gdf_u.explore(m=m, name='minimum convex hull')
#cluster_c_ranked_r10.explore(m=m, name='centroids', color='black')

folium.TileLayer("CartoDB positron", show=False).add_to(m)  
folium.LayerControl().add_to(m)  
m.add_child(MeasureControl())
m
# clip data to auckland boundary? 

#%% distribution of 95% minimum convex hull area
import seaborn as sns
from matplotlib import pyplot as plt
plt.style.use('ggplot') 
#%%
sns.histplot(data=cp_gdf, x='area') #, binwidth=10)
plt.xlabel('area (m2) of 95% minimum convex hull')
median_maxarea = cp_gdf['area'].median()
plt.axvline(median_maxarea, color='blue', ls='--') 
min_ylim, max_ylim = plt.ylim()
plt.text(median_maxarea*1.1, max_ylim*0.9, 'median: {:.1f}m'.format(median_maxarea))
plt.text(median_maxarea*1.1, max_ylim*0.9, 'median: {:.1f}m'.format(median_maxarea))
#plt.savefig('output/UberNear/displacement/mcp/maxarea_hist.png') 
plt.show()



#%%
print('number of 95% MCP with an area over 3000m2:', len(cp_gdf[cp_gdf.area>3000]))
print('number of 95% MCP with an area over 5000m2:', len(cp_gdf[cp_gdf.area>5000]))
print('number of 95% MCP with an area over 10000m2:', len(cp_gdf[cp_gdf.area>10000]))
print('number of 95% MCP with an area over 15000m2:', len(cp_gdf[cp_gdf.area>15000]))
print('number of 95% MCP with an area over 20000m2::', len(cp_gdf[cp_gdf.area>20000]))
print('number of 95% MCP with an area over 25000m2:', len(cp_gdf[cp_gdf.area>25000]))
print('number of 95% MCP with an area over 30000m2:', len(cp_gdf[cp_gdf.area>30000]))

#%% look at top 5 significant locations only
# add rank into to cp_gdf
centroid_r = c_dist_stp_r10[['cluster_id', 'rank']].copy() # only need cluster_id and rank
centroid_r.drop_duplicates(subset=['cluster_id'], inplace=True)# drop duplicate cluster-ids
centroid_r.head()
#%%
cp_gdf_r = cp_gdf.merge(centroid_r, on='cluster_id')
print(len(cp_gdf) == len(cp_gdf_r))
cp_gdf_r.head()
#cluster_c_ranked_r5 = cluster_c_ranked.loc[cluster_c_ranked['rank'] <= 5]

#%%
import numpy as np
#%%
cp_gdf_r['sigloc'] = np.where(cp_gdf_r['rank'] >5, '6 to 10',
                                np.where((cp_gdf_r['rank'] <=5) & (cp_gdf_r['rank'] >=3), '3 to 5', '1 to 2'))
cp_gdf_r.head()
#%%
cp_gdf_r_maxarea = cp_gdf_r.groupby(['sigloc']).agg({'area':['median', 'min', 'max', 'std']}).astype(int).round()
cp_gdf_r_maxarea.columns = cp_gdf_r_maxarea.columns.droplevel(0)
cp_gdf_r_maxarea.reset_index(inplace=True)
cp_gdf_r_maxarea


#%%
sns.histplot(data=cp_gdf_r, x='area', hue='sigloc', binwidth=100)
plt.xlabel('area (m2) of 95% minimum convex hull')
plt.xlim(0, 5000)

# add lines for median sig loc 1 to 2
sig12_maxarea = cp_gdf_r_maxarea.iloc[0,1]
plt.axvline(sig12_maxarea, color='blue', ls='--') 
#min_ylim, max_ylim = plt.ylim()
#plt.text(sig12_maxarea*1.1, max_ylim*0.9, 'median sig loc 1 to 2: {:.1f}m2'.format(sig12_maxarea))

# add lines for median sig loc 3 to 5
sig35_maxarea = cp_gdf_r_maxarea.iloc[1,1]
plt.axvline(sig35_maxarea, color='red', ls='--') 
#min_ylim, max_ylim = plt.ylim()
#plt.text(sig35_maxarea*1.1, max_ylim*0.3, 'median sig loc 3 to 5: {:.1f}m2'.format(sig35_maxarea))

# add lines for median sig loc 6 to 10
sig610_maxarea = cp_gdf_r_maxarea.iloc[2,1]
plt.axvline(sig610_maxarea, color='purple', ls='--') 
#min_ylim, max_ylim = plt.ylim()
#plt.text(sig610_maxarea*1.1, max_ylim*0.7, 'median sig loc 6 to 10: {:.1f}m2'.format(sig610_maxarea))

#plt.savefig('output/UberNear/displacement/mcp/maxarea_hist.png') 
plt.show()


#%% WIDTH OF 95% MCP

#from folium.plugins import MeasureControl
m= cp_gdf_r.explore()
m.add_child(MeasureControl())
m








#%%


#%% plot MCP and lines on one map

#%% get length of longets line
print(df.crs)

mcp_u = df.set_geometry('densified_geometry')
mcp_ll_u = df.set_geometry('longestline')

mcp_u = mcp_u.set_crs(2193, allow_override=True)
mcp_ll_u = mcp_ll_u.set_crs(2193, allow_override=True)

print(mcp_u.crs)
print(mcp_ll_u.crs)

#%%
mcp_ll_u['length_ll_m'] = mcp_ll_u['longestline'].length
mcp_ll_u

#%% add info on line length back to mcp geometry 
#%%
m= mcp_u.explore()
mcp_ll_u.explore(m=m, color='red')
m.add_child(MeasureControl())
m
#%%

##############################################################
#%% load data
#%%time
#df_nf_a_df = pd.read_csv('output/UberNear/preprocessing/230524_150524_maike_test_all_noisefiltered.csv')
#df_nf_a = gpd.GeoDataFrame(df_nf_a_df, geometry=gpd.points_from_xy(df_nf_a_df.lng, df_nf_a_df.lat), crs='EPSG:4326')
#clusters_bsed_stoppoints_df = pd.read_csv('output/UberNear/stoppoints/200524_maike_test_all_stoppoints_clustered_r.csv')
#clusters_bsed_stoppoints = gpd.GeoDataFrame(clusters_bsed_stoppoints_df, geometry=gpd.points_from_xy(clusters_bsed_stoppoints_df.centroid_lng, clusters_bsed_stoppoints_df.centroid_lat), crs='EPSG:4326')
#%% cloaking - based on randomly displaced centroid, at different parameters
#from importlib import reload
#reload(clkng)
#import cloakingtraj as clkng
#%%
#%%time
#CPU times: total: 13min 47s
#Wall time: 14min 24s
#sigl = [2, 4, 5, 10]
#cdist = [100, 200, 500]
#cloaked_list = []

#for i_sigl in sigl:
#    for c_dist in cdist:
#        print('significance level:', i_sigl)
#        print('cloaking distance: ', c_dist)

#        cloaked = clkng.get_cloakedtraj(i_sigl, clusters_bsed_stoppoints, df_nf_a, c_dist, 60, 30)
        # need something on cloaking method and data sample
#        cloaked['dataset'] = 'UberMediaNear_top100'
#        cloaked['cloaking_parameters'] = f'cloaking_top{i_sigl}_b{c_dist}m_minmaxd3060m'
#        cloaked_list.append(cloaked)

#%% exporting cloaked trajectories
#%%time
#cloaked_df = pd.concat(cloaked_list)
#cloaked_df.to_csv('output/UberNear/cloaking/230524_maike_test_all_stoppoints_cloaked.csv', index=False)


#%%
