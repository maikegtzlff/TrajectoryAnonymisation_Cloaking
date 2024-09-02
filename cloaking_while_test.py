#%% test for user with biggest MCPs
cp_gdf.sort_values('area', ascending = False).head()
# '53d2729719dbdd937dc6ce9785d507034fc5ade0'
#%% a smaller mcp for this user
u_mcp = cp_gdf[cp_gdf['id'].str.startswith('53d2729719dbdd937dc6ce9785d507034fc5ade0')]
u_mcp.sort_values('area').head(10) # all areas are too large to be covered by 100 to 150m cloaking...


#%%  look at one user and 2 large clusters locations
# cluster_id 20 and 5
# '53d2729719dbdd937dc6ce9785d507034fc5ade0_20'
# '53d2729719dbdd937dc6ce9785d507034fc5ade0_5'
t_u = traj_gdf_nf_a_2193[traj_gdf_nf_a_2193['uid'] == '53d2729719dbdd937dc6ce9785d507034fc5ade0']
l_mcp_u = cp_gdf[cp_gdf['id'].isin(['53d2729719dbdd937dc6ce9785d507034fc5ade0_20', '53d2729719dbdd937dc6ce9785d507034fc5ade0_5', '53d2729719dbdd937dc6ce9785d507034fc5ade0_3', '53d2729719dbdd937dc6ce9785d507034fc5ade0_10'])]

# prep mcp for function - aka at mcp centroid geometry etc
l_mcp_u_info = clk_area.get_mcp_info(l_mcp_u)
l_mcp_u_info.head()



#%% apply function
t_u_cloaked_95mcp_100_lc_covered, t_u_cloaked_95mcp_100_lc_refreshed, l_f_while = get_cloaking_mcp_(gdf_traj_nf=t_u, gdf_mcp=l_mcp_u_info, cloakingdist_m=range(100,150))

t_u_cloaked_95mcp_100_lc_refreshed

#%%
t_u_cloaked_95mcp_100_lc_covered.head()


#%%
m = u_mcp.explore(color='red')
l_mcp_u_info.geometry.explore(m=m, color = 'black')
t_u_cloaked_95mcp_100_lc_covered.explore(m=m)

#%% functions to cloak one user 
def get_cloaking_mcp_(gdf_traj_nf: gpd.GeoDataFrame, gdf_mcp: gpd.GeoDataFrame, cloakingdist_m, expected_crs=2193): 
    # (0) check input requirements
    # trajectory must be a gdf in 2193
    if gdf_traj_nf.crs != expected_crs or gdf_mcp.crs != expected_crs: 
        print(f'gdf must be in {expected_crs}, but got {gdf_traj_nf.crs} for gdf_traj_nf, {gdf_mcp.crs} for gdf_mcp') 
        print('transforming crs')
        gdf_traj_nf.to_crs(expected_crs, inplace=True)
        print(gdf_traj_nf.crs)
        gdf_mcp.to_crs(expected_crs, inplace=True)
        print(gdf_mcp.crs)
        print(' ')
    
    # (1) generate buffered random point aka 'cloaking_geometry'
    gdf_cloakingarea = dicplcmt.get_cloakingbuffer_range(gdf_mcp, cloakingdist_m)

    # (2) ensure mcp is fully covered by cloaking area
    gdf_cloakingarea['mcp_covered'] = gdf_cloakingarea.apply(dicplcmt.check_mcp_fullycloaked, axis=1)
    # subset mcp's fully covered by cloaking area
    gdf_cloakingarea_covered = gdf_cloakingarea[gdf_cloakingarea['mcp_covered'] == True]
    gdf_cloakingarea_covered['mcp_covered_loop'] = 0

    print('number of MCPs covered in first try:', len(gdf_cloakingarea_covered))
    print(' ')

    gdf_cloakingarea_refresh = gdf_cloakingarea[gdf_cloakingarea['mcp_covered'] != True]
    # drop clusters with no MCP
    gdf_cloakingarea_refresh.dropna(subset=['cluster_id'], inplace=True)
    
    # genereate cloaking area until MCP is covered
    i_loop = 0
    covered_arefresh = []
    while i_loop < 500 and not gdf_cloakingarea_refresh['mcp_covered'].all():
          # The loop will terminate when either i_loop reaches 500 or all values in 'mcp_covered' are True
          i_loop = i_loop + 1
          print(f'iteration: {i_loop}')
          # (1a) generate random cloaking area
          gdf_cloakingarea_refresh = dicplcmt.get_cloakingbuffer_range(gdf_cloakingarea_refresh, cloakingdist_m)
          # (2a) make sure condition is met
          gdf_cloakingarea_refresh['mcp_covered'] = gdf_cloakingarea_refresh.apply(dicplcmt.check_mcp_fullycloaked, axis=1)
          # store and remove MCPs that are covered
          gdf_cloakingarea_coveredarefresh = gdf_cloakingarea_refresh[gdf_cloakingarea_refresh['mcp_covered'] == True]
          gdf_cloakingarea_coveredarefresh['mcp_covered_loop'] = i_loop
          covered_arefresh.append(gdf_cloakingarea_coveredarefresh)
          print(f'number of MCPs covered in {i_loop}th try:', len(gdf_cloakingarea_coveredarefresh))
          gdf_cloakingarea_refresh = gdf_cloakingarea_refresh[gdf_cloakingarea_refresh['mcp_covered'] != True]

          print('mcp covered', gdf_cloakingarea_refresh['mcp_covered'].all())
          print(' ')
          if i_loop == 500:
               print('stopped while loop after 500th iteration')
    # add MCPs covered in while loop to df
    covered_arefresh_df = pd.concat(covered_arefresh, ignore_index=True)
    gdf_cloakingarea_covered_final = pd.concat([gdf_cloakingarea_covered, covered_arefresh_df], ignore_index=True)
    
    # increase cloaking distance

    return(gdf_cloakingarea_covered_final, gdf_cloakingarea_refresh, covered_arefresh)



    #%%
    # combine the two df if while loop was successful, otherwise increase cloaking distance
    if gdf_cloakingarea_refresh['mcp_covered'].all():
          gdf_cloakingarea_allc = pd.concat([gdf_cloakingarea_covered, gdf_cloakingarea_refresh], ignore_index=True)    
    # increase cloaking distance if while loop was not successful
    else:
          print('mcp not covered by input cloaking distance, creating new random cloaking distance within range and increasing by 50m')
          cloakingdist_m_inreased = random.choice(cloakingdist_m)
          while not gdf_cloakingarea_refresh['mcp_covered'].all():
                # increase cloaking distance
                # (1b) generate random cloaking area
                gdf_cloakingarea_refresh = dicplcmt.get_cloakingbuffer_range(gdf_cloakingarea_refresh, range(cloakingdist_m_inreased, cloakingdist_m_inreased+50)) # expects range as input
                # (2b) make sure condition is met
                gdf_cloakingarea_refresh['mcp_covered'] = gdf_cloakingarea_refresh.apply(dicplcmt.check_mcp_fullycloaked, axis=1)
                gdf_cloakingarea_refresh['increased_cloaking_distance_m'] = True
          gdf_cloakingarea_allc = pd.concat([gdf_cloakingarea_covered, gdf_cloakingarea_refresh], ignore_index=True)    

    # (3) cloaking: point in polygon
    points_intersect = gpd.sjoin(gdf_traj_nf, gdf_cloakingarea_allc, predicate='intersects') # returns pandas not gdf
    # drop points in polygon / only keep points not in polygon
    cloaked_t = gdf_traj_nf[~gdf_traj_nf.point_id.isin(points_intersect.point_id.unique())]
    # calculate information loss in percentage
    # info_loss_per = 100-((100/len(gdf_traj_nf))*(len(gdf_traj_nf)-len(cloaked_t)))
    # info_loss_per = (part/ whole) * 100
    # whole = len(gdf_traj_nf)
    # part = len(gdf_traj_nf) - len(cloaked_t)
    info_loss_per = ((len(gdf_traj_nf) - len(cloaked_t))/ len(gdf_traj_nf)) * 100

    print('per of trajectory points removed for user: ', info_loss_per)

    # (4) add info on cloaking to cloaked trajectory
    # get mcp percentage
    cloaked_t['mcp'] = gdf_mcp.centroid_type_x.dropna().unique()[0].split('_')[0]
    cloaked_t['range_cloaking_radius_m'] = str(cloakingdist_m)
    cloaked_t['u_info_loss_per'] = info_loss_per

    return(cloaked_t, info_loss_per, gdf_cloakingarea_allc)