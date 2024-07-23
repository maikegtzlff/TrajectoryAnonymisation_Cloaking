#%%
from importlib import reload
reload(dicplcmt)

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
    return(gdf_cloakingarea)

    #%%

    # works for one mcp and one cloaking area
    if gdf_cloakingarea.contains(gdf_mcp).all(): # all elements in the series are True
        print('all')
    else:
          print('problem')
#%%
cloakingarea_gdf = get_cloaking_mcp(traj_df_nf_a_sample_gdf_2193_user, cp_gdf_centroid_ranked_sample, 100)
cloakingarea_gdf.mcp_covered.value_counts()



#%%    
        # (3) cloaking: point in polygon
        points_intersect = gpd.sjoin(gdf_traj_nf, gdf_cloakingarea, predicate='intersects') # returns pandas not gdf
        # drop points in polygon / only keep points not in polygon
        cloaked_t = gdf_traj_nf[~gdf_traj_nf.point_id.isin(points_intersect.point_id.unique())]
        print('number of trajectory points removed for user: ', len(gdf_traj_nf)-len(cloaked_t))
        #m = gdf_cloakingarea.explore(color='red')
        #cloaked_t.explore(m=m)
        #return(m)
        return(cloaked_t)
    else:
        print('Cloaking area does not fully cover MCP')
        # generate new random buffered point

