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
cp_gdf_centroid.set_geometry('mcp_centroid_geometry', inplace=True)
print(cp_gdf_centroid.crs)
cp_gdf_centroid.geometry

#%%  link MCP back to clusters
print(cc_dist_stp_r10_2193.cluster_id.nunique()) # 840 cluster id
print(cp_gdf_centroid.id.nunique()) # 821
cp_gdf_centroid_ranked = cc_dist_stp_r10_2193.merge(cp_gdf_centroid,  left_on='cluster_id', right_on='id', how='left')
cp_gdf_centroid_ranked
#%%
cp_gdf_centroid_ranked.geometry # df obect has no attribute geometry
#%%
type(cp_gdf_centroid_ranked)

#########################################
#%% look at one cluster and mcp
sample_cluster = cp_gdf_centroid_ranked[(cp_gdf_centroid_ranked['cluster_id']=='05001957978e7d64c4c542c191feb5e9d5365a13_1')]
sample_cluster
#%%
sample_cluster_centroid = gpd.GeoDataFrame(sample_cluster, geometry=sample_cluster.geometry_x, crs=2193)
sample_cluster_centroid.explore()
#%%
sample_cluster_mcp_centroid_geometry = gpd.GeoDataFrame(sample_cluster, geometry=sample_cluster.mcp_centroid_geometry, crs=2193)
sample_cluster_mcp_centroid_geometry.explore()
#%%
sample_cluster_mcp_geometry_y = gpd.GeoDataFrame(sample_cluster, geometry=sample_cluster.geometry_y, crs=2193)
sample_cluster_mcp_geometry_y.explore()

#%%
sample_cluster_mcp_longestline = gpd.GeoDataFrame(sample_cluster, geometry=sample_cluster.longestline, crs=2193)
sample_cluster_mcp_longestline.explore()



#%% displace mcp centroid
import c_RandomBuffer as dicplcmt
#from importlib import reload
#reload(dicplcmt)

dicplcmt.get_cloakingbuffer(sample_cluster_mcp_centroid_geometry, sample_cluster_mcp_centroid_geometry.length_ll_m, (sample_cluster_mcp_centroid_geometry.length_ll_m/2), 0)
#%% function changes geometry of input (centroid) to geometry of cloaking area
sample_cluster_mcp_centroid_geometry_raw = sample_cluster_mcp_centroid_geometry.copy()
BufferedRandPoint = dicplcmt.get_cloakingbuffer(sample_cluster_mcp_centroid_geometry, sample_cluster_mcp_centroid_geometry.length_ll_m, (sample_cluster_mcp_centroid_geometry.length_ll_m/2), 0)

BufferedRandPoint.explore(color='black')

#%%
RandPoint_mcp_centroid = gpd.GeoDataFrame(BufferedRandPoint, geometry=BufferedRandPoint['randPoint_2193'], crs=2193)
RandPoint_mcp_centroid.explore(color='black')


### plotting
#%%
from matplotlib import pyplot as plt
fig, ax = plt.subplots()
sample_cluster_centroid.plot(ax=ax, alpha=0.7, color='pink')
sample_cluster_mcp_centroid_geometry.plot(ax=ax)
#%%
import folium

# cloaking area
m = BufferedRandPoint.explore(color='black', name='cloaking area')

# mcp
sample_cluster_mcp_geometry_y.explore( m=m, color='red', name='mcp')
sample_cluster_mcp_longestline.explore(m=m, color='red', name='mcp longest line')

sample_cluster_centroid.explore(m=m, name='cluster centroid')
sample_cluster_mcp_centroid_geometry_raw.explore(m=m, color='red', name='mcp centroid')
RandPoint_mcp_centroid.explore(m=m, color='black', name='random centroid')


folium.LayerControl().add_to(m)

m

#%% remove trajectories within cloaking area
# BufferedRandPoint # gdf of cloaking area
# load noisefiltered trajectories

#%% looking at one user
traj_df_nf_a_sample = traj_df_nf_a[(traj_df_nf_a['uid']=='05001957978e7d64c4c542c191feb5e9d5365a13')]
#%% make gdf
traj_df_nf_a_sample_gdf = gpd.GeoDataFrame(traj_df_nf_a_sample, geometry = gpd.points_from_xy(traj_df_nf_a_sample.lng, traj_df_nf_a_sample.lat), crs='EPSG:4326') 
traj_df_nf_a_sample_gdf_2193 = traj_df_nf_a_sample_gdf.to_crs(2193)
traj_df_nf_a_sample_gdf_2193.crs
#%%
# point in polygon (pip) / spatial join
#points_within = gpd.sjoin(t_u, cloakingarea_u, predicate='within') # returns pandas not gdf
points_intersect = gpd.sjoin(traj_df_nf_a_sample_gdf_2193, BufferedRandPoint, predicate='intersects') # returns pandas not gdf

# drop points in polygon / only keep points not in polygon
cloaked_t = traj_df_nf_a_sample_gdf_2193[~traj_df_nf_a_sample_gdf_2193.point_id.isin(points_intersect.point_id.unique())]
print('number of trajectory points removed for user: ', len(traj_df_nf_a_sample_gdf_2193)-len(cloaked_t))
cloaked_t

#%%
cloaked_t.explore()

#%% cloaked one cluster
m = BufferedRandPoint.explore(color='black', name='cloaking area')

# mcp
sample_cluster_mcp_geometry_y.explore( m=m, color='red', name='mcp')
sample_cluster_mcp_longestline.explore(m=m, color='red', name='mcp longest line')

sample_cluster_centroid.explore(m=m, name='cluster centroid')
sample_cluster_mcp_centroid_geometry_raw.explore(m=m, color='red', name='mcp centroid')
RandPoint_mcp_centroid.explore(m=m, color='black', name='random centroid')

cloaked_t.explore(m=m)

folium.LayerControl().add_to(m)

m


#%%% ensure mcp is fully covered by cloaking area
# cloaking area:                BufferedRandPoint 
# 95% mcp:                      sample_cluster_mcp_geometry_y 
# noisefiltered trajectories:   traj_df_nf_a_sample_gdf_2193
# centroid of mcp:              sample_cluster_mcp_centroid_geometry

def get_cloaking_mcp(gdf_traj_nf: gpd.GeoDataFrame, gdf_mcp: gpd.GeoDataFrame, gdf_mcp_centroid: gpd.GeoDataFrame, expected_crs=2193): #gdf_cloakingarea: gpd.GeoDataFrame):
    # (0) check input requirements
    # trajectory must be a gdf in 2193
    if gdf_traj_nf.crs != expected_crs or gdf_mcp.crs != expected_crs or gdf_mcp_centroid.crs != expected_crs: #gdf_cloakingarea.crs != expected_crs:
        print(f'gdf must be in {expected_crs}, but got {gdf_traj_nf.crs} for gdf_traj_nf, {gdf_mcp.crs} for gdf_mcp') #{gdf_cloakingarea.crs} for gdf_cloakingarea,')
        print('transforming crs')
        gdf_traj_nf.to_crs(expected_crs, inplace=True)
        print(gdf_traj_nf.crs)
        #gdf_cloakingarea.to_crs(expected_crs, inplace=True)
        #print(gdf_cloakingarea.crs)
        gdf_mcp.to_crs(expected_crs, inplace=True)
        print(gdf_mcp.crs)
    
    # (1) generate buffered random point
    gdf_cloakingarea = dicplcmt.get_cloakingbuffer(gdf_mcp_centroid, gdf_mcp_centroid.length_ll_m, (gdf_mcp_centroid.length_ll_m/2), 0)

    # (2) ensure mcp is fully covered by cloaking area
    # works for one mcp and one cloaking area
    if gdf_cloakingarea.contains(gdf_mcp).all(): # all elements in the series are True
        # (3) cloaking: point in polygon
        points_intersect = gpd.sjoin(gdf_traj_nf, gdf_cloakingarea, predicate='intersects') # returns pandas not gdf
        # drop points in polygon / only keep points not in polygon
        cloaked_t = gdf_traj_nf[~gdf_traj_nf.point_id.isin(points_intersect.point_id.unique())]
        print('number of trajectory points removed for user: ', len(gdf_traj_nf)-len(cloaked_t))
        m = gdf_cloakingarea.explore(color='red')
        cloaked_t.explore(m=m)
        return(m)
    else:
        print('Cloaking area does not fully cover MCP')
        # generate new random buffered point
#%%
get_cloaking_mcp(traj_df_nf_a_sample_gdf_2193, sample_cluster_mcp_geometry_y, sample_cluster_mcp_centroid_geometry)