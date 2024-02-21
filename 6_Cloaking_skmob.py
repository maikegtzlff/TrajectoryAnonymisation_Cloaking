#%% import packages and set working directory
import os
import numpy as np
import pandas as pd 
import geopandas as gpd
import shapely
import shapely.geometry

import skmob
from skmob.measures.individual import radius_of_gyration


# set wd
#os.chdir('H:/DataProcessing/MovementAnonymisation/')
os.chdir('/Users/maikegatzlaff/Library/CloudStorage/OneDrive-TheUniversityofAuckland/DataProcessing/MovementAnonymisation/Cloaking_top100_alltime/')

#%%# load data
t = pd.read_csv('Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_significantLocations.csv')

#%%
print(len(t))
t.head()
      

#%% add datetime from unix timestamp
t['datetime_gmt'] = pd.to_datetime(t['unix_timestamp'], unit='s') 
print('currently no timezone assigned: ', t['datetime_gmt'].dt.tz is None, 'expect True')
t['datetime_gmt_tz'] = t['datetime_gmt'].dt.tz_localize('UTC')
t['datetime_akl_tz'] = t['datetime_gmt_tz'].dt.tz_convert('Pacific/Auckland') # works, start and end time in local time
print('currently no timezone assigned? ', t['datetime_akl_tz'].dt.tz is None, 'expect False')
print(t.dtypes)

t.head()

#%%
print(len(t))
print(t.uid.nunique())
print(t.tid.nunique())
print(len(t)==t.point_id.nunique())

#%%
t_gdf = gpd.GeoDataFrame(
    t, geometry=gpd.points_from_xy(t.lng, t.lat))

# set crs
t_2193_sig = t_gdf.set_crs(4326, allow_override=True).to_crs(2193)
print(t_2193_sig.crs)
print(t_2193_sig.head())
t_2193_sig.head(250).plot()





#%% look at cluster centroids to create gfd of potentially sensitive locations
import shapely
c = t_2193_sig[t_2193_sig['centroid'].notnull()]
c.head()

# set geometry column to centroids, ensure crs is correct
c['centroid_geometry'] = [shapely.geometry.Point(xy) for xy in zip(c.centroid_lng, c.centroid_lat)] 

c = c.set_geometry('centroid_geometry')
print('crs after setting geometry to centroids: ', c.crs)

c_2193 = c.set_crs(4326, allow_override=True).to_crs(2193)
print('crs after setting the crs', c_2193.crs)
c_2193.plot() # plot of all centroids

#%% clean up centroid gdf
#one point representing the centroid of a cluster - not multiple
c_2193['centroids_d']=c_2193.duplicated(subset=['cluster_id']) # cluster_id is unique for each user (cluster + uid)
c_2193_u = c_2193.loc[c_2193['centroids_d'] == False]
print('Number of users in sample: ', c_2193_u.uid.nunique()) # 22
print('Number of centroids in sample: ', c_2193_u.centroid.nunique()) # 4787



### functions ###
#%% define function to cloak gdf
def get_cloaking(top_rank, centroids_gdf, buffer_dist, t_gdf, cmethod):
    '''
    identifies trajectory points within sensitive buffers and removes these from the trajctory gdf
    top_rank = number of top ranks
    c_gdf = gdf of centroids to be buffers
    buffer_dist = buffer distance (in unit of crs, m)
    t_gdf = gdf of all trajectories in sample 
    '''

    # subset centroid data by rank
    top_c = centroids_gdf.loc[centroids_gdf['sig_rank'] <= top_rank]
    print(top_c.crs)
    print('ranks included: ', top_c.sig_rank.unique())
    top_c.set_index(['uid','cluster_id'], inplace=True) # to keep cluster id and uid while buffering
    #top_c.head()

    # buffering centroids
    buffered = top_c.buffer(buffer_dist) # creates geopandas Series
    buffered_gdf = buffered.reset_index() # to get a gdf
    buffered_gdf.rename(columns={0: 'buffer_geometry'}, inplace=True) # rename geometry column
    buffered_gdf.set_geometry('buffer_geometry', inplace=True) # set geometry 
    print(buffered_gdf.crs)
    #buffered_gdf.plot()
    #buffered_gdf.head() 


    # point in polygon
    tpip_list = [] # empty list for trajecytory points in polygon (buffer)
    u_array = t_gdf['uid'].unique() # array of uids of trajectory sample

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
        if n_b_u > 0:
            # spatial join  of trajectories with buffer
            #intersect = t_u.sjoin(b_u, how="left") # works, uid_left and uid_right are the same
            intersect = t_u.sjoin(b_u, how="inner") # inner join: Note the lack of NaNs; dropped anything that didn't intersect
            print('Number of points after intersect ', intersect.shape[0])
            # remove NaN rows
            #intersect.dropna(subset=['cluster_id_left'], inplace=True)
            #print('Number of points after removing NaN ', intersect.shape[0])

            # check for duplicate points
            intersect['point_id_d'] = intersect.duplicated(subset=['point_id'])
            print('duplicete points?', intersect['point_id_d'].unique())

            # keep non-duplicates, regardless of True or False
            intersect_u = intersect.loc[intersect['point_id_d']==False]

            # count number of points
            n_i_p_u = intersect_u.shape[0]
            print('Number of points by user that intersect with a buffer ', n_i_p_u)

            # appending to list
            tpip_list.append(intersect_u)

        else:
            print('user has no buffers to intersect trajectories')

    # list to df
    tpip_df = pd.concat(tpip_list) # points in polygons, to be removed
    print('Number of points in trajectory sample to be removed: ', tpip_df.point_id.nunique()) # 17,753

    # check for duplicate points
    tpip_df['point_id_d'] = tpip_df.duplicated(subset='point_id')
    tpip_df_u = tpip_df.loc[tpip_df['point_id_d']==False] # keep non-duplicates / first occurence of duplicate points

    # removing pip from trajectory gdf
    tpip_a = tpip_df_u.point_id.unique() # array of points to remove
    tpip_cloaked = t_gdf[~t_gdf['point_id'].isin(tpip_a)] # keeps points not in list = removes points in list

    # add cloaking method to df
    tpip_cloaked['method'] = cmethod

    return(tpip_cloaked)


#%% define function to calculate information loss
def get_information_loss(tgdf, mgdf, mmethod, desc=True):
    '''
    calcualtes number of points lost
    tgdf = raw trajectory gdf (noise filtered etc)
    mgdf = masked trajectory gdf
    desc = argument to return description of information loss or information loss by users, True or False, default True
    '''
    # number of points before masking
    tgdf_count_u= tgdf.groupby(['uid']).size().reset_index(name='n_pts_raw')

    # number of points after masking
    mgdf_count_u = mgdf.groupby(['uid']).size().reset_index(name='n_pts_amasking')

    # join df and calculate number of points lost
    t_masked_diff = pd.merge(tgdf_count_u, mgdf_count_u, how="outer", on=['uid', 'uid'])
    t_masked_diff['diff_n_pts_amasking'] = t_masked_diff['n_pts_raw']-t_masked_diff['n_pts_amasking']
    # % of points lost
    t_masked_diff['diff_per_pts_amasking'] = t_masked_diff['diff_n_pts_amasking']/t_masked_diff['n_pts_raw']*100

    # radius of gyration
    m_rg = skmob.measures.individual.radius_of_gyration(mgdf)
    m_rg.rename(columns={'radius_of_gyration': 'radius_of_gyration_km'}, inplace= True)
    m_rg['radius_of_gyration_m'] = m_rg['radius_of_gyration_km'] * 1000 

    # join df 
    t_masked_diff_rg = pd.merge(t_masked_diff, m_rg, how="outer", on=['uid', 'uid'])

    # deciding which df to return
    if desc == False:
        return(t_masked_diff_rg)
    elif desc == True:
        il_desc = pd.DataFrame(
            {'method': [mmethod], 
            # total number of points after masking
            'total_n_pts': [t_masked_diff_rg['n_pts_amasking'].sum()],
            'min_n_pts_u': [t_masked_diff_rg['n_pts_amasking'].min()],
            'max_n_pts_u': [t_masked_diff_rg['n_pts_amasking'].max()],
            'mean_n_pts_u': [t_masked_diff_rg['n_pts_amasking'].mean()], 
            'median_n_pts_u': [t_masked_diff_rg['n_pts_amasking'].median()], 
            'stdv_n_pts_u': [t_masked_diff_rg['n_pts_amasking'].std()], 
            # radius of gyration
            'min_r_gyr_km': [t_masked_diff_rg['radius_of_gyration_km'].min()],
            'max_r_gyr_km': [t_masked_diff_rg['radius_of_gyration_km'].max()],
            'mean_r_gyr_km': [t_masked_diff_rg['radius_of_gyration_km'].mean()], 
            'median_r_gyr_km': [t_masked_diff_rg['radius_of_gyration_km'].median()], 
            'stdv_r_gyr_km': [t_masked_diff_rg['radius_of_gyration_km'].std()], 
            # total number of points lost in data sample
            'total_n_pts_lst': [t_masked_diff_rg['diff_n_pts_amasking'].sum()],
            'total_per_pts_lst': [t_masked_diff_rg['diff_n_pts_amasking'].sum()/t_masked_diff_rg['n_pts_raw'].sum()*100],
            # total number of points (by user) removed
            'min_n_pts_lst_u': [t_masked_diff_rg['diff_n_pts_amasking'].min()],
            'max_n_pts_lst_u': [t_masked_diff_rg['diff_n_pts_amasking'].max()],
            'mean_n_pts_lst_u': [t_masked_diff_rg['diff_n_pts_amasking'].mean()], 
            'median_n_pts_lst_u': [t_masked_diff_rg['diff_n_pts_amasking'].median()], 
            'stdv_n_pts_lst_u': [t_masked_diff_rg['diff_n_pts_amasking'].std()],
            # percentage of points (by user) removed
            'min_per_pts_lst_u': [t_masked_diff_rg['diff_per_pts_amasking'].min()],
            'max_per_pts_lst_u': [t_masked_diff_rg['diff_per_pts_amasking'].max()],
            'mean_per_pts_lst_u': [t_masked_diff_rg['diff_per_pts_amasking'].mean()], 
            'median_per_pts_lst_u': [t_masked_diff_rg['diff_per_pts_amasking'].median()], 
            'stdv_per_pts_lst_u': [t_masked_diff_rg['diff_per_pts_amasking'].std()]             
            }

        )
        return(il_desc)
        
    else:
        print('desc must be True of False to return df')


#%% subset data according to rank and apply cloaking function
def get_cloaking_r(c_gdf, t_gdf, rank_high=2, buffer_dist_high = 500, buffer_dist_medium = 200):
    '''
    identifies trajectory points within sensitive buffers and removes these from the trajctory gdf
    c_gdf = gdf of centroids to be buffers
    t_gdf = gdf of all trajectories in sample 
    rank_high = top ranks for high protection
    buffer_dist = buffer distance (in unit of crs, m)
    '''

    # for buffering: one point representing the centroid of a cluster - not multiple
    c_gdf['centroids_d']=c_gdf.duplicated(subset=['cluster_id']) # cluster_id is unique for each user (cluster + uid)
    centroids = c_gdf.loc[c_gdf['centroids_d'] == False]

    # subset centroid data by rank
    top_c = centroids.loc[centroids['sig_rank'] <= rank_high]
    print(top_c.crs)
    print('ranks included: ', top_c.sig_rank.unique())
    top_c.set_index(['uid','cluster_id'], inplace=True) # to keep cluster id and uid while buffering
    #top_c.head()

    medium_c = centroids.loc[centroids['sig_rank'] > rank_high]
    print(medium_c.crs)
    print('ranks included: ', medium_c.sig_rank.unique())
    medium_c.set_index(['uid','cluster_id'], inplace=True) # to keep cluster id and uid while buffering
    #top_c.head()


    # buffering highly sensitive centroids
    buffered = top_c.buffer(buffer_dist_high) # creates geopandas Series
    buffered_gdf = buffered.reset_index() # to get a gdf
    buffered_gdf.rename(columns={0: 'buffer_geometry'}, inplace=True) # rename geometry column
    buffered_gdf.set_geometry('buffer_geometry', inplace=True) # set geometry 
    print(buffered_gdf.crs)
    #buffered_gdf.plot()
    #buffered_gdf.head() 

    # buffering medium sensitive centroids
    buffered_m = medium_c.buffer(buffer_dist_medium) # creates geopandas Series
    buffered_m_gdf = buffered_m.reset_index() # to get a gdf
    buffered_m_gdf.rename(columns={0: 'buffer_geometry'}, inplace=True) # rename geometry column
    buffered_m_gdf.set_geometry('buffer_geometry', inplace=True) # set geometry 
    print(buffered_m_gdf.crs)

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
        print('number of buffers based on highly significant locations of user ', n_b_u)

        b_m_u = buffered_m_gdf.loc[buffered_m_gdf['uid'] == u]
        n_b_m_u = b_m_u.shape[0]
        print('number of buffers based on medium significant locations of user ', n_b_m_u)

        # point in polygon (if polygons are present)
        if not b_u.empty:
            # spatial join
            intersect = t_u.sjoin(b_u, how="inner") # inner join: Note the lack of NaNs; dropped anything that didn't intersect       
            
            # check for duplicate points
            intersect['point_id_d'] = intersect.duplicated(subset=['point_id'])
            print('duplicete points?', intersect['point_id_d'].unique())
            # keep non-duplicates
            intersect = intersect.loc[intersect['point_id_d']==False]

            # count number of points
            n_i_p_u = intersect.shape[0]
            print('Number of points by user that intersect with a buffer ', n_i_p_u)

            # appending to list
            tpip_list.append(intersect)

        else:
            print('user has no highly sensitive buffers to intersect trajectories')

        if n_b_m_u != 0:
            # spatial join
            intersect_m = gpd.sjoin(t_u, b_m_u[['cluster_id', 'buffer_geometry']], how='right', predicate='intersects') # geometry column of buffers = '0'
            print('Number of points after intersect ', intersect_m.shape[0])

            # remove NaN rows
            intersect_m.dropna(subset=['cluster_id_left'], inplace=True)
            print('Number of points after removing NaN ', intersect_m.shape[0])

            # check for duplicate points
            intersect_m['point_id_d'] = intersect_m.duplicated(subset=['point_id'])
            print('duplicete points?', intersect_m['point_id_d'].unique())

            if 'True' in intersect_m['point_id_d'].unique():
                print('at least one point intersects with multiple buffers, keeping first occurence')
                # keep non-duplicates
                intersect_m = intersect_m.loc[intersect_m['point_id_d']==False]

            # count number of points
            n_i_p_u_m = intersect_m.shape[0]
            print('Number of points by user that intersect with a buffer ', n_i_p_u_m)

            # appending to list
            tpip_list.append(intersect_m)

        else:
            print('user has no medium sensitive buffers to intersect trajectories')


    # list to df
    tpip_df = pd.concat(tpip_list) # points in polygons, to be removed
    # check for duplicate points
    tpip_df['point_id_d'] = tpip_df.duplicated(subset='point_id')
    if 'True' in tpip_df['point_id_d'].unique():
        print('at least one point intersects with multiple buffers, keeping first occurence')
        # keep non-duplicates
        tpip_df = tpip_df.loc[tpip_df['point_id_d']==False] # points have the geometry of the buffer they intersect with

    # removing pip from trajectory gdf
    tpip_a = tpip_df.point_id.unique() # array of points to remove
    tpip_cloaked = t_gdf[~t_gdf['point_id'].isin(tpip_a)] # keeps points not in list = removes points in list

    return(tpip_cloaked)

#%%
#%% description of trajectories 
def get_desc_t(tgdf, cmethod, desc=True):

    # radius of gyration
    rg = skmob.measures.individual.radius_of_gyration(tgdf)
    rg.rename(columns={'radius_of_gyration': 'radius_of_gyration_km'}, inplace= True)
    rg['radius_of_gyration_m'] = rg['radius_of_gyration_km'] * 1000 

    # number of points before masking
    tgdf_count_u= tgdf.groupby(['uid']).size().reset_index(name='n_pts_raw')

    # join rg to count info
    tgdf_count_rg_u = pd.merge(tgdf_count_u, rg, how="outer", on=['uid', 'uid'])

    # deciding which df to return
    if desc == False:
        return(tgdf_count_rg_u)
    elif desc == True:
        il_desc = pd.DataFrame(
            {'method': [cmethod], 
            # total number of points before masking
            'total_n_pts': [tgdf_count_rg_u['n_pts_raw'].sum()],            
            # total number of points 
            'min_n_pts_u': [tgdf_count_rg_u['n_pts_raw'].min()],
            'max_n_pts_u': [tgdf_count_rg_u['n_pts_raw'].max()],
            'mean_n_pts_u': [tgdf_count_rg_u['n_pts_raw'].mean()], 
            'median_n_pts_u': [tgdf_count_rg_u['n_pts_raw'].median()], 
            'stdv_n_pts_u': [tgdf_count_rg_u['n_pts_raw'].std()],
            # radius of gyration
            'min_r_gyr_km': [tgdf_count_rg_u['radius_of_gyration_km'].min()],
            'max_r_gyr_km': [tgdf_count_rg_u['radius_of_gyration_km'].max()],
            'mean_r_gyr_km': [tgdf_count_rg_u['radius_of_gyration_km'].mean()], 
            'median_r_gyr_km': [tgdf_count_rg_u['radius_of_gyration_km'].median()], 
            'stdv_r_gyr_km': [tgdf_count_rg_u['radius_of_gyration_km'].std()]             
            }
        )
        return(il_desc)
        
    else:
        print('desc must be True of False to return df')







#%% MASKING AND TABLE COMPARING MASKING OUTCOMES
# skmob environment
# import skmob
il = get_desc_t(t_2193_sig, 'raw trajectories')
il.round(2)
#%% min, meax etc number of points of raw trajectroy
r =  get_desc_t(t_2193_sig, 'raw trajectories',False)
r

#%% CLOAKING TOP 2 RANKS
cloaked_df_list = []

cloaked_t2_b100 = get_cloaking(2, c_2193_u, 100, t_2193_sig, 'cloaked_t2_b100')
cloaked_t2_b200 = get_cloaking(2, c_2193_u, 200, t_2193_sig, 'cloaked_t2_b200')
cloaked_t2_b500 = get_cloaking(2, c_2193_u, 500, t_2193_sig, 'cloaked_t2_b500')

# append df to list and save to csv
cloaked_df_list.append(cloaked_t2_b100)
cloaked_df_list.append(cloaked_t2_b200)
cloaked_df_list.append(cloaked_t2_b500)


#%% calculate information loss -skmob
cloaked_t2_b100_il = get_information_loss(t_2193_sig, cloaked_t2_b100, 'cloaking top2 b100m')
cloaked_t2_b200_il = get_information_loss(t_2193_sig, cloaked_t2_b200, 'cloaking top2 b200m')
cloaked_t2_b500_il = get_information_loss(t_2193_sig, cloaked_t2_b500, 'cloaking top2 b500m')
# adding to table
il = pd.concat([il, cloaked_t2_b100_il, cloaked_t2_b200_il,cloaked_t2_b500_il]) 
il.round(2)


#%%
# CLOAKING TOP 5 RANKS
cloaked_t5_b100 = get_cloaking(5, c_2193_u, 100, t_2193_sig, 'cloaked_t5_b100')
cloaked_t5_b200 = get_cloaking(5, c_2193_u, 200, t_2193_sig, 'cloaked_t5_b200')
cloaked_t5_b500 = get_cloaking(5, c_2193_u, 500, t_2193_sig, 'cloaked_t5_b500')

# append df to list and save to csv
cloaked_df_list.append(cloaked_t5_b100)
cloaked_df_list.append(cloaked_t5_b200)
cloaked_df_list.append(cloaked_t5_b500)



#%% calculate information loss -skmob
cloaked_t5_b200_il = get_information_loss(t_2193_sig, cloaked_t5_b200, 'cloaking top5 b200m')
cloaked_t5_b500_il = get_information_loss(t_2193_sig, cloaked_t5_b500, 'cloaking top5 b500m')

# adding to table
il = pd.concat([il, cloaked_t5_b200_il, cloaked_t5_b500_il]) 
il.round(2)



#%% save to csv
pd.concat(cloaked_df_list).to_csv('Output_Cloaking_top100_alltime/stops/cloaking/A_1_8_03_top100_ftdf_150kmh_noisefiltered_significantLocations_cloaked.csv', index=False)



#%% load some data
user_metrics = pd.read_csv('Output_Cloaking_top100_alltime/metrics/byuid/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rog_npts_mc_stat_reg_si_tl.csv')
user_metrics

#%% add user metrics (radius of gyration, total points, center of mass, stationarity, regularity, median sampling rate, median trajectory length by user to df)
# 27 users, not 22
#%% check users
print(user_metrics.uid.nunique())
# only keep users for whom stops have been detected and ranked
user_metrics_u = user_metrics[user_metrics['uid'].isin(t_2193_sig.uid.unique())]
print(user_metrics_u.uid.nunique())
print(user_metrics_u.uid.nunique() == t_2193_sig.uid.nunique())

#%% merge user metrics to trajectories
t_2193_sig_usermetrics = t_2193_sig.merge(user_metrics_u, on=['uid'], how='left')
print(len(t_2193_sig)==len(t_2193_sig_usermetrics))
print('len before join: ', len(t_2193_sig))
print('len after join: ', len(t_2193_sig_usermetrics))
#%%
t_2193_sig_usermetrics.head()

#%% trajectory metrics
t_nf_desc = pd.read_csv('Output_Cloaking_top100_alltime/A_1_8_03_top100_ftdf_150kmh_noisefiltered_desc.csv')
t_nf_desc
#%% check users
print(t_nf_desc.uid.nunique())
# only keep users for whom stops have been detected and ranked
t_nf_desc_u = t_nf_desc[t_nf_desc['uid'].isin(t_2193_sig_usermetrics.uid.unique())]
print(t_nf_desc_u.uid.nunique())
print(t_nf_desc_u.uid.nunique() == t_2193_sig_usermetrics.uid.nunique())
#%% minimise df and check for duplicate rows
t_nf_desc_u_m = t_nf_desc_u[['tid', 'traj_sampling_s', 'traj_length_km', 't_l_m']].copy()
# duplicate rows in desc
t_nf_desc_u_m_nd = t_nf_desc_u_m.drop_duplicates() # only keep one record per tid
print(len(t_nf_desc_u) - len(t_nf_desc_u_m)) # no duplicates
print(len(t_nf_desc_u_m_nd) == t_nf_desc_u_m_nd.tid.nunique()) # one row = unqiue tid
t_nf_desc_u_m_nd.head()

#%%
t_2193_sig_desc = t_2193_sig_usermetrics.merge(t_nf_desc_u_m_nd, on=['tid'], how='left')
print('len before join: ', len(t_2193_sig_usermetrics))
print('len after join: ', len(t_2193_sig_desc))
print(len(t_2193_sig_usermetrics) == len(t_2193_sig_desc))
t_2193_sig_desc.head()
#%% save to cvs
t_2193_sig_desc.to_csv('Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_significantLocations_incrawcharacteristics.csv', index=False)  



#%%
t_2193_sig_desc.head()


#%% cloak trajectories by sampling rate/ trajectory length
#%% classify sampling rate
t_2193_sig_desc['tid_sampling_uo60s'] = np.where(t_2193_sig_desc['traj_sampling_s'] < 60, 'u60', 'o60')
t_2193_sig_desc['tid_sampling_uo10s'] = np.where(t_2193_sig_desc['traj_sampling_s'] < 10, 'u10', 'o10')
t_2193_sig_desc.head()

#%% 
print(t_2193_sig_desc.groupby(['tid_sampling_uo60s'])['tid_sampling_uo60s'].count())
# o60     235623
# u60    3933855
print(t_2193_sig_desc.groupby(['tid_sampling_uo10s'])['tid_sampling_uo10s'].count())
# o10    2012183
# u10    2157295


#%%
def get_cloaking_parameters(t_df, c_df, cmethod, sensitivity, buffer, samplingratecol):
    cloaked_si_list = []
    grouped_si = t_df.groupby([samplingratecol]) 
    n= 1

    for key, group in grouped_si:
        print('loop count:', n)
        # look at subsample size
        si = str(key).replace('(', '').replace(',)', '').replace("'", "")
        print('sampling interval:', si)
        print('Number of points with median sampling rate', si,': ', len(group)) # 185810 under 60 seconds, 2863321 over 60 seconds

        # cloaking
        cloaked = get_cloaking(sensitivity, c_df, buffer, group, f'{cmethod}{si}')
        cloaked_si_list.append(cloaked) 

        n=n+1 
    return(cloaked_si_list)


#%% cloak sampling intervals u/o 60 seconds by sensitivity level and cloaking distance
def get_cloaking_multiplescenarios(sig_rank_1, sig_rank_2, 
                                   cdist_1, cdist_2, cdist_3, 
                                   raw_t, 
                                   centroid_t,
                                   si_column):

    sigl = [sig_rank_1, sig_rank_2]
    cdist = [cdist_1, cdist_2, cdist_3]
    cloaked_list = []

    for i in sigl:
        for x in cdist:
            print('significance level:', i)
            print('cloaking distance: ', x)

            cloaked_samplingrate = get_cloaking_parameters(raw_t, centroid_t, f'cloaking_top{i}b{x}_si_', i, x, si_column)
            cloaked_list.append(cloaked_samplingrate[0])
            cloaked_list.append(cloaked_samplingrate[1])
    return(cloaked_list)

#%%
cloaking_uo60s = get_cloaking_multiplescenarios(2, 5, 100, 200, 500, t_2193_sig_desc, c_2193_u, 'tid_sampling_uo60s')          
for i in range(len(cloaking_uo60s)):
    print(cloaking_uo60s[i].method.unique())
#%%
cloaking_uo10s = get_cloaking_multiplescenarios(2, 5, 100, 200, 500, t_2193_sig_desc, c_2193_u, 'tid_sampling_uo10s')          
for i in range(len(cloaking_uo10s)):
    print(cloaking_uo10s[i].method.unique())

#%%






#%% information loss
grouped_si = t_2193_sig_desc.groupby([tid_sampling_uo60s]) 

tid_sampling_uo60s
#%%
for i in cloaked_samplingrate:
    # use corresponding raw trajectory subset
    if i
    # get information loss
    il = get_information_loss(t_2193_u60, i, 'cloaking u60 top2 b200m')
    print(il)
#%%








#%%
# cloaking users with median sampling rates under 60 seconds
il_u6 = get_desc_t(t_2193_u60)
il_u6.round(2)
# min, meax etc number of points of raw trajectroy
r_u60 =  get_desc_t(t_2193_u60, False)
r_u60

# cloaking top 2 ranks
cloaked_u60_t2_b200 = get_cloaking(2, c_2193_u, 200, t_2193_u60)
cloaked_u60_t2_b500 = get_cloaking(2, c_2193_u, 500, t_2193_u60)
# calculate information loss
cloaked_u60_t2_b200_il = get_information_loss(t_2193_u60, cloaked_u60_t2_b200, 'cloaking u60 top2 b200m')
cloaked_u60_t2_b500_il = get_information_loss(t_2193_u60, cloaked_u60_t2_b500, 'cloaking u660 top2 b500m')
# adding to table
il_u6 = pd.concat([il_u6, cloaked_u60_t2_b200_il, cloaked_u60_t2_b500_il]) 
il_u6.round(2)

# cloaking top 5 ranks
cloaked_u60_t5_b200 = get_cloaking(5, c_2193_u, 200, t_2193_u60)
cloaked_u60_t5_b500 = get_cloaking(5, c_2193_u, 500, t_2193_u60)
# calculate information loss
cloaked_u60_t5_b200_il = get_information_loss(t_2193_u60, cloaked_u60_t5_b200, 'cloaking u60 top5 b200m')
cloaked_u60_t5_b500_il = get_information_loss(t_2193_u60, cloaked_u60_t5_b500, 'cloaking u660 top5 b500m')
# adding to table
il_u6 = pd.concat([il_u6, cloaked_u60_t5_b200_il, cloaked_u60_t5_b500_il]) 
il_u6.round(2)
#
#il_u6.to_csv('Output/Masking/Metrics/dist_Cloaking_u60s_sig_informationloss.csv', index=False) 
il_u6.to_csv('Output_Cloaking/Masking/Metrics/dist_Cloaking_u60s_sig_informationloss.csv', index=False) 

#cloaking users with median sampling rates of 60 seconds and over
il_o6 = get_desc_t(t_2193_o60)
il_o6.round(2)
# min, meax etc number of points of raw trajectroy
r_o6 =  get_desc_t(t_2193_o60, False)
r_o6
# cloaking top 2 ranks
cloaked_o60_t2_b200 = get_cloaking(2, c_2193_u, 200, t_2193_o60)
cloaked_o60_t2_b500 = get_cloaking(2, c_2193_u, 500, t_2193_o60)
# calculate information loss
cloaked_o60_t2_b200_il = get_information_loss(t_2193_o60, cloaked_o60_t2_b200, 'cloaking o60 top2 b200m')
cloaked_o60_t2_b500_il = get_information_loss(t_2193_o60, cloaked_o60_t2_b500, 'cloaking o60 top2 b500m')
# adding to table
il_o6 = pd.concat([il_o6, cloaked_o60_t2_b200_il, cloaked_o60_t2_b500_il]) 
il_o6.round(2)

# cloaking top 5 ranks
cloaked_o60_t5_b200 = get_cloaking(5, c_2193_u, 200, t_2193_o60)
cloaked_o60_t5_b500 = get_cloaking(5, c_2193_u, 500, t_2193_o60)
# calculate information loss
cloaked_o60_t5_b200_il = get_information_loss(t_2193_o60, cloaked_o60_t5_b200, 'cloaking o60 top5 b200m')
cloaked_o60_t5_b500_il = get_information_loss(t_2193_o60, cloaked_o60_t5_b500, 'cloaking o660 top5 b500m')
# adding to table
il_o6 = pd.concat([il_o6, cloaked_o60_t5_b200_il, cloaked_o60_t5_b500_il]) 
il_o6.round(2)

#%%
# CLOAKING DISTANCE BASED ON RANK
# cloaking based on ranking
cloaked_br = get_cloaking_r(c_2193_u, t_2193_sig) # 2,718,540 rows vs 2,718,267 unique point ids, 1,487 users
# calculate information loss
cloaked_br_il = get_information_loss(t_2193_sig, cloaked_br, 'cloaking top2 = b 500, r3-5 = b200')
#get_information_loss(t_2193_sig, cloaked_br, 'cloaking top2 = b 500, r3-5 = b200', False)
il = pd.concat([il, cloaked_br_il]) 
il.round(2)

il.reset_index(drop=True, inplace=True)
#il.to_csv('Output/Masking/Metrics/dist_Cloaking_sig_informationloss.csv', index=False) 
il.to_csv('Output_Cloaking/Masking/Metrics/dist_Cloaking_sig_informationloss.csv', index=False) 

il.round(2)
#%%










#%%
# column for sampling rate under 10s
t_2193_sig['tid_sampling_rate_u10s']= np.where(t_2193_sig['traj_sampling_s'] < 10, True, False)

# subset users by sampling rate (under / over 10 seconds) 
t_2193_u10 = t_2193_sig.loc[t_2193_sig['tid_sampling_rate_u10s'] == True]
t_2193_o10 = t_2193_sig.loc[t_2193_sig['tid_sampling_rate_u10s'] == False]
print('Number of users with median sampling rate under 10 seconds', t_2193_u10.uid.nunique()) # 100
print('Number of users with median sampling rate 10 seconds or over', t_2193_o10.uid.nunique()) # 20
print('Number of points with median sampling rate under 10 seconds', t_2193_u10.shape[0]) # 621,865
print('Number of points with median sampling rate 10 seconds or over', t_2193_o10.shape[0]) # 12,977
#%%
# cloaking users with median sampling rates under 10 seconds
il_u10 = get_desc_t(t_2193_u10)
il_u10.round(2)
# min, meax etc number of points of raw trajectroy
r_u10 =  get_desc_t(t_2193_u10, False)
r_u10

# cloaking top 2 ranks
cloaked_u10_t2_b200 = get_cloaking(2, c_2193_u, 200, t_2193_u10)
cloaked_u10_t2_b500 = get_cloaking(2, c_2193_u, 500, t_2193_u10)
# calculate information loss
cloaked_u10_t2_b200_il = get_information_loss(t_2193_u10, cloaked_u10_t2_b200, 'cloaking u10 top2 b200m')
cloaked_u10_t2_b500_il = get_information_loss(t_2193_u10, cloaked_u10_t2_b500, 'cloaking u1010 top2 b500m')
# adding to table
il_u10 = pd.concat([il_u10, cloaked_u10_t2_b200_il, cloaked_u10_t2_b500_il]) 
il_u10.round(2)

# cloaking top 5 ranks
cloaked_u10_t5_b200 = get_cloaking(5, c_2193_u, 200, t_2193_u10)
cloaked_u10_t5_b500 = get_cloaking(5, c_2193_u, 500, t_2193_u10)
# calculate information loss
cloaked_u10_t5_b200_il = get_information_loss(t_2193_u10, cloaked_u10_t5_b200, 'cloaking u10 top5 b200m')
cloaked_u10_t5_b500_il = get_information_loss(t_2193_u10, cloaked_u10_t5_b500, 'cloaking u1010 top5 b500m')
# adding to table
il_u10 = pd.concat([il_u10, cloaked_u10_t5_b200_il, cloaked_u10_t5_b500_il]) 
il_u10.round(2)
#
#il_u10.to_csv('Output/Masking/Metrics/dist_Cloaking_u10s_sig_informationloss.csv', index=False) 

#cloaking users with median sampling rates of 10 seconds and over
il_o10 = get_desc_t(t_2193_o10)
il_o10.round(2)
# min, meax etc number of points of raw trajectroy
r_o10 =  get_desc_t(t_2193_o10, False)
r_o10
# cloaking top 2 ranks
cloaked_o10_t2_b200 = get_cloaking(2, c_2193_u, 200, t_2193_o10)
cloaked_o10_t2_b500 = get_cloaking(2, c_2193_u, 500, t_2193_o10)
# calculate information loss
cloaked_o10_t2_b200_il = get_information_loss(t_2193_o10, cloaked_o10_t2_b200, 'cloaking o10 top2 b200m')
cloaked_o10_t2_b500_il = get_information_loss(t_2193_o10, cloaked_o10_t2_b500, 'cloaking o10 top2 b500m')
# adding to table
il_o10 = pd.concat([il_o10, cloaked_o10_t2_b200_il, cloaked_o10_t2_b500_il]) 
il_o10.round(2)

# cloaking top 5 ranks
cloaked_o10_t5_b200 = get_cloaking(5, c_2193_u, 200, t_2193_o10)
cloaked_o10_t5_b500 = get_cloaking(5, c_2193_u, 500, t_2193_o10)
# calculate information loss
cloaked_o10_t5_b200_il = get_information_loss(t_2193_o10, cloaked_o10_t5_b200, 'cloaking o10 top5 b200m')
cloaked_o10_t5_b500_il = get_information_loss(t_2193_o10, cloaked_o10_t5_b500, 'cloaking o1010 top5 b500m')
# adding to table
il_o10 = pd.concat([il_o10, cloaked_o10_t5_b200_il, cloaked_o10_t5_b500_il]) 
il_o10.round(2)



#%% combine tables
il.insert(1, 'data_sample', 'full')
il_u6.insert(1, 'data_sample', 'sampling interval u 60s')
il_o6.insert(1, 'data_sample', 'sampling interval o 60s')
il_u10.insert(1, 'data_sample', 'sampling interval u 10s')
il_o10.insert(1, 'data_sample', 'sampling interval o 10s')

#
il_a = pd.concat([il,  il_u10, il_o10, il_u6, il_o6,]) 
il_a.reset_index(drop=True, inplace=True)
il_a

#
#il_a.to_csv('Output/Masking/Metrics/dist_Cloaking_sig_informationloss_all.csv', index=False) 
#il_a.round(2)
# smaller table
il_a_r = il_a.drop(columns=['min_n_pts_lst_u', 'max_n_pts_lst_u', 'mean_n_pts_lst_u', 'median_n_pts_lst_u', 'stdv_n_pts_lst_u'])
il_a_r.round(2)
#
il_a_r = il_a_r.fillna(0)
il_a_r.round(2)
#
il_a_r_csv = il_a_r.round(2)
il_a_r_csv.to_csv('Output_Cloaking/A_1_8_03_top100_ftdf_150kmh_nf_dist_Cloaking_sig_mindist_informationloss_all_r.csv', index=False) 



#%% save cloaked trajectories to csv
cloaked_t2_b100.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_t2_b200.csv', index=False) 
cloaked_t2_b200.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_t2_b200.csv', index=False) 
cloaked_t5_b200.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_t5_b200.csv', index=False) 
cloaked_t5_b500.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_t5_b500.csv', index=False) 
cloaked_u60_t2_b500.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_u60_t2_b500.csv', index=False) 
cloaked_u60_t2_b200.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_u60_t2_b200.csv', index=False) 
cloaked_u60_t5_b200.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_u60_t5_b200.csv', index=False) 
cloaked_u60_t5_b500.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_u60_t5_b500.csv', index=False) 
cloaked_o60_t2_b200.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_o60_t2_b200.csv', index=False) 
cloaked_o60_t2_b500.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_o60_t2_b500.csv', index=False) 
cloaked_o60_t5_b200.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_o60_t5_b200.csv', index=False) 
cloaked_o60_t5_b500.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_o60_t5_b500.csv', index=False) 
cloaked_br.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_br.csv', index=False) 
cloaked_u10_t2_b200.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_u10_t2_b200.csv', index=False) 
cloaked_u10_t2_b500.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_u10_t2_b500.csv', index=False) 
cloaked_u10_t5_b200.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_u10_t5_b200.csv', index=False) 
cloaked_u10_t5_b500.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_u10_t5_b500.csv', index=False) 
cloaked_o10_t2_b200.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_o10_t2_b200.csv', index=False) 
cloaked_o10_t2_b500.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_o10_t2_b500.csv', index=False) 
cloaked_o10_t5_b200.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_o10_t5_b200.csv', index=False) 
cloaked_o10_t5_b500.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_o10_t5_b500.csv', index=False) 
il_a_r_csv.to_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_dist_Cloaking_sig_mindist_informationloss_all_r.csv', index=False) 





#%% get traj length after cloaking

# geopandas df to trajectoryCollection
print(type(cloaked_o10_t5_b500))
# create trajectory collection in movingpandas
import movingpandas as mpd
traj_collection_co10_t5_500 = mpd.TrajectoryCollection(cloaked_o10_t5_b500, 'tid', t='datetime_akl_tz_dt', x='lng', y='lat')
print(type(traj_collection_co10_t5_500))
traj_collection_co10_t5_500 # 352 trajectories


#%% define function to get descriptive statitics
def get_stats(df, trajcollection):

    # some descriptive statistics for data sample by trajectory
    t_descr_l = [] # empty list

    for tid in df.tid.unique():
        print(tid)

        # get trajectory
        t = trajcollection.get_trajectory(tid)
        print(t.crs)
        #print(t)
        # get trajectory length in m
        l_m = t.get_length()
        print(l_m)
        # get sampling rate of trajectory
        si = t.get_sampling_interval() # "computed as the median time difference between consecutice rows in th the trajectory's df"
        # same result as t.df.timedelta.median()
        print(si)
        # median radius of gyration
        #   SKMOB

        t_descr_l.append((tid, l_m , si)) # save centroid and cluster number to list
    
    # list to df
    t_descr_df = pd.DataFrame(t_descr_l, columns=['tid', 'traj_length_m', 'traj_sampling'])
    
    # convert timedelta to seconds and m to km
    t_descr_df['traj_sampling_s'] = t_descr_df['traj_sampling'] /np.timedelta64(1,'s')
    t_descr_df['traj_length_km'] = t_descr_df['traj_length_m'] / 1000
    t_descr_df.head()
    
    # get min, max, median
    t_descr_stats = pd.DataFrame(np.array(  [['min', t_descr_df['traj_sampling_s'].min(), round(t_descr_df['traj_length_km'].min(), 3)], 
                            ['max', t_descr_df['traj_sampling_s'].max(), round(t_descr_df['traj_length_km'].max(), 3)],
                            ['median', t_descr_df['traj_sampling_s'].median(), round(t_descr_df['traj_length_km'].median(),3)]]),
                columns=['traj_stats', 'traj_sampling_s', 'traj_length_km'])
    return(t_descr_stats, t_descr_df)


#%%
t_c_010_t5_b500_desc, t__c_010_t5_b500_length_samplingr = get_stats(cloaked_o10_t5_b500, traj_collection_co10_t5_500)
t_c_010_t5_b500_desc
#%% rename columns to distinguish between traj length before and after masking
t__c_010_t5_b500_length_samplingr.rename(columns={'traj_length_m':'traj_length_m_after', 'traj_sampling' : 'traj_sampling_after',
                                                    'traj_sampling_s' : 'traj_sampling_s_after', 'traj_length_km' : 'traj_length_km_after' }, inplace=True)
t__c_010_t5_b500_length_samplingr






#%% join info on traj length after masking to df
print(cloaked_o10_t5_b500['tid_sampling_rate_u10s'].unique()) # no True?
cloaked_o10_t5_b500_u10 = cloaked_o10_t5_b500.loc[cloaked_o10_t5_b500['tid_sampling_rate_u10s'] == True].copy()

#%%
cloaked_o10_t5_b500_tl = cloaked_o10_t5_b500_u10.merge(t__c_010_t5_b500_length_samplingr, how='left', on='tid')
print( len(cloaked_o10_t5_b500_u10) - len(cloaked_o10_t5_b500_tl), 'expected 0')
cloaked_o10_t5_b500_tl
#%% calculate difference in traj length
cloaked_o10_t5_b500_tl['traj_length_km_diff'] = cloaked_o10_t5_b500_tl['traj_length_km_after'] -  cloaked_o10_t5_b500_tl['traj_length_km']
print(cloaked_o10_t5_b500_tl['traj_length_km_diff'].min()) #1.4 km
print(cloaked_o10_t5_b500_tl['traj_length_km_diff'].max()) # 224.8 km
cloaked_o10_t5_b500_tl_utid = cloaked_o10_t5_b500_tl.drop_duplicates(subset=['tid'])
print(cloaked_o10_t5_b500_tl_utid['traj_length_km_diff'].median()) # 13.8 km

#%%
#%% trajectory length
binwidth = 10
fig, ax = plt.subplots(1, figsize=(22,6))
#ax.set_facecolor('#1d1135')
n, bins, patches = plt.hist(cloaked_o10_t5_b500_tl_utid.traj_length_km_after, color='#00467F', 
                            #bins='doane'
                            bins=range(min(cloaked_o10_t5_b500_tl_utid['traj_length_km_after'].astype('int')), max(cloaked_o10_t5_b500_tl_utid['traj_length_km_after'].astype('int')), binwidth)
                            )
#grid
ax.xaxis.grid() # horizontal lines
# ticks
xticks = [(bins[idx+1] + value)/2 for idx, value in enumerate(bins[:-1])]
xticks_labels = [ "{:.0f} to {:.0f}".format(value, bins[idx+1]) for idx, value in enumerate(bins[:-1])]
plt.xticks(xticks, labels = xticks_labels, fontsize=13, rotation=90)
ax.tick_params(axis='x', which='both',length=0)

#plt.title('Histogram of trajectory length\n', loc = 'left', fontsize = 20, c='w')
plt.xlabel('\nTrajectory length in km', fontsize=14)
plt.ylabel('Number of trajecories', fontsize=14)

plt.axvline(cloaked_o10_t5_b500_tl_utid['traj_length_km_after'].median(), color='k', linestyle='dashed', linewidth=1)
min_ylim, max_ylim = plt.ylim()
plt.text(cloaked_o10_t5_b500_tl_utid['traj_length_km_after'].median()*1.05, max_ylim*0.85, '{:.2f} km median trajectory length'.format(cloaked_o10_t5_b500_tl_utid['traj_length_km_after'].median()), fontsize = 16)

plt.show()

#%%
#%% trajectory length
binwidth = 10
fig, ax = plt.subplots(1, figsize=(22,6))
#ax.set_facecolor('#1d1135')
n, bins, patches = plt.hist(cloaked_o10_t5_b500_tl_utid.traj_length_km, color='#00467F', 
                            #bins='doane'
                            bins=range(min(cloaked_o10_t5_b500_tl_utid['traj_length_km'].astype('int')), max(cloaked_o10_t5_b500_tl_utid['traj_length_km'].astype('int')), binwidth)
                            )
#grid
ax.xaxis.grid() # horizontal lines
# ticks
xticks = [(bins[idx+1] + value)/2 for idx, value in enumerate(bins[:-1])]
xticks_labels = [ "{:.0f} to {:.0f}".format(value, bins[idx+1]) for idx, value in enumerate(bins[:-1])]
plt.xticks(xticks, labels = xticks_labels, fontsize=13, rotation=90)
ax.tick_params(axis='x', which='both',length=0)

#plt.title('Histogram of trajectory length\n', loc = 'left', fontsize = 20, c='w')
plt.xlabel('\nTrajectory length in km', fontsize=14)
plt.ylabel('Number of trajecories', fontsize=14)

plt.axvline(cloaked_o10_t5_b500_tl_utid['traj_length_km'].median(), color='k', linestyle='dashed', linewidth=1)
min_ylim, max_ylim = plt.ylim()
plt.text(cloaked_o10_t5_b500_tl_utid['traj_length_km'].median()*1.05, max_ylim*0.85, '{:.2f} km median trajectory length'.format(cloaked_o10_t5_b500_tl_utid['traj_length_km'].median()), fontsize = 16)

plt.show()

#%%