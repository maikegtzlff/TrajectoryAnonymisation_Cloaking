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



#%% function to get centroid and maxium lenght of MCP/ width of MCP
import c_mcp_displacement as mcp
#import geopandas as gpd
#import shapely
#from shapely import LineString, segmentize
#from itertools import combinations
def get_mcp_info(mcp_gdf):
    # remove MCP where area is 0 (geometry problems)
    n_mcp_b = len(mcp_gdf)
    mcp_gdf.drop(mcp_gdf[mcp_gdf['area'] == 0].index, inplace=True) # dropping clusters because their MCP is 0
    print('number of mcp with 0m2 removed:', n_mcp_b - len(mcp_gdf))

    # Create a column of densified geometry (vertices inserted every x distance).
    # Shorter length = more accurate longest line but longer computation time. Start with a high value and lower it,
    # until the accuracy of the longest line is acceptable. Otherwise the script will be very slow for large datasets.
    mcp_gdf['densified_geometry'] = mcp_gdf.apply(
        lambda x: shapely.segmentize(geometry=x.geometry, max_segment_length=100), axis=1) #Insert extra vertices every 100 m.
    mcp_gdf['longestline'] = mcp_gdf.densified_geometry.apply(mcp.get_longestline) #Apply the function
    # get length of longest line
    mcp_gdf['length_ll_m'] = mcp_gdf['longestline'].length
    # rename columns to match other df
    mcp_gdf.rename(columns={'id':'cluster_id'}, errors='raise', inplace='True')
    # get info on mcp type
    mcp_gdf['centroid_type']='95mcp_centroid'

    # get centroid of mcp and set geometry to centroid
    mcp_gdf['mcp_centroid_geometry'] = mcp_gdf.centroid
    mcp_gdf.rename(columns={'geometry':'mcp_geometry'}, inplace=True) # rename original geometry colums
    mcp_gdf.set_geometry('mcp_centroid_geometry', inplace=True)

    return(mcp_gdf)






#%% function for cloaking
#from shapely.geometry import Point

#import c_cloaking as clk
from importlib import reload
reload(clk)

def get_cloaked_traj(traj_nf, clustered_ranked, mcp_gdf, cloaking_dist_m, siglvl):
    
    # (1) prep clusters for merging
    # drop duplicate clusters, only interested in one point represneting the cluster centroid and rank
    clustered_ranked_centroid = clustered_ranked.drop_duplicates(subset=['cluster_id'])
    # set geometry to centroid
    clustered_ranked_centroid['cluster_centroid_geom_2193'] = clustered_ranked_centroid.apply(lambda row: Point(row['centroid_lng_2193'], row['centroid_lat_2193']), axis=1)
    clustered_ranked_centroid.set_geometry('cluster_centroid_geom_2193')
    # clean up df
    # remove columns linked to individual stop points
    clustered_ranked_centroid.drop(columns=['stop_id', 'geometry_stoppoint', 'start_time', 'end_time','traj_id', 'duration_s', 'lng', 'lat', 'cluster', 'lng_2193', 'lat_2193'], inplace=True)
    clustered_ranked_centroid['centroid_type']='cluster_centroid'

    #(2) link MCP back to clusters to get info on cluster rank etc
    # get info on MCP
    mcp_info = get_mcp_info(mcp_gdf)
    # right join to maintain MCP geometry
    mcp_ranked = mcp_info.merge(clustered_ranked_centroid,  on='cluster_id', how='right')

    # (3) cloaking noise filtered trajectories
    cloaked_t_df = clk.get_cloaking_mcp_u(traj_nf, mcp_ranked, cloaking_dist_m, siglvl)
    return(cloaked_t_df)

#%%
%%time
# must reload cp_gdf for function to work
# 95% MCP
cp_gdf = gpd.read_file('output/UberNear/displacement/mcp/sfdf_cp_2.gpkg')
cp_gdf['centroid_type']='95mcp_centroid'
#%% apply function: cloak trajectories
t_cloaked_95mcp_100_5 = get_cloaked_traj(traj_gdf_nf_a_2193, c_dist_stp_r10, cp_gdf, 100, 2)
t_cloaked_95mcp_100_5
