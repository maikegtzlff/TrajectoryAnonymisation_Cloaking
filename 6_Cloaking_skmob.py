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
t = pd.read_csv('Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_significantLocations_Apr-10-2024.csv')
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
    top_c = centroids_gdf.loc[centroids_gdf['cluster_rank'] <= top_rank]
    print(top_c.crs)
    print('ranks included: ', top_c.cluster_rank.unique())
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
    top_c = centroids.loc[centroids['cluster_rank'] <= rank_high]
    print(top_c.crs)
    print('ranks included: ', top_c.cluster_rank.unique())
    top_c.set_index(['uid','cluster_id'], inplace=True) # to keep cluster id and uid while buffering
    #top_c.head()

    medium_c = centroids.loc[centroids['cluster_rank'] > rank_high]
    print(medium_c.crs)
    print('ranks included: ', medium_c.cluster_rank.unique())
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







#%% CLOAKING
# skmob environment
# import skmob
il = get_desc_t(t_2193_sig, 'raw trajectories')
il.round(2)
#%% min, meax etc number of points of raw trajectroy
r =  get_desc_t(t_2193_sig, 'raw trajectories',False)
r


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
from datetime import date
todaydate=date.today()
today = todaydate.strftime("%b-%d-%Y")
t_2193_sig_desc.to_csv(f'Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_significantLocations_incrawcharacteristics_{today}.csv', index=False)  



#%% cloaking not taking sampling interval into account
sigl = [2, 4, 5, 10]
cdist = [100, 200, 500]
cloaked_list = []

for i in sigl:
    for x in cdist:
        print('significance level:', i)
        print('cloaking distance: ', x)

        cloaked_samplingrate = get_cloaking(i, c_2193_u, x, t_2193_sig_desc, f'cloaking_top{i}b{x}')
        cloaked_list.append(cloaked_samplingrate)
        #cloaked_list.append(cloaked_samplingrate[1])

for i in range(len(cloaked_list)):
    print(cloaked_list[i].method.unique())
#%% cloak trajectories by sampling rate/ trajectory length
#%% classify sampling rate
t_2193_sig_desc['tid_sampling_uo60s'] = np.where(t_2193_sig_desc['traj_sampling_s'] < 60, 'u60', 'o60')
t_2193_sig_desc['tid_sampling_uo10s'] = np.where(t_2193_sig_desc['traj_sampling_s'] < 10, 'u10', 'o10')
t_2193_sig_desc.head()

#%% 
print(t_2193_sig_desc.groupby(['tid_sampling_uo60s'])['tid_sampling_uo60s'].count())
# o60     185810
# u60    2863321

print(t_2193_sig_desc.groupby(['tid_sampling_uo10s'])['tid_sampling_uo10s'].count())
# o10    1391553
# u10    1657578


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
def get_cloaking_multiplescenarios(sigl, cdist,
                                   raw_t, 
                                   centroid_t,
                                   si_column):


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
cloaking_uo60s = get_cloaking_multiplescenarios([2, 4, 5, 10], [100, 200, 500], t_2193_sig_desc, c_2193_u, 'tid_sampling_uo60s')          
for i in range(len(cloaking_uo60s)):
    print(cloaking_uo60s[i].method.unique())
#%%
cloaking_uo10s = get_cloaking_multiplescenarios([2, 4, 5, 10], [100, 200, 500], t_2193_sig_desc, c_2193_u, 'tid_sampling_uo10s')          
for i in range(len(cloaking_uo10s)):
    print(cloaking_uo10s[i].method.unique())


#%% cloaking outcome
#cloaked_list
#cloaking_uo60s
#cloaking_uo10s

# lists to df
cloaked = pd.concat(cloaked_list)  
cloaking_uo60s_df = pd.concat(cloaking_uo60s)  
cloaking_uo10s_df = pd.concat(cloaking_uo10s)  

#%% save to csv
cloaked.to_csv(f'Output_Cloaking_top100_alltime/anonymised/cloaked/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_{today}.csv', index=False)  
#%%
cloaking_uo60s_df.to_csv(f'Output_Cloaking_top100_alltime/anonymised/cloaked/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_si_uo60s_{today}.csv', index=False)  
#%%
cloaking_uo10s_df.to_csv(f'Output_Cloaking_top100_alltime/anonymised/cloaked/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_si_uo10s_{today}.csv', index=False)  

#%%
cloaked.groupby(['method'])['nzl'].count()

#%%
print(f'Output_Cloaking_top100_alltime/anonymised/cloaked/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_{today}.csv')
print(f'Output_Cloaking_top100_alltime/anonymised/cloaked/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_si_uo60s_{today}.csv')
print(f'Output_Cloaking_top100_alltime/anonymised/cloaked/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_si_uo10s_{today}.csv')

#%%
cloaked.dtypes
#%%
cloaking_uo60s_df.dtypes
#%%
cloaking_uo10s_df.dtypes
#%%



#############
#%% save to zip
cloaked.to_csv(f'Output_Cloaking_top100_alltime/anonymised/cloaked/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_{today}.zip', index=False)  
#%%
cloaking_uo60s_df.to_csv(f'Output_Cloaking_top100_alltime/anonymised/cloaked/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_si_uo60s_{today}.zip', index=False)  
#%%
cloaking_uo10s_df.to_csv(f'Output_Cloaking_top100_alltime/anonymised/cloaked/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_si_uo10s_{today}.zip', index=False)  
