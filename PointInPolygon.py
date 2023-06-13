

#%% import packages and set working directory
import os
import numpy as np
import pandas as pd 
import geopandas as gpd
import matplotlib.pyplot as plt
import shapely

import skmob
from skmob.measures.individual import radius_of_gyration

# set working directory
os.chdir('H:/DataProcessing/MovementAnonymisation/')
os.getcwd()


#%% load data
t = pd.read_csv('Output/Filtering/Trajectories_AddintionalInfo_A_20_28_04.csv')  
t['datetime_nz_dt'] = pd.to_datetime(t['datetime'])

t_gdf = gpd.GeoDataFrame(
    t, geometry=gpd.points_from_xy(t.lng, t.lat))

#%% set crs
t_2193 = t_gdf.set_crs(4326, allow_override=True).to_crs(2193)
print(t_2193.crs)
print(t_2193.head())
t_2193.head(250).plot()



#%% look at cluster centroids to create buffers
c = t_2193[t_2193['centroid'].notnull()]
c.head()

#%%
c[['cluster', 'cluster_id', 'centroid', 'centroid_lng', 'centroid_lat']]

#%%
c['geometry']
#%% set geometry column to centroids, ensure crs is correct
c['centroid_geometry'] = [shapely.Point(xy) for xy in zip(c.centroid_lng, c.centroid_lat)] 
c[['cluster', 'cluster_id', 'centroid', 'centroid_lng', 'centroid_lat', 'centroid_geometry']]

c = c.set_geometry('centroid_geometry')
print(c.geometry)
print('crs after setting geometry to centroids: ', c.crs)

c_2193 = c.set_crs(4326, allow_override=True).to_crs(2193)
print('crs after setting the crs', c_2193.crs)
c_2193.plot() # plot of all centroids

#%% buffer distanced based on ranking



#%% define function to buffer and intersect
def get_tpip(top_rank, c_gdf, buffer_dist, t_gdf):
    '''identifies trajectory points within sensitive buffers
    top_rank = number of top ranks
    c_gdf = gdf of centroids to be buffers
    buffer_dist = buffer distance (in unit of crs, m)
    t_gdf = gdf of all trajectories in sample '''

    # for buffering: one point representing the centroid of a cluster - not multiple
    c_gdf['centroids_d']=c_gdf.duplicated(subset=['cluster_id']) # cluster_id is unique for each user (cluster + uid)
    centroids = c_gdf.loc[c_gdf['centroids_d'] == False]

    # subset centroid data by rank
    top_c = centroids.loc[centroids['rank_5050'] <= top_rank ]
    print(top_c.crs)
    print('ranks included: ', top_c.rank_5050.unique())
    top_c.set_index(['uid','cluster_id', 'point_id'], inplace=True) # to keep cluster id and uid while buffering
    #top_c.head()

    # buffering
    buffered = top_c.buffer(buffer_dist) # creates geopandas Series
    buffered_gdf = buffered.reset_index() # to get a gdf
    buffered_gdf.rename(columns={0: 'buffer_geometry'}, inplace=True) # rename geometry column
    buffered_gdf.set_geometry('buffer_geometry', inplace=True) # set geometry 
    print(buffered_gdf.crs)
    #buffered_gdf.plot()
    #buffered_gdf.head() 

    # point in polygon
    tpip_list = [] # empty list

    u_array = t_gdf['uid'].unique() # array of uids

    for u in u_array:
        print(u)

        # subest trajectories by user
        t_u = t_gdf.loc[t_gdf['uid'] == u]
        n_t_u = t_u.shape[0]
        print('number of points by user ', n_t_u)

        # subest buffers by user
        b_u = buffered_gdf.loc[buffered_gdf['uid'] == u]
        n_b_u = b_u.shape[0]
        print('number of buffers based on significant locations of user ', n_b_u)

        # point in polygon (if polygons are present)
        if not b_u.empty:
            # spatial join
            intersect = gpd.sjoin(t_u, b_u[['cluster_id', 'buffer_geometry']], how='right', predicate='intersects') # geometry column of buffers = '0'
            print('Number of points after intersect ', intersect.shape[0])

            # remove NaN rows
            intersect.dropna(subset=['cluster_id_left'], inplace=True)
            print('Number of points after removing NaN ', intersect.shape[0])

            # check for duplicate points
            intersect['point_id_d'] = intersect.duplicated(subset=['point_id'])
            print('duplicete points?', intersect['point_id_d'].unique())

            if 'True' in intersect['point_id_d'].unique():
                print('at least one point intersects with multiple buffers, keeping first occurence')
                # keep non-duplicates
                intersect = intersect.loc[intersect['point_id_d']==False]

            # count number of points
            n_i_p_u = intersect.shape[0]
            print('Number of points by user that intersect with a buffer ', n_i_p_u)

            # appending to list
            tpip_list.append(intersect)

        else:
            print('user has no buffers to intersect trajectories')

    # list to df
    tpip_df = pd.concat(tpip_list) # points in polygons, to be removed
    # check for duplicate points
    tpip_df['point_id_d'] = tpip_df.duplicated(subset='point_id')
    if 'True' in tpip_df['point_id_d'].unique():
        print('at least one point intersects with multiple buffers, keeping first occurence')
        # keep non-duplicates
        tpip_df = tpip_df.loc[tpip_df['point_id_d']==False]

    return(tpip_df) # points have the geometry of the buffer they intersect with

#%%

tpip_top2_b200 = get_tpip(2, c_2193, 200, t_2193)
tpip_top2_b200



#%% counts of points within sensitive buffers by user

tpip_top2_b200_count_u = tpip_top2_b200.groupby(['uid']).size().reset_index(name='n_pip')
tpip_top2_b200_count_u

tpip_top2_b200_ds = pd.DataFrame(
    {'method': ['tpip top2 200m'], 
    # total number of points (by user) in buffers
    'min_n_pts_u': [tpip_top2_b200_count_u.n_pip.min()],
    'max_n_pts_u': [tpip_top2_b200_count_u.n_pip.max()],
    'mean_n_pts_u': [tpip_top2_b200_count_u.n_pip.mean()], 
    'median_n_pts_u': [tpip_top2_b200_count_u.n_pip.median()], 
    'stdv_n_pts_u': [tpip_top2_b200_count_u.n_pip.std()]
    }
)

tpip_top2_b200_ds


#%% remove point in buffers (tpip) from df 
# array of points to remove - unique point id
tpip_top2_b200_pid = tpip_top2_b200.point_id.unique()

t_2193_cloaked_top2_b200 = t_2193[~t_2193['point_id'].isin(tpip_top2_b200_pid)] # keeps points not in list = removes points in list

#%% calculate points lost
t_2193_cloaked_top2_b200_count_u = t_2193_cloaked_top2_b200.groupby(['uid']).size().reset_index(name='n_pts_acloaking_top2_b200')
t_2193_count_u= t_2193.groupby(['uid']).size().reset_index(name='n_pts_raw')

# join counts based on uid to calculate difference
t_2193_cloaked_top2_b200_diff = pd.merge(t_2193_count_u, t_2193_cloaked_top2_b200_count_u, how="outer", on=['uid', 'uid'])

# calculate points cloaked
t_2193_cloaked_top2_b200_diff['diff_pts_acloaking_top2_b200'] = t_2193_cloaked_top2_b200_diff['n_pts_raw']-t_2193_cloaked_top2_b200_diff['n_pts_acloaking_top2_b200']
t_2193_cloaked_top2_b200_diff


t_2193_cloaked_top2_b200_diff_ds = pd.DataFrame(
    {'method': ['tpip top2 200m'], 
    # total number of points (by user) in buffers
    'min_n_pts_u': [t_2193_cloaked_top2_b200_diff.diff_pts_acloaking_top2_b200.min()],
    'max_n_pts_u': [t_2193_cloaked_top2_b200_diff.diff_pts_acloaking_top2_b200.max()],
    'mean_n_pts_u': [t_2193_cloaked_top2_b200_diff.diff_pts_acloaking_top2_b200.mean()], 
    'median_n_pts_u': [t_2193_cloaked_top2_b200_diff.diff_pts_acloaking_top2_b200.median()], 
    'stdv_n_pts_u': [t_2193_cloaked_top2_b200_diff.diff_pts_acloaking_top2_b200.std()]
    }
)

t_2193_cloaked_top2_b200_diff_ds

