#%%
#import c_RandomBuffer as dicplcmt
#from importlib import reload
reload(dicplcmt)


# %% test for 2 users
traj_df_nf_a = pd.read_csv('output/UberNear/preprocessing/230524_150524_maike_test_all_noisefiltered.csv')
traj_gdf_nf_a = gpd.GeoDataFrame(traj_df_nf_a, geometry = gpd.points_from_xy(traj_df_nf_a.lng, traj_df_nf_a.lat), crs='EPSG:4326') 
traj_gdf_nf_a_2193 = traj_gdf_nf_a.to_crs(2193)
traj_gdf_nf_a_2193.crs
#%%
traj_df_nf_a_ssample = traj_gdf_nf_a_2193[traj_gdf_nf_a_2193['uid'].isin(traj_gdf_nf_a_2193.uid.unique()[0:2])]
#%%
traj_gdf_nf_a_2193.uid.nunique()


#%% cloak multiple users
%%time
#import c_cloaking as clk
reload(clk)

cloaked_t_df = clk.get_cloaking_mcp_u(traj_gdf_nf_a_2193, cp_gdf_centroid_ranked, 100, 5)
cloaked_t_df
#%%
cloaked_t_df.uid.nunique()

#%% map
#cloaked_t_df.explore(column='uid', cmap='viridis', legend=True)

