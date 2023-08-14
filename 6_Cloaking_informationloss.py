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
os.chdir('H:/DataProcessing/MovementAnonymisation/')

#%%# load data
t = pd.read_csv('Output_280723/A_1_8_03_top100_ftdf_150kmh_noisefiltered_ranked_trajlength_samplingrate.csv')

# add datetime
t['datetime_akl_tz_dt'] = pd.to_datetime(t['datetime_akl_tz']) 
print('currently no timezone assigned? ', t['datetime_akl_tz_dt'].dt.tz)
t['datetime_akl_tz_dt'] = t['datetime_akl_tz_dt'].dt.tz_convert('Pacific/Auckland')
print('currently no timezone assigned? ', t['datetime_akl_tz_dt'].dt.tz)
print(t.dtypes)

t.head()

#%%
t_gdf = gpd.GeoDataFrame(
    t, geometry=gpd.points_from_xy(t.lng, t.lat))

# set crs
t_2193 = t_gdf.set_crs(4326, allow_override=True).to_crs(2193)
print(t_2193.crs)
print(t_2193.head())
t_2193.head(250).plot()
### functions ###
#%% define function to cloak gdf
def get_cloaking(top_rank, buffer_dist, t_gdf, samplinginterval):
    '''
    identifies trajectory points within sensitive buffers and removes these from the trajctory gdf
    top_rank = number of top ranks
    c_gdf = gdf of centroids to be buffers
    buffer_dist = buffer distance (in unit of crs, m)
    t_gdf = gdf of all trajectories in sample 
    '''

    # get centroids
    # look at cluster centroids to create gfd of potentially sensitive locations
    c = t_gdf[t_gdf['centroid'].notnull()].copy() # clustered trajectories
    # set geometry column to centroids, ensure crs is correct
    c['centroid_geometry'] = [shapely.geometry.Point(xy) for xy in zip(c.centroid_lng, c.centroid_lat)] 
    c = c.set_geometry('centroid_geometry')
    print('crs after setting geometry to centroids: ', c.crs)
    c_2193 = c.set_crs(4326, allow_override=True).to_crs(2193)
    print('crs after setting the crs', c_2193.crs)
    # clean up centroid gdf: one point representing the centroid of a cluster - not multiple
    centroids_gdf = c_2193.drop_duplicates(subset=['cluster_id']) # cluster_id is unique for each user (cluster + uid)
    
    # subset centroid data by rank
    top_c = centroids_gdf.loc[centroids_gdf['rank_5050'] <= top_rank].copy()
    print(top_c.crs)
    print('ranks included: ', top_c.rank_5050.unique())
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
            # inner join: keep geometry of left df
            intersect = t_u.sjoin(b_u, how="inner") # inner join: Note the lack of NaNs; dropped anything that didn't intersect
            print('Number of points after intersect ', intersect.shape[0])
            # remove NaN rows
            #intersect.dropna(subset=['cluster_id_left'], inplace=True)
            #print('Number of points after removing NaN ', intersect.shape[0])

            # check for duplicate points
            intersect_u = intersect.drop_duplicates(subset=['point_id'])
            print('number of duplicate points removed: ', len(intersect) - len(intersect_u)) 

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

    tpip_cloaked['masking_method'] = 'Cloaking_top' + str(top_rank) + '_' + str(buffer_dist) +'m' + '_'+ str(samplinginterval)


    return(tpip_cloaked)


#%%
t_2193_sig = t_2193.copy()
t_2193_sig['rank_5050'] = t_2193_sig['rank_5050_round_down']
#%%
cloaked_t2_b200 = get_cloaking(2, 200, t_2193_sig, 'all')
cloaked_t2_b500 = get_cloaking(2, 500, t_2193_sig, 'all')
cloaked_t5_b200 = get_cloaking(5, 200, t_2193_sig, 'all')
cloaked_t5_b500 = get_cloaking(5, 500, t_2193_sig, 'all')

#%% sampling interval under 10 seconds 
t_2193_u10s = t_2193_sig.loc[t_2193_sig['traj_sampling_s'] < 10]

cloaked_t2_b200_u10s = get_cloaking(2, 200, t_2193_u10s, 'u10s')
cloaked_t2_b500_u10s = get_cloaking(2, 500, t_2193_u10s, 'u10s')
cloaked_t5_b200_u10s = get_cloaking(5, 200, t_2193_u10s, 'u10s')
cloaked_t5_b500_u10s = get_cloaking(5, 500, t_2193_u10s, 'u10s')
cloaked_t5_b500_u10s

#%% sampling interval over 10 seconds 
t_2193_o10s = t_2193_sig.loc[t_2193_sig['traj_sampling_s'] >= 10]

cloaked_t2_b200_o10s = get_cloaking(2, 200, t_2193_o10s, 'o10s')
cloaked_t2_b500_o10s = get_cloaking(2, 500, t_2193_o10s, 'o10s')
cloaked_t5_b200_o10s = get_cloaking(5, 200, t_2193_o10s, 'o10s')
cloaked_t5_b500_o10s = get_cloaking(5, 500, t_2193_o10s, 'o10s')
cloaked_t5_b500_o10s

#%% sampling interval under 60 seconds 
t_2193_u60s = t_2193_sig.loc[t_2193_sig['traj_sampling_s'] < 60]

cloaked_t2_b200_u60s = get_cloaking(2, 200, t_2193_u60s, 'u60s')
cloaked_t2_b500_u60s = get_cloaking(2, 500, t_2193_u60s, 'u60s')
cloaked_t5_b200_u60s = get_cloaking(5, 200, t_2193_u60s, 'u60s')
cloaked_t5_b500_u60s = get_cloaking(5, 500, t_2193_u60s, 'u60s')
# sampling interval over 60 seconds 
t_2193_o60s = t_2193_sig.loc[t_2193_sig['traj_sampling_s'] >= 60]
cloaked_t2_b200_o60s = get_cloaking(2, 200, t_2193_o60s, 'o60s')
cloaked_t2_b500_o60s = get_cloaking(2, 500, t_2193_o60s, 'o60s')
cloaked_t5_b200_o60s = get_cloaking(5, 200, t_2193_o60s, 'o60s')
cloaked_t5_b500_o60s = get_cloaking(5, 500, t_2193_o60s, 'o60s')
cloaked_t5_b500_o60s

#%% get information loss

masked = [cloaked_t2_b200, cloaked_t2_b500, cloaked_t5_b200, cloaked_t5_b500,
            cloaked_t2_b200_u10s, cloaked_t2_b500_u10s, cloaked_t5_b200_u10s, cloaked_t5_b500_u10s,
            cloaked_t2_b200_o10s, cloaked_t2_b500_o10s, cloaked_t5_b200_o10s, cloaked_t5_b500_o10s,
            cloaked_t2_b200_u60s, cloaked_t2_b500_u60s, cloaked_t5_b200_u60s, cloaked_t5_b500_u60s,
            cloaked_t2_b200_o60s, cloaked_t2_b500_o60s, cloaked_t5_b200_o60s, cloaked_t5_b500_o60s]

il_l = []

for i in masked:
    il_m = get_informationloss(t_gdf, i)
    il_l.append(il_m) 

il_l[0]

#%% look at users with increasing rg
c_t2_b200_i_rg = il_l[0].loc[il_l[0]['rg_km_decrease'] == 'increase'].copy()
c_t2_b200_i_rg # 62/100 users have an increase in rg
#%%
c_t2_b200_i_rg.per_pts_lst.median() # 33% information loss (median)

#%%
c_t2_b200_d_rg = il_l[0].loc[il_l[0]['rg_km_decrease'] == 'decrease'].copy()
c_t2_b200_d_rg.per_pts_lst.median() # 27% information loss (median)
#%%
rg_l = []

for i in range(len(il_l)):
    print(i)
    m_method = il_l[i].masking_method.unique()[0] # masking method
    rg_change_median = il_l[i].rg_km_change.median() # median change in radius of gyration

    rg_l.append((m_method, rg_change_median )) # save tid and trajectory length to list
    
# list to df
rg_df = pd.DataFrame(rg_l, columns=['masking_method', 'rg_change_median'])
rg_df

#%%
rg_df.to_csv('Output_280723/A_1_8_03_top100_ftdf_nf150kmh_cloaking_rg_medianchange.csv', index=False)

#%% information loss: number of trajectory points loss
def get_informationloss(t_gdf, m_gdf):
    # information loss: % of raw points lost
    # count number of trajectory points by user
    t_pts_u = t_gdf.groupby(['uid'])['nzl'].count().to_frame().reset_index()
    t_pts_u.rename(columns={'nzl':'n_raw'}, inplace=True)
    # count number of trajectory points by user after cloaking
    mt_pts_u = m_gdf.groupby(['uid'])['nzl'].count().to_frame().reset_index()
    mt_pts_u.rename(columns={'nzl':'n_after'}, inplace=True)
    # join to calculate information loss
    il = t_pts_u.merge(mt_pts_u, on='uid', how='left')
    il['pts_lst'] = il['n_raw'] - il['n_after']
    il['per_pts_lst'] = 100/il['n_raw'] * (il['n_raw'] - il['n_after'])

    # radius of gyration
    # rg of raw trajectory
    t_rg = skmob.measures.individual.radius_of_gyration(t_gdf)
    t_rg.rename(columns={'radius_of_gyration':'rg_km_raw'}, inplace=True)
    # rg of masked trajectory
    ct_rg = skmob.measures.individual.radius_of_gyration(m_gdf)
    ct_rg.rename(columns={'radius_of_gyration':'rg_km_after'}, inplace=True)
    # join to compare rg
    rg = t_rg.merge(ct_rg, on='uid', how='left')
    rg['rg_km_dif'] = rg['rg_km_raw'] - rg['rg_km_after'] 
    # get change
    rg['rg_km_change'] = rg['rg_km_dif'] *-1
    rg['rg_km_decrease'] = np.where(rg['rg_km_raw'] > rg['rg_km_after'], 'decrease', 'increase')



    # merge rg to il df
    il_rg = il.merge(rg, on='uid', how='left')
    il_rg['masking_method'] = m_gdf.masking_method.unique()[0]
    return(il_rg)

    # entropy

    # trajectory length


#%%
t_il = get_informationloss(t_2193_sig, cloaked_t2_b200)
print('information loss, min, median, max, std')
print(t_il['per_pts_lst'].min())
print(t_il['per_pts_lst'].median())
print(t_il['per_pts_lst'].max())
print(t_il['per_pts_lst'].std())

print('difference in radius if gyration, min, median, max, std')
print(t_il['rg_km_dif'].min())
print(t_il['rg_km_dif'].median())
print(t_il['rg_km_dif'].max())
print(t_il['rg_km_dif'].std())

t_il





#%% relative entropy: kullack_leibler_divergence in skmob
# "to measure how far a probability distirbution 'p' deviates from a reference mobility distirbution 'Q' on the same probability space (discrete distributions)"


#%%
t_tid = t_2193_sig.drop_duplicates(subset='tid') # one trajectory length per tid
t_l = t_2193_sig.groupby(['uid'])['traj_length_km'].sum().to_frame().reset_index()
t_l


#%%
# creating trajectory collection in mpd to calculate trajectory length
import movingpandas as mpd
tc = mpd.TrajectoryCollection(t_2193_sig, traj_id_col = 'tid', t ='datetime_akl_tz_dt')
t_tc = tc.get_trajectory('20200302_05001957978e7d64c4c542c191feb5e9d5365a13')
t_tc.crs

#%%
m_tc = mpd.TrajectoryCollection(cloaked_t2_b200, traj_id_col = 'tid', t ='datetime_akl_tz_dt')
m_tc
#%%
t_c_tc = m_tc.get_trajectory('20200302_05001957978e7d64c4c542c191feb5e9d5365a13')
print(t_c_tc.crs)
t_c_tc


#%%
traj_gdf = m_tc.to_traj_gdf()
traj_gdf.head() # column for length per tid
#%% search for "lost" tid
tid_l_ = traj_gdf['traj_id'].values.tolist()

cloaked_t2_b200['tid_isin_list'] = cloaked_t2_b200['tid'].isin(tid_l_)
print(cloaked_t2_b200['tid_isin_list'].unique()) # True and False, not all tid are in trajcollection

cloaked_t2_b200_notisin = cloaked_t2_b200.loc[cloaked_t2_b200['tid_isin_list'] == False].copy()
cloaked_t2_b200_notisin

#%% define function to get descriptive statitics
def get_length(df, trajcollection):
    # some descriptive statistics for data sample by trajectory
    t_l = [] # empty list

    n = 0

    for tid in df.tid.unique():
        n=n+1
        print(n)
        print(tid)

        # get trajectory
        t = trajcollection.get_trajectory(tid)
        print(t)
        print(t.crs) # EPSG:2193
        # get trajectory length in m
        l_m = t.get_length()
        print(l_m)
      
        t_l.append((tid, l_m )) # save tid and trajectory length to list
    
    # list to df
    t_df = pd.DataFrame(t_l, columns=['tid', 'traj_length_m'])
    
    # convert m to km
    t_df['traj_length_km'] = t_df['traj_length_m'] / 1000
    t_df.head()
    
    return(t_df)
#%%
rt_l = get_length(t, tc)
print(rt_l.traj_length_km.min())
print(rt_l.traj_length_km.median())
print(rt_l.traj_length_km.max())
print(rt_l.traj_length_km.std())
rt_l

#%%
mt_l = get_length(cloaked_t2_b200, m_tc)
print(mt_l.traj_length_km.min())
print(mt_l.traj_length_km.median())
print(mt_l.traj_length_km.max())
print(mt_l.traj_length_km.std())
mt_l

#%%
# look at 43 tid in cloaked_t2_b200
print(cloaked_t2_b200.tid.nunique()) # 647
m_tc # 644

# 3 tid more than trajectories


#%%


