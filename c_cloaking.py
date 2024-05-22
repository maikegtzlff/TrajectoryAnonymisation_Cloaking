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

#%% point in polygon = cloaking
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
        #pip = group.within(cloakingarea_u.loc[0, 'buffer']) # first buffer only, as within works on a 1 to 1 not 1 to many
        # within returns true or false, creating a new gdf keeping the intersection records
        #pip_gdf = group.loc[pip].copy()

        #points_within = gpd.sjoin(group, cloakingarea_u, predicate='within')
        points_intersect = gpd.sjoin(group, cloakingarea_u, predicate='intersects') # returns pandas not gdf


        

        # drop points in polygon / only keep points not in polygon



    print('\n')

#%% plot points in polygon
points_within_gdf = gpd.GeoDataFrame(points_within, geometry=gpd.points_from_xy(points_within.lat, points_within.lng), crs='epsg:4326')
#%%
points_within_gdf_pts = points_within_gdf['geometry'].copy()
#%%
points_within.to_csv('output/UberNear/pip/points_within.csv',  index=False)
# uid_left and right after spatial join, same uid
#%% export buffer for this user
#cloakingarea_u = cloakingarea.loc[cloakingarea['uid'] == name].reset_index()
cloakingarea_u.uid.unique()
#%%
cloakingarea_u.to_csv('output/UberNear/pip/cloakingarea_u.csv',  index=False)
#%% 
group.to_csv('output/UberNear/pip/u_nf_traj.csv',  index=False)

#%%
points_within_gdf_pts.explore()
#%%
type(test)