#%%
import c_RandomBuffer as dicplcmt
#from importlib import reload
#reload(dicplcmt)

#%%% ensure mcp is fully covered by cloaking area
# 95% mcp:                      sample_cluster_mcp_geometry_y 
# noisefiltered trajectories:   traj_df_nf_a_sample_gdf_2193
# centroid of mcp:              sample_cluster_mcp_centroid_geometry

def get_cloaking_mcp(gdf_traj_nf: gpd.GeoDataFrame, gdf_mcp: gpd.GeoDataFrame, cloakingdist_m, expected_crs=2193): 
    # (0) check input requirements
    # trajectory must be a gdf in 2193
    if gdf_traj_nf.crs != expected_crs or gdf_mcp.crs != expected_crs: 
        print(f'gdf must be in {expected_crs}, but got {gdf_traj_nf.crs} for gdf_traj_nf, {gdf_mcp.crs} for gdf_mcp') 
        print('transforming crs')
        gdf_traj_nf.to_crs(expected_crs, inplace=True)
        print(gdf_traj_nf.crs)
        gdf_mcp.to_crs(expected_crs, inplace=True)
        print(gdf_mcp.crs)
    
    # (1) generate buffered random point
    gdf_cloakingarea = dicplcmt.get_cloakingbuffer(gdf_mcp, cloakingdist_m)

    # (2) ensure mcp is fully covered by cloaking area
    gdf_cloakingarea['mcp_covered'] = gdf_cloakingarea.apply(dicplcmt.check_mcp_fullycloaked, axis=1)
    # subset mcp's fully covered by cloaking area
    gdf_cloakingarea_covered = gdf_cloakingarea[gdf_cloakingarea['mcp_covered'] == True]
    gdf_cloakingarea_refresh = gdf_cloakingarea[gdf_cloakingarea['mcp_covered'] != True]
    # drop clusters with no MCP
    gdf_cloakingarea_refresh.dropna(subset=['id'], inplace=True)
    # genereate cloaking area until MCP is covered
    i_loop = 0
    while i_loop < 500 and not gdf_cloakingarea_refresh['mcp_covered'].all():
          i_loop = i_loop + 1
          print(f'iteration: {i_loop}')
          # (1a) generate random cloaking area
          gdf_cloakingarea_refresh = dicplcmt.get_cloakingbuffer(gdf_cloakingarea_refresh, cloakingdist_m)
          # (2a) make sure condition is met
          gdf_cloakingarea_refresh['mcp_covered'] = gdf_cloakingarea_refresh.apply(dicplcmt.check_mcp_fullycloaked, axis=1)
    # combine the two df if while loop was successful, otherwise increase cloaking distance
    if gdf_cloakingarea_refresh['mcp_covered'].all():
          gdf_cloakingarea_allc = pd.concat([gdf_cloakingarea_covered, gdf_cloakingarea_refresh], ignore_index=True)    
    # increase cloaking distance if while loop was not successful
    else:
          print('mcp not covered by input cloaking distance, increasing cloaking distance in 50m intervals until MCP is covered by cloaking area')
          cloakingdist_m_inreased = cloakingdist_m
          while not gdf_cloakingarea_refresh['mcp_covered'].all():
                # increase cloaking distance
                cloakingdist_m_inreased = cloakingdist_m_inreased + 50
                print(f'cloaking at {cloakingdist_m_inreased}')
                # (1b) generate random cloaking area
                gdf_cloakingarea_refresh = dicplcmt.get_cloakingbuffer(gdf_cloakingarea_refresh, cloakingdist_m_inreased)
                # (2b) make sure condition is met
                gdf_cloakingarea_refresh['mcp_covered'] = gdf_cloakingarea_refresh.apply(dicplcmt.check_mcp_fullycloaked, axis=1)
          gdf_cloakingarea_allc = pd.concat([gdf_cloakingarea_covered, gdf_cloakingarea_refresh], ignore_index=True)    

    # (3) cloaking: point in polygon
    points_intersect = gpd.sjoin(gdf_traj_nf, gdf_cloakingarea_allc, predicate='intersects') # returns pandas not gdf
    # drop points in polygon / only keep points not in polygon
    cloaked_t = gdf_traj_nf[~gdf_traj_nf.point_id.isin(points_intersect.point_id.unique())]
    info_loss_per = 100-((100/len(gdf_traj_nf))*(len(gdf_traj_nf)-len(cloaked_t)))
    print('per of trajectory points removed for user: ', info_loss_per)

    # (4) add info on cloaking to cloaked trajectory
    # get mcp percentage
    cloaked_t['mcp'] = gdf_mcp.centroid_type_x.dropna().unique()[0].split('_')[0]
    cloaked_t['cloaking_radius_m'] = cloakingdist_m
    cloaked_t['u_info_loss_per'] = info_loss_per

    return(cloaked_t, info_loss_per, gdf_cloakingarea_allc)

# %% test for 2 users
traj_df_nf_a = pd.read_csv('output/UberNear/preprocessing/230524_150524_maike_test_all_noisefiltered.csv')

#%%
traj_df_nf_a_ssample = traj_df_nf_a[traj_df_nf_a['uid'].isin(traj_df_nf_a.uid.unique()[0:2])]
# make gdf
traj_df_nf_a_ssample_gdf = gpd.GeoDataFrame(traj_df_nf_a_ssample, geometry = gpd.points_from_xy(traj_df_nf_a_ssample.lng, traj_df_nf_a_ssample.lat), crs='EPSG:4326') 
traj_df_nf_a_ssample_gdf_2193 = traj_df_nf_a_ssample_gdf.to_crs(2193)
traj_df_nf_a_ssample_gdf_2193.crs



#%% cloak multiple users
t_cloaked_list = [] # empty list
grouped = traj_df_nf_a_ssample_gdf_2193.groupby('uid')

# 'subset' trajectories by user
for u, t_u in grouped:
    print('name:', u) # uid
    print('number of points by user ', len(t_u))

    # select mcp for this user
    cloakingarea_u = cp_gdf_centroid_ranked.loc[cp_gdf_centroid_ranked['uid'] == u].reset_index(drop=True)
    print('number of buffers based on x significant locations of user ', cloakingarea_u.shape[0]) # as many buffers as significant locations

    # cloaking
    cloaked_trajectory, info_loss, cloakingarea_gdf = get_cloaking_mcp(t_u, cloakingarea_u, 100)

    # appending to list
    t_cloaked_list.append(cloaked_trajectory)


cloaked_t_df = pd.concat(t_cloaked_list)
cloaked_t_df
#%%
cloaked_t_df.uid.unique()

#%% map
cloaked_t_df.explore(column='uid', cmap='viridis', legend=True)

