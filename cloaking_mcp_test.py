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
#import c_cloaking as clk
from importlib import reload
reload(clk)


#%%
%%time
# must reload cp_gdf for function to work
# 95% MCP
cp_gdf = gpd.read_file('output/UberNear/displacement/mcp/sfdf_cp_2.gpkg')
cp_gdf['centroid_type']='95mcp_centroid'
# apply function: cloak trajectories
t_cloaked_95mcp_100_5 = clk.get_cloaked_traj(traj_gdf_nf_a_2193, c_dist_stp_r10, cp_gdf, 100, 2)
t_cloaked_95mcp_100_5
