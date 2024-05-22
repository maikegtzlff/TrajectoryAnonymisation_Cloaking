#%%
import c_RandomBuffer as crndm
#%% get cloaking areas
# cloaking area: 2 most significant locations, 500m
cloakingarea= crndm_.get_cloakingbuffer(sig2, 500, 60)
cloakingarea.explore()
#%%
cloakingarea.head()


#%% noise filtered trajectory sample 
df_nf_a_traj = df_nf_a.copy()
df_nf_a_traj.head()




#%% point in polygon and cloaking
%%time
# faster
#CPU times: total: 1min 2s
#Wall time: 1min 4s
t_cloaked_list = [] # empty list

grouped = df_nf_a_traj.groupby('uid')

# 'subset' trajectories by user
for name, group in grouped:
    print('name:', name) # uid
    print('number of points by user ', len(group))
    #print(type(group)) # gdf
    #print('group:', group) # contents of group / gdf

    # select buffers for this user
    cloakingarea_u = cloakingarea.loc[cloakingarea['uid'] == name].reset_index()
    print('number of buffers based on x significant locations of user ', cloakingarea_u.shape[0]) # as many buffers as significant locations

    # point in polygon (pip) / spatial join
    # must have cloaking area
    if not cloakingarea_u.empty:

        # find points in polygon
        #points_within = gpd.sjoin(group, cloakingarea_u, predicate='within') # returns pandas not gdf
        points_intersect = gpd.sjoin(group, cloakingarea_u, predicate='intersects') # returns pandas not gdf

        # drop points in polygon / only keep points not in polygon
        cloaked_t = group[~group.point_id.isin(points_intersect.point_id.unique())]
        print('number of trajectory points removed for user: ', len(group)-len(cloaked_t))

        # appending to list
        t_cloaked_list.append(cloaked_t)


    else:
        print('user has no cloaking area')
    print('\n')

cloaked_t_df = pd.concat(t_cloaked_list)
#%%
cloaked_t_df.head()

#%% point in polygon, then cloaking for all users
%%time
#CPU times: total: 1min 25s
@Wall time: 1min 27s
t_pip_list = [] # empty list

grouped = df_nf_a_traj.groupby('uid')

# 'subset' trajectories by user
for name, group in grouped:
    print('name:', name) # uid
    print('number of points by user ', len(group))
    #print(type(group)) # gdf
    #print('group:', group) # contents of group / gdf

    # select buffers for this user
    cloakingarea_u = cloakingarea.loc[cloakingarea['uid'] == name].reset_index()
    print('number of buffers based on x significant locations of user ', cloakingarea_u.shape[0]) # as many buffers as significant locations

    # point in polygon (pip) / spatial join
    # must have cloaking area
    if not cloakingarea_u.empty:

        # find points in polygon
        #points_within = gpd.sjoin(group, cloakingarea_u, predicate='within') # returns pandas not gdf
        points_intersect = gpd.sjoin(group, cloakingarea_u, predicate='intersects') # returns pandas not gdf

        # appending to list
        t_pip_list.append(points_intersect)


    else:
        print('user has no cloaking area')
    print('\n')

pip_t_df = pd.concat(t_pip_list)
# drop points in polygon / only keep points not in polygon
cloaked_t = df_nf_a_traj[~df_nf_a_traj.point_id.isin(pip_t_df.point_id.unique())]
print('number of trajectory points removed for user: ', len(df_nf_a_traj)-len(cloaked_t))



#%% plot points in polygon in qgis
points_within.to_csv('output/UberNear/pip/points_within.csv', index=False)
cloakingarea_u.to_csv('output/UberNear/pip/cloakingarea_u.csv', index=False)
group.to_csv('output/UberNear/pip/u_nf_traj.csv', index=False)
cloaked_t.to_csv('output/UberNear/pip/u_cloaked_traj.csv', index=False)