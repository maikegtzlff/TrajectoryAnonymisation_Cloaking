

#%% import packages and set working directory
import os
import numpy as np
import pandas as pd 
import geopandas as gpd
import shapely

import matplotlib.pyplot as plt
from matplotlib import rcParams
plt.style.use("ggplot")
rcParams['figure.figsize'] = (12, 6)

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
t_2193_r = t_gdf.set_crs(4326, allow_override=True).to_crs(2193)
print(t_2193_r.crs)
print(t_2193_r.head())
t_2193_r.head(250).plot()



#%% calculate length of trajectory 
t_2193_r.drop(columns=['uid_distance_straight_line_km'], inplace=True)
t_2193_r.head()

#%% Computes the distance (in kilometers) travelled straight line by a set of individuals in a TrajDataFrame.
# The input TrajDataFrame must be sorted in ascending order by datetime.
t_2193_s_dt = t_2193_r.sort_values(['uid','datetime_nz_dt'], ascending=True) 
t_2193_s_dt.head()
#%%
t_2193_l = skmob.measures.individual.distance_straight_line(t_2193_s_dt, show_progress=True)
t_2193_l.rename(columns={'distance_straight_line':'uid_distance_straight_line_km'}, inplace = True)
t_2193_l.head()

#%% distribution of trajectory length
print('max distance by a user in m: ', t_2193_l['uid_distance_straight_line_km'].max()) # 2409 km
print('min distance by a user in m: ', t_2193_l['uid_distance_straight_line_km'].min()) # 0.001 km = 1m
print('mean distance by a user in m: ', t_2193_l['uid_distance_straight_line_km'].mean()) # 139 km
print('median distance by a user in m: ', t_2193_l['uid_distance_straight_line_km'].median()) # 57 km
print('stdv distance by a user in m: ', t_2193_l['uid_distance_straight_line_km'].std()) # 209 km

t_2193_l.plot.hist(bins=24)
plt.title('Distribution of trajectory lenght by user')
plt.xlabel('trajectory length in km')
#plt.xlim(0,50) # setting limits for counts / not including outliers
plt.show()

#%% add user trajectory length to df
t_2193_dist = pd.merge(t_2193_r, t_2193_l, on= 'uid')
t_2193_dist

#%% filter trajectories with a length of more than 500m
t_2193 = t_2193_dist.loc[t_2193_dist['uid_distance_straight_line_km']>=0.5]

print('Number of points before trajectoy length constrain: ', t_2193_dist.shape[0])
print('Number of points after applying minimum of 500m trajectory lenght: ', t_2193.shape[0])
print('Number of points with a total trajectory length under 500m: ',  t_2193_dist.shape[0] - t_2193.shape[0])

print('Number of users before trajectoy length constrain: ', t_2193_dist.uid.nunique())
print('Number of users after applying minimum of 500m trajectory lenght: ', t_2193.uid.nunique())
print('Number of users with a total trajectory length under 500m: ',  t_2193_dist.uid.nunique() - t_2193.uid.nunique())
t_2193.head()

#%% export as csv
t_2193.to_csv('Output/Filtering/t_2193_A_20_28_04.csv', index=False)  





#%% look at cluster centroids to create gfd of potentially sensitive locations
c = t_2193[t_2193['centroid'].notnull()]
c.head()

#%% set geometry column to centroids, ensure crs is correct
c['centroid_geometry'] = [shapely.Point(xy) for xy in zip(c.centroid_lng, c.centroid_lat)] 

c = c.set_geometry('centroid_geometry')
print('crs after setting geometry to centroids: ', c.crs)

c_2193 = c.set_crs(4326, allow_override=True).to_crs(2193)
print('crs after setting the crs', c_2193.crs)
c_2193.plot() # plot of all centroids





#%% define function to cloak gdf
def get_cloaking(top_rank, c_gdf, buffer_dist, t_gdf):
    '''
    identifies trajectory points within sensitive buffers and removes these from the trajctory gdf
    top_rank = number of top ranks
    c_gdf = gdf of centroids to be buffers
    buffer_dist = buffer distance (in unit of crs, m)
    t_gdf = gdf of all trajectories in sample 
    '''

    # for buffering: one point representing the centroid of a cluster - not multiple
    c_gdf['centroids_d']=c_gdf.duplicated(subset=['cluster_id']) # cluster_id is unique for each user (cluster + uid)
    centroids = c_gdf.loc[c_gdf['centroids_d'] == False]

    # subset centroid data by rank
    top_c = centroids.loc[centroids['rank_5050'] <= top_rank]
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
        tpip_df = tpip_df.loc[tpip_df['point_id_d']==False] # points have the geometry of the buffer they intersect with

    # removing pip from trajectory gdf
    tpip_a = tpip_df.point_id.unique() # array of points to remove
    tpip_cloaked = t_gdf[~t_gdf['point_id'].isin(tpip_a)] # keeps points not in list = removes points in list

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
            'min_r_gyr_m': [t_masked_diff_rg['radius_of_gyration_m'].min()],
            'max_r_gyr_m': [t_masked_diff_rg['radius_of_gyration_m'].max()],
            'mean_r_gyr_m': [t_masked_diff_rg['radius_of_gyration_m'].mean()], 
            'median_r_gyr_m': [t_masked_diff_rg['radius_of_gyration_m'].median()], 
            'stdv_r_gyr_m': [t_masked_diff_rg['radius_of_gyration_m'].std()], 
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
        


#%% description of trajectories 
def get_desc_t(tgdf, desc=True):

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
            {'method': ['raw trajectories'], 
            # total number of points before masking
            'total_n_pts': [tgdf_count_rg_u['n_pts_raw'].sum()],            
            # total number of points 
            'min_n_pts_u': [tgdf_count_rg_u['n_pts_raw'].min()],
            'max_n_pts_u': [tgdf_count_rg_u['n_pts_raw'].max()],
            'mean_n_pts_u': [tgdf_count_rg_u['n_pts_raw'].mean()], 
            'median_n_pts_u': [tgdf_count_rg_u['n_pts_raw'].median()], 
            'stdv_n_pts_u': [tgdf_count_rg_u['n_pts_raw'].std()],
            # radius of gyration
            'min_r_gyr_m': [tgdf_count_rg_u['radius_of_gyration_m'].min()],
            'max_r_gyr_m': [tgdf_count_rg_u['radius_of_gyration_m'].max()],
            'mean_r_gyr_m': [tgdf_count_rg_u['radius_of_gyration_m'].mean()], 
            'median_r_gyr_m': [tgdf_count_rg_u['radius_of_gyration_m'].median()], 
            'stdv_r_gyr_m': [tgdf_count_rg_u['radius_of_gyration_m'].std()]             
            }
        )
        return(il_desc)
        
    else:
        print('desc must be True of False to return df')






#%% number of rows vs number of unique point_ids
print('Number of rows ', t_2193.shape[0]) # 2,740,888
print('Number of unique point ids ', t_2193.point_id.nunique()) # 2,739,700
print('Number of unqiue timestamps: ', t_2193.unix_timestamp.nunique()) # 668,042
#%% one user
u_pts = t_2193.loc[t_2193['uid']=='003bce0d873c85563d33b7fff4fb1268ac00d8c1']
print('Number of rows ', u_pts.shape[0]) # 2421
print('Number of unique point ids ', u_pts.point_id.nunique()) # 2421
print('Number of unqiue timestamps: ', u_pts.unix_timestamp.nunique()) # 2421
#%% find users with duplicate point_ids
pts = t_2193
pts['d_point_id'] = d_pts.duplicated(subset=['point_id'], keep=False) # all duplicates are True 
pts['d_point_id'].unique()
#%%
d_pts = pts.loc[pts['d_point_id'] == True]
d_pts # 2,376 rows, excpected 1,188 (t_2193.shape[0] - t_2193.point_id.nunique())
#%%
d_pts_ = d_pts[['uid', 'unix_timestamp', 'point_id', 'lat', 'lng']].copy()
d_pts_.sort_values(by='point_id', ascending=True)
#%% number of users with this issue
d_pts.uid.nunique() # 401
#%% number of points on average by user with this problem
d_pts_count_u = d_pts.groupby(['uid']).size().reset_index(name='n_pts')
d_pts_count_u.n_pts.mean()

#%% find duplicate point ids
t_2193_d = t_2193
t_2193_d['d_point_id'] = t_2193_d.duplicated(subset=['point_id'], keep='first') # first : Mark duplicates as True except for the first occurrence.
print(t_2193_d['d_point_id'].unique())
# only keep first occurence of duplicate point ids
t_2193 = t_2193_d.loc[t_2193_d['d_point_id']==False]
#%%
print(pts.shape[0] - t_2193.shape[0]) # number of points removed: 1188
#%%




# CLOAKING USERS WITH AT LEAST ONE SIGNIFICANT LOCATION (user_sig_locations.py)
#t_2193_backup = t_2193
#%%
#t_2193 = t_2193_sig # df with users who have at least one significant location

#%% MASKING AND TABLE COMPARING MASKING OUTCOMES
il = get_desc_t(t_2193)
il.round(2)

#%% min, meax etc number of points of raw trajectroy
r =  get_desc_t(t_2193, False)
r
#%% histogram of number of points by user
r['n_pts_raw'].plot.hist(bins=24)
plt.title('Distribution of raw trajectory points by user')
plt.xlabel('Number of trajectory points by user')
#plt.xlim(0,8000) # setting limits for counts / not including outliers
plt.show()






#%% CLOAKING TOP 2 RANKS
cloaked_t2_b200 = get_cloaking(2, c_2193, 200, t_2193)
cloaked_t2_b500 = get_cloaking(2, c_2193, 500, t_2193)
#%% calculate information loss
cloaked_t2_b200_il = get_information_loss(t_2193, cloaked_t2_b200, 'cloaking top2 b200m')
cloaked_t2_b500_il = get_information_loss(t_2193, cloaked_t2_b500, 'cloaking top2 b500m')
# adding to table
il = pd.concat([il, cloaked_t2_b200_il,cloaked_t2_b500_il]) 
il.round(2)



#%% CLOAKING TOP 5 RANKS
cloaked_t5_b200 = get_cloaking(5, c_2193, 200, t_2193)
cloaked_t5_b500 = get_cloaking(5, c_2193, 500, t_2193)
#%% calculate information loss
cloaked_t5_b200_il = get_information_loss(t_2193, cloaked_t5_b200, 'cloaking top5 b200m')
cloaked_t5_b500_il = get_information_loss(t_2193, cloaked_t5_b500, 'cloaking top5 b500m')
#  adding to table
il = pd.concat([il, cloaked_t5_b200_il, cloaked_t5_b500_il]) 
il.round(2)



#%% subset users by sampling rate (under / over 60 seconds)
t_2193_u60 = t_2193.loc[t_2193['median_time_diff_s_id'] < 60]
t_2193_o60 = t_2193.loc[t_2193['median_time_diff_s_id'] >= 60]
print('Number of users with median sampling rate under 60 seconds', t_2193_u60.uid.nunique()) # 742
print('Number of users with median sampling rate 60 seconds or over', t_2193_o60.uid.nunique()) # 745

print('Number of points with median sampling rate under 60 seconds', t_2193_u60.shape[0]) # 1,278,201
print('Number of points with median sampling rate 60 seconds or over', t_2193_o60.shape[0]) # 1,462,687

#%%
t_2193_u30 = t_2193.loc[t_2193['median_time_diff_s_id'] < 30]
t_2193_o30 = t_2193.loc[t_2193['median_time_diff_s_id'] >= 30]
print('Number of users with median sampling rate under 30 seconds', t_2193_u30.uid.nunique()) # 519
print('Number of users with median sampling rate 30 seconds or over', t_2193_o30.uid.nunique()) # 968

print('Number of points with median sampling rate under 30 seconds', t_2193_u30.shape[0]) # 667,701
print('Number of points with median sampling rate 30 seconds or over', t_2193_o30.shape[0]) # 2,073,187

#%% distribution of median sampling rates
t_2193['median_time_diff_s_id'].plot.hist(bins=10)
plt.title('Distribution of median sampling rate by user')
plt.xlabel('Median sampling rates in seconds')
#plt.xlim(0,8000) # setting limits for counts / not including outliers
plt.show()




#%% cloaking users with median sampling rates under 60 seconds
il_u6 = get_desc_t(t_2193_u60)
il_u6.round(2)

#%% min, meax etc number of points of raw trajectroy
r_u60 =  get_desc_t(t_2193_u60, False)
r_u60
#%% histogram of number of points by user
r_u60['n_pts_raw'].plot.hist(bins=24)
plt.title('Distribution of raw trajectory points by user - users with a median sampling rate under 60 seconds')
plt.xlabel('Number of trajectory points by user')
#plt.xlim(0,8000) # setting limits for counts / not including outliers
plt.show()


#%% cloaking top 2 ranks
cloaked_u60_t2_b200 = get_cloaking(2, c_2193, 200, t_2193_u60)
cloaked_u60_t2_b500 = get_cloaking(2, c_2193, 500, t_2193_u60)
#%%% calculate information loss
cloaked_u60_t2_b200_il = get_information_loss(t_2193_u60, cloaked_u60_t2_b200, 'cloaking u60 top2 b200m')
cloaked_u60_t2_b500_il = get_information_loss(t_2193_u60, cloaked_u60_t2_b500, 'cloaking u660 top2 b500m')
# adding to table
il_u6 = pd.concat([il_u6, cloaked_u60_t2_b200_il, cloaked_u60_t2_b500_il]) 
il_u6.round(2)

# cloaking top 5 ranks
cloaked_u60_t5_b200 = get_cloaking(5, c_2193, 200, t_2193_u60)
cloaked_u60_t5_b500 = get_cloaking(5, c_2193, 500, t_2193_u60)
#%%% calculate information loss
cloaked_u60_t5_b200_il = get_information_loss(t_2193_u60, cloaked_u60_t5_b200, 'cloaking u60 top5 b200m')
cloaked_u60_t5_b500_il = get_information_loss(t_2193_u60, cloaked_u60_t5_b500, 'cloaking u660 top5 b500m')
# adding to table
il_u6 = pd.concat([il_u6, cloaked_u60_t5_b200_il, cloaked_u60_t5_b500_il]) 
il_u6.round(2)

#%%
il_u6.to_csv('Output/Masking/Metrics/Cloaking_u60s_informationloss.csv', index=False) 



#%% cloaking users with median sampling rates of 60 seconds and over
#%% cloaking users with median sampling rates under 60 seconds
il_o6 = get_desc_t(t_2193_o60)
il_o6.round(2)

#%% min, meax etc number of points of raw trajectroy
r_o6 =  get_desc_t(t_2193_o60, False)
r_o6
#%% histogram of number of points by user
r_o6['n_pts_raw'].plot.hist(bins=24)
plt.title('Distribution of raw trajectory points by user - users with a median sampling rate over 60 seconds')
plt.xlabel('Number of trajectory points by user')
#plt.xlim(0,8000) # setting limits for counts / not including outliers
plt.show()

#%% cloaking top 2 ranks
cloaked_o60_t2_b200 = get_cloaking(2, c_2193, 200, t_2193_o60)
cloaked_o60_t2_b500 = get_cloaking(2, c_2193, 500, t_2193_o60)
#%%% calculate information loss
cloaked_o60_t2_b200_il = get_information_loss(t_2193_o60, cloaked_o60_t2_b200, 'cloaking o60 top2 b200m')
cloaked_o60_t2_b500_il = get_information_loss(t_2193_o60, cloaked_o60_t2_b500, 'cloaking o60 top2 b500m')
# adding to table
il_o6 = pd.concat([il_o6, cloaked_o60_t2_b200_il, cloaked_o60_t2_b500_il]) 
il_o6.round(2)

# cloaking top 5 ranks
cloaked_o60_t5_b200 = get_cloaking(5, c_2193, 200, t_2193_o60)
cloaked_o60_t5_b500 = get_cloaking(5, c_2193, 500, t_2193_o60)
#%%% calculate information loss
cloaked_o60_t5_b200_il = get_information_loss(t_2193_o60, cloaked_o60_t5_b200, 'cloaking o60 top5 b200m')
cloaked_o60_t5_b500_il = get_information_loss(t_2193_o60, cloaked_o60_t5_b500, 'cloaking o660 top5 b500m')
# adding to table
il_o6 = pd.concat([il_o6, cloaked_o60_t5_b200_il, cloaked_o60_t5_b500_il]) 
il_o6.round(2)

#%%
il_o6.to_csv('Output/Masking/Metrics/Cloaking_o60s_informationloss.csv', index=False) 








#%% CLOAKING DISTANCE BASED ON RANK
# subset data according to rank and apply cloaking function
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
    top_c = centroids.loc[centroids['rank_5050'] <= rank_high]
    print(top_c.crs)
    print('ranks included: ', top_c.rank_5050.unique())
    top_c.set_index(['uid','cluster_id', 'point_id'], inplace=True) # to keep cluster id and uid while buffering
    #top_c.head()

    medium_c = centroids.loc[centroids['rank_5050'] > rank_high]
    print(medium_c.crs)
    print('ranks included: ', medium_c.rank_5050.unique())
    medium_c.set_index(['uid','cluster_id', 'point_id'], inplace=True) # to keep cluster id and uid while buffering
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




#%% cloaking based on ranking
cloaked_br = get_cloaking_r(c_2193, t_2193) # 2,718,540 rows vs 2,718,267 unique point ids, 1,487 users

#%%
# calculate information loss
cloaked_br_il = get_information_loss(t_2193, cloaked_br, 'cloaking top2 = b 500, r3-5 = b200')
cloaked_br_il

#%%
get_information_loss(t_2193, cloaked_br, 'cloaking top2 = b 500, r3-5 = b200', False)


#%%
il = pd.concat([il, cloaked_br_il]) 
il.round(2)

#%
il.reset_index(drop=True, inplace=True)
#%%
il.to_csv('Output/Masking/Metrics/Cloaking_informationloss.csv', index=False) 
il.round(2)


#%% combine tables
il.insert(1, 'data_sample', 'full')
il_u6.insert(1, 'data_sample', 'sampling interval u 60s')
il_o6.insert(1, 'data_sample', 'sampling interval o 60s')
#%%
il_a = pd.concat([il, il_u6, il_o6]) 
il_a.reset_index(drop=True, inplace=True)
il_a

#%%
il_a.to_csv('Output/Masking/Metrics/Cloaking_informationloss_all.csv', index=False) 
il_a.round(2)



#%% smaller table
il_a_r = il_a.drop(columns=['min_n_pts_lst_u', 'max_n_pts_lst_u', 'mean_n_pts_lst_u', 'median_n_pts_lst_u', 'stdv_n_pts_lst_u'])
il_a_r.round(2)
#%%
il_a_r = il_a_r.fillna(0)
il_a_r.round(2)

#%%
il_a_r_csv = il_a_r.round(2)
il_a_r_csv.to_csv('Output/Masking/Metrics/Cloaking_informationloss_all_r.csv', index=False) 





#%% CLOAKING WITH TRAJECTORIES NOT LIMITEd TO 500m OR MORE
#%%
#t_2193_backup = t_2193
t_2193_sig_backup = t_2193
t_2193 = t_2193_sig # df with users who have at least one significant location, alls users including those with trajectory lengths under 500m 


#%% MASKING AND TABLE COMPARING MASKING OUTCOMES
il = get_desc_t(t_2193)
il.round(2)

#%% min, meax etc number of points of raw trajectroy
r =  get_desc_t(t_2193, False)
r
#%% histogram of number of points by user
r['n_pts_raw'].plot.hist(bins=24)
plt.title('Distribution of raw trajectory points by user')
plt.xlabel('Number of trajectory points by user')
#plt.xlim(0,8000) # setting limits for counts / not including outliers
plt.show()



#%% CLOAKING TOP 2 RANKS
cloaked_t2_b200 = get_cloaking(2, c_2193, 200, t_2193)
cloaked_t2_b500 = get_cloaking(2, c_2193, 500, t_2193)
#%% calculate information loss
cloaked_t2_b200_il = get_information_loss(t_2193, cloaked_t2_b200, 'cloaking top2 b200m')
cloaked_t2_b500_il = get_information_loss(t_2193, cloaked_t2_b500, 'cloaking top2 b500m')
# adding to table
il = pd.concat([il, cloaked_t2_b200_il,cloaked_t2_b500_il]) 
il.round(2)



#%% CLOAKING TOP 5 RANKS
cloaked_t5_b200 = get_cloaking(5, c_2193, 200, t_2193)
cloaked_t5_b500 = get_cloaking(5, c_2193, 500, t_2193)
#%% calculate information loss
cloaked_t5_b200_il = get_information_loss(t_2193, cloaked_t5_b200, 'cloaking top5 b200m')
cloaked_t5_b500_il = get_information_loss(t_2193, cloaked_t5_b500, 'cloaking top5 b500m')
#  adding to table
il = pd.concat([il, cloaked_t5_b200_il, cloaked_t5_b500_il]) 
il.round(2)



#%% subset users by sampling rate (under / over 60 seconds)
t_2193_u60 = t_2193.loc[t_2193['median_time_diff_s_id'] < 60]
t_2193_o60 = t_2193.loc[t_2193['median_time_diff_s_id'] >= 60]
print('Number of users with median sampling rate under 60 seconds', t_2193_u60.uid.nunique()) # 742
print('Number of users with median sampling rate 60 seconds or over', t_2193_o60.uid.nunique()) # 745

print('Number of points with median sampling rate under 60 seconds', t_2193_u60.shape[0]) # 1,278,201
print('Number of points with median sampling rate 60 seconds or over', t_2193_o60.shape[0]) # 1,462,687

#%%
t_2193_u30 = t_2193.loc[t_2193['median_time_diff_s_id'] < 30]
t_2193_o30 = t_2193.loc[t_2193['median_time_diff_s_id'] >= 30]
print('Number of users with median sampling rate under 30 seconds', t_2193_u30.uid.nunique()) # 519
print('Number of users with median sampling rate 30 seconds or over', t_2193_o30.uid.nunique()) # 968

print('Number of points with median sampling rate under 30 seconds', t_2193_u30.shape[0]) # 667,701
print('Number of points with median sampling rate 30 seconds or over', t_2193_o30.shape[0]) # 2,073,187

#%% distribution of median sampling rates
t_2193['median_time_diff_s_id'].plot.hist(bins=10)
plt.title('Distribution of median sampling rate by user')
plt.xlabel('Median sampling rates in seconds')
#plt.xlim(0,8000) # setting limits for counts / not including outliers
plt.show()




#%% cloaking users with median sampling rates under 60 seconds
il_u6 = get_desc_t(t_2193_u60)
il_u6.round(2)

#%% min, meax etc number of points of raw trajectroy
r_u60 =  get_desc_t(t_2193_u60, False)
r_u60
#%% histogram of number of points by user
r_u60['n_pts_raw'].plot.hist(bins=24)
plt.title('Distribution of raw trajectory points by user - users with a median sampling rate under 60 seconds')
plt.xlabel('Number of trajectory points by user')
#plt.xlim(0,8000) # setting limits for counts / not including outliers
plt.show()


#%% cloaking top 2 ranks
cloaked_u60_t2_b200 = get_cloaking(2, c_2193, 200, t_2193_u60)
cloaked_u60_t2_b500 = get_cloaking(2, c_2193, 500, t_2193_u60)
#%%% calculate information loss
cloaked_u60_t2_b200_il = get_information_loss(t_2193_u60, cloaked_u60_t2_b200, 'cloaking u60 top2 b200m')
cloaked_u60_t2_b500_il = get_information_loss(t_2193_u60, cloaked_u60_t2_b500, 'cloaking u660 top2 b500m')
# adding to table
il_u6 = pd.concat([il_u6, cloaked_u60_t2_b200_il, cloaked_u60_t2_b500_il]) 
il_u6.round(2)

# cloaking top 5 ranks
cloaked_u60_t5_b200 = get_cloaking(5, c_2193, 200, t_2193_u60)
cloaked_u60_t5_b500 = get_cloaking(5, c_2193, 500, t_2193_u60)
#%%% calculate information loss
cloaked_u60_t5_b200_il = get_information_loss(t_2193_u60, cloaked_u60_t5_b200, 'cloaking u60 top5 b200m')
cloaked_u60_t5_b500_il = get_information_loss(t_2193_u60, cloaked_u60_t5_b500, 'cloaking u660 top5 b500m')
# adding to table
il_u6 = pd.concat([il_u6, cloaked_u60_t5_b200_il, cloaked_u60_t5_b500_il]) 
il_u6.round(2)

#%%
il_u6.to_csv('Output/Masking/Metrics/dist_Cloaking_u60s_sig_informationloss.csv', index=False) 



#%% cloaking users with median sampling rates of 60 seconds and over
#%% cloaking users with median sampling rates under 60 seconds
il_o6 = get_desc_t(t_2193_o60)
il_o6.round(2)

#%% min, meax etc number of points of raw trajectroy
r_o6 =  get_desc_t(t_2193_o60, False)
r_o6
#%% histogram of number of points by user
r_o6['n_pts_raw'].plot.hist(bins=24)
plt.title('Distribution of raw trajectory points by user - users with a median sampling rate over 60 seconds')
plt.xlabel('Number of trajectory points by user')
#plt.xlim(0,8000) # setting limits for counts / not including outliers
plt.show()

#%% cloaking top 2 ranks
cloaked_o60_t2_b200 = get_cloaking(2, c_2193, 200, t_2193_o60)
cloaked_o60_t2_b500 = get_cloaking(2, c_2193, 500, t_2193_o60)
#%%% calculate information loss
cloaked_o60_t2_b200_il = get_information_loss(t_2193_o60, cloaked_o60_t2_b200, 'cloaking o60 top2 b200m')
cloaked_o60_t2_b500_il = get_information_loss(t_2193_o60, cloaked_o60_t2_b500, 'cloaking o60 top2 b500m')
# adding to table
il_o6 = pd.concat([il_o6, cloaked_o60_t2_b200_il, cloaked_o60_t2_b500_il]) 
il_o6.round(2)

# cloaking top 5 ranks
cloaked_o60_t5_b200 = get_cloaking(5, c_2193, 200, t_2193_o60)
cloaked_o60_t5_b500 = get_cloaking(5, c_2193, 500, t_2193_o60)
#%%% calculate information loss
cloaked_o60_t5_b200_il = get_information_loss(t_2193_o60, cloaked_o60_t5_b200, 'cloaking o60 top5 b200m')
cloaked_o60_t5_b500_il = get_information_loss(t_2193_o60, cloaked_o60_t5_b500, 'cloaking o660 top5 b500m')
# adding to table
il_o6 = pd.concat([il_o6, cloaked_o60_t5_b200_il, cloaked_o60_t5_b500_il]) 
il_o6.round(2)

#%%
il_o6.to_csv('Output/Masking/Metrics/dist_Cloaking_o60s_sig_informationloss.csv', index=False) 








#%% CLOAKING DISTANCE BASED ON RANK
#%% cloaking based on ranking
cloaked_br = get_cloaking_r(c_2193, t_2193) # 2,718,540 rows vs 2,718,267 unique point ids, 1,487 users

#%%
# calculate information loss
cloaked_br_il = get_information_loss(t_2193, cloaked_br, 'cloaking top2 = b 500, r3-5 = b200')
cloaked_br_il

#%%
get_information_loss(t_2193, cloaked_br, 'cloaking top2 = b 500, r3-5 = b200', False)


#%%
il = pd.concat([il, cloaked_br_il]) 
il.round(2)

#%
il.reset_index(drop=True, inplace=True)
#%%
il.to_csv('Output/Masking/Metrics/dist_Cloaking_sig_informationloss.csv', index=False) 
il.round(2)


#%% combine tables
il.insert(1, 'data_sample', 'full')
il_u6.insert(1, 'data_sample', 'sampling interval u 60s')
il_o6.insert(1, 'data_sample', 'sampling interval o 60s')
#%%
il_a = pd.concat([il, il_u6, il_o6]) 
il_a.reset_index(drop=True, inplace=True)
il_a

#%%
il_a.to_csv('Output/Masking/Metrics/dist_Cloaking_sig_informationloss_all.csv', index=False) 
il_a.round(2)



#%% smaller table
il_a_r = il_a.drop(columns=['min_n_pts_lst_u', 'max_n_pts_lst_u', 'mean_n_pts_lst_u', 'median_n_pts_lst_u', 'stdv_n_pts_lst_u'])
il_a_r.round(2)
#%%
il_a_r = il_a_r.fillna(0)
il_a_r.round(2)

#%%
il_a_r_csv = il_a_r.round(2)
il_a_r_csv.to_csv('Output/Masking/Metrics/dist_Cloaking_sig_informationloss_all_r.csv', index=False) 

#%%



























##%% DISTRIBUTIONS
#%% Distributions top2 ranks, 200m buffer
c_t2_b200_il =  get_information_loss(t_2193, cloaked_t2_b200, 'cloaking top2 b200m', False)
c_t2_b200_il
# histogram of trajectory points after masking
c_t2_b200_il['n_pts_amasking'].plot.hist(bins=24)
plt.title('Distribution of trajectory points lost after cloaking - cloaking based on top 2 ranks, buffer 200m')
plt.xlabel('Number of trajectory points by user')
#plt.xlim(0,8000) # setting limits for counts / not including outliers
plt.show()
#%% histogram of percentage of trajectory points lost
c_t2_b200_il['diff_per_pts_amasking'].plot.hist(bins=12)
plt.title('Distribution of percentage of trajectory points lost after cloaking - cloaking based on top 2 ranks, buffer 200m')
plt.xlabel('percentage of trajectory points lost by user')
#plt.xlim(0,8000) # setting limits for counts / not including outliers
plt.show()

#%% Distributions top 2 ranks, 500m buffer
c_t2_b500_il =  get_information_loss(t_2193, cloaked_t2_b500, 'cloaking top2 b500m', False)
c_t2_b500_il
# histogram of trajectory points after masking
c_t2_b500_il['n_pts_amasking'].plot.hist(bins=24)
plt.title('Distribution of trajectory points lost after cloaking - cloaking based on top 2 ranks, buffer 500m')
plt.xlabel('Number of trajectory points by user')
#plt.xlim(0,8000) # setting limits for counts / not including outliers
plt.show()
#%% histogram of percentage of trajectory points lost
c_t2_b500_il['diff_per_pts_amasking'].plot.hist(bins=12)
plt.title('Distribution of percentage of trajectory points lost after cloaking - cloaking based on top 2 ranks, buffer 500m')
plt.xlabel('percentage of trajectory points lost by user')
#plt.xlim(0,8000) # setting limits for counts / not including outliers
plt.show()


#%% Distributions top 5 ranks, 200m buffer
c_t5_b200_il =  get_information_loss(t_2193, cloaked_t5_b200, 'cloaking top5 b200m', False)
c_t5_b200_il
#%histogram of trajectory points after masking
c_t5_b200_il['n_pts_amasking'].plot.hist(bins=24)
plt.title('Distribution of trajectory points lost after cloaking - cloaking based on top 5 ranks, buffer 200m')
plt.xlabel('Number of trajectory points by user')
#plt.xlim(0,8000) # setting limits for counts / not including outliers
plt.show()
#%% histogram of percentage of trajectory points lost
c_t5_b200_il['diff_per_pts_amasking'].plot.hist(bins=12)
plt.title('Distribution of percentage of trajectory points lost after cloaking - cloaking based on top 5 ranks, buffer 200m')
plt.xlabel('percentage of trajectory points lost by user')
#plt.xlim(0,8000) # setting limits for counts / not including outliers
plt.show()

#%% Distributions top 5 ranks, 500m buffer
c_t5_b500_il =  get_information_loss(t_2193, cloaked_t5_b500, 'cloaking top5 b500m', False)
c_t5_b500_il
#%histogram of trajectory points after masking
c_t5_b500_il['n_pts_amasking'].plot.hist(bins=24)
plt.title('Distribution of trajectory points lost after cloaking - cloaking based on top 5 ranks, buffer 500m')
plt.xlabel('Number of trajectory points by user')
#plt.xlim(0,8000) # setting limits for counts / not including outliers
plt.show()
#%% histogram of percentage of trajectory points lost
c_t5_b500_il['diff_per_pts_amasking'].plot.hist(bins=12)
plt.title('Distribution of percentage of trajectory points lost after cloaking - cloaking based on top 5 ranks, buffer 500m')
plt.xlabel('percentage of trajectory points lost by user')
#plt.xlim(0,8000) # setting limits for counts / not including outliers
plt.show()


#%% Distributions top 10 ranks, 200m buffer
c_t10_b200_il =  get_information_loss(t_2193, cloaked_t10_b200, 'cloaking top10 b200m', False)
c_t10_b200_il
#%histogram of trajectory points after masking
c_t10_b200_il['n_pts_amasking'].plot.hist(bins=24)
plt.title('Distribution of trajectory points lost after cloaking - cloaking based on top 10 ranks, buffer 200m')
plt.xlabel('Number of trajectory points by user')
#plt.xlim(0,8000) # setting limits for counts / not including outliers
plt.show()
#%% histogram of percentage of trajectory points lost
c_t10_b200_il['diff_per_pts_amasking'].plot.hist(bins=12)
plt.title('Distribution of percentage of trajectory points lost after cloaking - cloaking based on top 10 ranks, buffer 200m')
plt.xlabel('percentage of trajectory points lost by user')
#plt.xlim(0,8000) # setting limits for counts / not including outliers
plt.show()


#%% Distributions top 10 ranks, 500m buffer
c_t10_b500_il =  get_information_loss(t_2193, cloaked_t10_b500, 'cloaking top10 b500m', False)
c_t10_b500_il
#histogram of trajectory points after masking
c_t10_b500_il['n_pts_amasking'].plot.hist(bins=24)
plt.title('Distribution of trajectory points lost after cloaking - cloaking based on top 10 ranks, buffer 500m')
plt.xlabel('Number of trajectory points by user')
#plt.xlim(0,8000) # setting limits for counts / not including outliers
plt.show()
#%% histogram of percentage of trajectory points lost
c_t10_b500_il['diff_per_pts_amasking'].plot.hist(bins=12)
plt.title('Distribution of percentage of trajectory points lost after cloaking - cloaking based on top 10 ranks, buffer 500m')
plt.xlabel('percentage of trajectory points lost by user')
#plt.xlim(0,8000) # setting limits for counts / not including outliers
plt.show()