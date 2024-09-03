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





#%% functions to cloak one user 
def get_cloaking_mcp_iteration(gdf_mcp, cloakingdist_m, n_iteration = 500): 
    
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
    
    # (3) genereate cloaking area until MCP is covered
    i_loop = 0
    covered_arefresh = []
    while i_loop < n_iteration and not gdf_cloakingarea_refresh['mcp_covered'].all():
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
          if i_loop == n_iteration:
               print(f'stopped while loop after {i_loop}th iteration')
    # add MCPs covered in while loop to df
    covered_arefresh_df = pd.concat(covered_arefresh, ignore_index=True)
    gdf_cloakingarea_covered_final = pd.concat([gdf_cloakingarea_covered, covered_arefresh_df], ignore_index=True)
    gdf_cloakingarea_covered_final['mcp_covered_witin_input_range'] = True

    return(gdf_cloakingarea_covered_final, gdf_cloakingarea_refresh)


#%% increase cloaking distance if needed
def get_cloaking_mcp_covered(gdf_mcp: gpd.GeoDataFrame, cloakingdist_m, n_increase = 50, n_iteration = 500):
    
    gdf_cloakingarea_covered_final, gdf_cloakingarea_refresh = get_cloaking_mcp_iteration(gdf_mcp, cloakingdist_m, n_iteration)
    print('inital buffering done')
    
    # (4) increase cloaking distance after 500 iterations
    #if not gdf_cloakingarea_refresh.empty:

    # keep increasing until all MCP are covered
    # while - must be covered at some point, right?
    mcp_covered = []
    og_cloakingdist_m = cloakingdist_m
    while not gdf_cloakingarea_refresh['mcp_covered'].all():
        print(f'mcp not covered by input cloaking distance, creating new random cloaking distance within range and increasing by {n_increase}m')
        # increase the maximum input range to the new minimum, add n_increase (i.e., 50m) as the new maximum
        min_cloakingdist =  max(cloakingdist_m) 
        max_cloakingdist =  min_cloakingdist + n_increase
        cloakingdist_m = range(min_cloakingdist, max_cloakingdist)
        print('range of increased cloaking distance', cloakingdist_m)
        # range not updating as acpected, stays at 

        # check whether MCP is covered by buffer
        gdf_cloakingarea_covered_final_increased, gdf_cloakingarea_refresh = get_cloaking_mcp_iteration(gdf_cloakingarea_refresh, cloakingdist_m, n_iteration)
        print('mcps now covered', len(gdf_cloakingarea_covered_final_increased))
        gdf_cloakingarea_covered_final_increased['mcp_covered_witin_input_range'] = False
        mcp_covered.append(gdf_cloakingarea_covered_final_increased)
        print('mcps that require increased cloaking range', len(gdf_cloakingarea_refresh))

    mcp_covered_increased = pd.concat(mcp_covered, ignore_index=True)

    gdf_cloakingarea_covered_final = pd.concat([gdf_cloakingarea_covered_final, mcp_covered_increased], ignore_index=True)
    gdf_cloakingarea_covered_final['og_input_range'] = str(og_cloakingdist_m)
  
    return(gdf_cloakingarea_covered_final)


#%%
%%time 
# 50 seconds for one user and 4 large MCPs
# range does not include stop value, hence add 1m to range
# same for increasement interval + 1
t_u_cloakingarea_covered_1  = get_cloaking_mcp_covered(gdf_mcp=l_mcp_u_info, cloakingdist_m=range(100,151),  n_increase = 51, n_iteration = 500)
t_u_cloakingarea_covered_1



#%% next: cloaking aka point in polygon
def get_cloaked_traj(gdf_traj_nf: gpd.GeoDataFrame, gdf_mcp: gpd.GeoDataFrame, cloakingdist_m, n_increase = 51, n_iteration = 500, expected_crs=2193):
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

    # (1) generate buffer (within range) around randomly displaced MCP centroid
    cloakingarea_covered  = get_cloaking_mcp_covered(gdf_mcp=gdf_mcp, cloakingdist_m=cloakingdist_m,  n_increase = n_increase, n_iteration = n_iteration)

    # (1) cloaking: point in polygon
    # identify points to remove from trajectory
    points_intersect = gpd.sjoin(gdf_traj_nf, cloakingarea_covered, predicate='intersects') 
    print('points to remove:', type(points_intersect))
    # removing points from trajectory
    cloaked_t = gdf_traj_nf[~gdf_traj_nf.point_id.isin(points_intersect.point_id.unique())]

    # want to keep information on how many trajectories/MCPs have been cloaked at an increased ranged

    return(cloaked_t, points_intersect)

    
#%%
%%time
cloaked_t_u, points_intersect_u = get_cloaked_traj(t_u, l_mcp_u_info, range(100,151))
points_intersect_u #uid
#%% number of trajectory points cloaked by different cloaking distances
points_intersect_u_ranges = points_intersect_u.groupby(['uid', 'range_cloaking_distance_m']).size().reset_index()
total_pts_cloaked = points_intersect_u_ranges[0].sum()
total_pts_cloaked

#%%
# Group by 'Category' and count occurrences
grouped_counts = points_intersect_u.groupby(['uid', 'range_cloaking_distance_m']).size()

# Calculate the total count
total_count = grouped_counts.sum()

# Calculate the percentage for each group
percentages = (grouped_counts / total_count) * 100

# Combine the counts and percentages into a DataFrame
result = pd.DataFrame({
    'Count': grouped_counts,
    'Percentage': percentages
})

print(result)

#%%
m = u_mcp.explore(color='red')
points_intersect_u.explore(m=m, style_kwds={"fillOpacity": 0.01})
l_mcp_u_info.geometry.explore(m=m, color='black')

#%% function to apply cloaking to each users individually

#%% test on bigger sample
%%time






    #%%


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