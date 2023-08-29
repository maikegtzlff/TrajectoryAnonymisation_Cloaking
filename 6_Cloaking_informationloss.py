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


#%% prep data for cloaking
t_2193_sig = t_2193.copy()
t_2193_sig['rank_5050'] = t_2193_sig['rank_5050_round_down']

#%% cloaking - all sampling intervals
cloaked_t2_b200 = get_cloaking(2, 200, t_2193_sig, 'all')
#%%
cloaked_t2_b500 = get_cloaking(2, 500, t_2193_sig, 'all')
cloaked_t5_b200 = get_cloaking(5, 200, t_2193_sig, 'all')
cloaked_t5_b500 = get_cloaking(5, 500, t_2193_sig, 'all')

# cloaking - sampling interval under 10 seconds 
t_2193_u10s = t_2193_sig.loc[t_2193_sig['traj_sampling_s'] < 10].copy()

cloaked_t2_b200_u10s = get_cloaking(2, 200, t_2193_u10s, 'u10s')
cloaked_t2_b500_u10s = get_cloaking(2, 500, t_2193_u10s, 'u10s')
cloaked_t5_b200_u10s = get_cloaking(5, 200, t_2193_u10s, 'u10s')
cloaked_t5_b500_u10s = get_cloaking(5, 500, t_2193_u10s, 'u10s')

# cloaking - sampling interval over 10 seconds 
t_2193_o10s = t_2193_sig.loc[t_2193_sig['traj_sampling_s'] >= 10].copy()

cloaked_t2_b200_o10s = get_cloaking(2, 200, t_2193_o10s, 'o10s')
cloaked_t2_b500_o10s = get_cloaking(2, 500, t_2193_o10s, 'o10s')
cloaked_t5_b200_o10s = get_cloaking(5, 200, t_2193_o10s, 'o10s')
cloaked_t5_b500_o10s = get_cloaking(5, 500, t_2193_o10s, 'o10s')

# cloaking - sampling interval under 60 seconds 
t_2193_u60s = t_2193_sig.loc[t_2193_sig['traj_sampling_s'] < 60].copy()

cloaked_t2_b200_u60s = get_cloaking(2, 200, t_2193_u60s, 'u60s')
cloaked_t2_b500_u60s = get_cloaking(2, 500, t_2193_u60s, 'u60s')
cloaked_t5_b200_u60s = get_cloaking(5, 200, t_2193_u60s, 'u60s')
cloaked_t5_b500_u60s = get_cloaking(5, 500, t_2193_u60s, 'u60s')

# cloaking - sampling interval over 60 seconds 
t_2193_o60s = t_2193_sig.loc[t_2193_sig['traj_sampling_s'] >= 60].copy()
cloaked_t2_b200_o60s = get_cloaking(2, 200, t_2193_o60s, 'o60s')
cloaked_t2_b500_o60s = get_cloaking(2, 500, t_2193_o60s, 'o60s')
cloaked_t5_b200_o60s = get_cloaking(5, 200, t_2193_o60s, 'o60s')
cloaked_t5_b500_o60s = get_cloaking(5, 500, t_2193_o60s, 'o60s')
cloaked_t5_b500_o60s


#%% information loss (% of number of trajectory points loss) and radius of gyration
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
    # get change in rg
    rg['rg_km_change'] = (rg['rg_km_raw'] - rg['rg_km_after']) *-1
    rg['rg_km_decrease'] = np.where(rg['rg_km_raw'] > rg['rg_km_after'], 'decrease', 'increase')



    # merge rg to il df
    il_rg = il.merge(rg, on='uid', how='left')
    il_rg['masking_method'] = m_gdf.masking_method.unique()[0]
    return(il_rg)

    # entropy

    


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



#%% relative entropy: kullack_leibler_divergence in skmob
# "to measure how far a probability distirbution 'p' deviates from a reference mobility distirbution 'Q' on the same probability space (discrete distributions)"


#%% function to compare trajectory length
def get_traj_length(tc_gdf, mgdf, traj_id_col='tid'):
    # turn masked gdf into trajectory collection
    m_tc = mpd.TrajectoryCollection(mgdf, traj_id_col = 'tid', t ='datetime_akl_tz_dt')

    # get trajectory length of masked trajectories
    m_tc_traj_gdf = m_tc.to_traj_gdf()
    m_tc_traj_gdf['length_km'] = m_tc_traj_gdf['length']/1000

    # combine df to compare trajectory length - by trajectory id
    m_tc_traj_gdf.drop(columns=['start_t', 'end_t', 'geometry', 'direction'], inplace=True)
    m_tc_traj_gdf.rename(columns={'length':'after_length', 'length_km':'after_length_km'}, errors='raise', inplace=True)

    tl = tc_gdf.merge(m_tc_traj_gdf, how='left', on= traj_id_col)

    # get sum of trajectory length by user
    tl[['date', 'uid']] = tl[traj_id_col].str.split('_', expand=True)
    tl_uid = tl.groupby(['uid'])['before_length_km','after_length_km'].sum().reset_index()
    tl_uid['change_length_km'] = (tl_uid['before_length_km'] - tl_uid['after_length_km'])*-1 # not for all users the same the same as sum of change!
    
    # add info on masking method to df 
    tl_uid['masking_method'] = mgdf.masking_method.unique()[0]
    print(tl_uid['masking_method'].unique()[0])
    print(tl_uid['change_length_km'].min()) 
    print(tl_uid['change_length_km'].median()) # - 47km per user
    print(tl_uid['change_length_km'].max()) # -7km: trajectory length decreases for every user
    print(tl_uid['change_length_km'].std())

    return(tl_uid)
#%%
# prepare raw trajectories
import movingpandas as mpd
tc = mpd.TrajectoryCollection(t_2193_sig, traj_id_col = 'tid', t ='datetime_akl_tz_dt')
traj_gdf = tc.to_traj_gdf()
traj_gdf.drop(columns=['start_t', 'end_t', 'geometry', 'direction'], inplace=True)
traj_gdf.rename(columns={'length':'before_length'}, errors='raise', inplace=True)
traj_gdf['before_length_km'] = traj_gdf['before_length']/1000


#%% get information loss, changes in rg and trajectory length
masked = [cloaked_t2_b200, cloaked_t2_b500, cloaked_t5_b200, cloaked_t5_b500,
            cloaked_t2_b200_u10s, cloaked_t2_b500_u10s, cloaked_t5_b200_u10s, cloaked_t5_b500_u10s,
            cloaked_t2_b200_o10s, cloaked_t2_b500_o10s, cloaked_t5_b200_o10s, cloaked_t5_b500_o10s,
            cloaked_t2_b200_u60s, cloaked_t2_b500_u60s, cloaked_t5_b200_u60s, cloaked_t5_b500_u60s,
            cloaked_t2_b200_o60s, cloaked_t2_b500_o60s, cloaked_t5_b200_o60s, cloaked_t5_b500_o60s]

il_l = []

for m in masked:
    # get information loss and change in radius of gyration
    il_m = get_informationloss(t_gdf, m) # df by uid, trajectory points before and ater masking, points lost, % of informatio loss, rg before and after, change in rg
    il_m.drop(columns=['masking_method'], inplace=True)

    # get change in trajectory length
    tl_m = get_traj_length(traj_gdf, m) # raw trajectories as movingpandas trajectory Collection

    # combine information loss and change in trajectory length to one df
    il = il_m.merge(tl_m, how='left', on='uid')

    # add to list
    il_l.append(il) 

il_l[0]

#%%
il_l_nna = []
for i in il_l:
    # drop nan after cloaking
    i_nna = i.dropna(subset=['n_after']).copy()

    # calculate % of trajectory length change
    i_nna['per_change_length_km'] = (100/i_nna['before_length_km']) * i_nna['change_length_km']

        # prep data for plotting
    i_nna[['MaskingMethod', 'SignificanceLevel', 'MaskingDistance', 'SampleInterval']] = i_nna['masking_method'].str.split('_', expand=True)
    i_nna['SignificanceLevel'] = i_nna['SignificanceLevel'].str[3:] # get number of significant locations

    # add to list
    il_l_nna.append(i_nna) 

il_l_nna[0]
#%% list to dataframe
il_df = pd.concat(il_l)
il_df

#%% look at users with NaN points after cloaking
il_nan = il_df[il_df['n_after'].isna()]
print(len(il_nan)) 
print(il_nan.uid.nunique()) # 94 users with nan after cloaking

#%% drop nan after cloaking
il_df_nnan = pd.concat(il_l_nna)
#il_df_nnan.to_csv('Output_280723/A_1_8_03_top100_ftdf_nf150kmh_cloaking_informationloss_uid.csv', index=False)
il_df_nnan.to_csv('A_1_8_03_top100_ftdf_nf150kmh_cloaking_informationloss_uid.csv', index=False)
il_df_nnan


#%%
print(il_df_nnan.before_length_km.min())
print(il_df_nnan.before_length_km.median())
print(il_df_nnan.before_length_km.max())

plt.figure(figsize=(12,6))
sp = sns.scatterplot(x=il_df_nnan.before_length_km, y=il_df_nnan.per_pts_lst, hue=il_df_nnan.masking_method, legend=False)
#plt.legend(title='legend title')
plt.title('information loss vs trajectory length')
plt.xlabel('trajectory length (km)')
plt.ylabel('information loss (%)')
plt.show(sp)

#%%
plt.figure(figsize=(12,6))
sp = sns.scatterplot(x=il_df_nnan.rg_km_raw, y=il_df_nnan.per_pts_lst, hue=il_df_nnan.masking_method, legend=False)
#plt.legend(title='legend title')
plt.title('information loss vs radius of gyration')
plt.xlabel('radius of gyration (km)')
plt.ylabel('information loss (%)')
plt.show(sp)

#%%
print(il_l[0].masking_method.unique()[0])
plt.figure(figsize=(12,6))
rg_plt = sns.scatterplot(x=il_l[0].rg_km_raw, y=il_l[0].per_pts_lst, hue=il_l[0].masking_method, legend=False)
#plt.legend(title='legend title')
plt.title('information loss vs radius of gyration')
plt.xlabel('radius of gyration (km)')
plt.ylabel('information loss (%)')

plt.show(rg_plt)


#%%

sns.regplot(x=il_l[0].rg_km_raw, y=il_l[0].per_pts_lst,
                scatter_kws = {"color": "black", "alpha": 0.5},
                line_kws = {"color": "red"})

plt.title('information loss vs radius of gyration')
plt.xlabel('radius of gyration (km)')
plt.ylabel('information loss (%)')


#%%
sns.catplot(data=il_df_nnan, x='per_pts_lst', y='masking_method')
#%%
sns.catplot(data=il_df_nnan, x='per_pts_lst', y='masking_method', kind='box')















#%% get min, max, median changes by masking method
desc_l = []

for i in range(len(il_l)):
    print(i)
    print(il_l[i].masking_method.unique()[0]) 
    
    # add to list
    desc_l.append(
        {
            # get masking method
            'masking_method' : il_l[i]['masking_method'].unique()[0],

            # get min, max, median, std information loss
            'il_per_min' : il_l[i]['per_pts_lst'].min(),
            'il_per_median' : il_l[i]['per_pts_lst'].median(),
            'il_per_max' : il_l[i]['per_pts_lst'].max(),
            'il_per_std' : il_l[i]['per_pts_lst'].std(),

            # get min, max, median, std change in radius of gyration
            'rg_chg_min' : il_l[i]['rg_km_change'].min(),
            'rg_chg_median' : il_l[i]['rg_km_change'].median(),
            'rg_chg_max' : il_l[i]['rg_km_change'].max(),
            'rg_chg_std' : il_l[i]['rg_km_change'].std(),

            # get min, max, median, std change in trajectory length
            'tl_chg_min' : il_l[i]['change_length_km'].min(),
            'tl_chg_median' : il_l[i]['change_length_km'].median(),
            'tl_chg_max' : il_l[i]['change_length_km'].max(),
            'tl_chg_std' : il_l[i]['change_length_km'].std()
        }
    )

desc_df = pd.DataFrame(desc_l)
desc_df

#%% look at masking methods with extreme increases in rg
desc_df.sort_values(by=['rg_chg_median'], ascending=False)

    
#%%
desc_df_csv = desc_df.copy()
desc_df_csv[['MaskingMethod', 'Number_of_sig_loc', 'Cloaking_dist_m', 'sampling_s']] = desc_df_csv['masking_method'].str.split('_', expand=True)
desc_df_csv['Number_of_sig_loc'] = desc_df_csv['Number_of_sig_loc'].str[3:]
desc_df_csv['Cloaking_dist_m'] = desc_df_csv['Cloaking_dist_m'].str[:-1]
desc_df_csv['sampling_s'] = np.where(desc_df_csv['sampling_s'] != 'all', desc_df_csv['sampling_s'].str[:-1],desc_df_csv['sampling_s'])
desc_df_csv['sampling_s'] = desc_df_csv['sampling_s'].str.replace('u','<')
desc_df_csv['sampling_s'] = desc_df_csv['sampling_s'].str.replace('o','>=')
desc_df_csv = desc_df_csv.round(2).copy()

desc_df_csv.to_csv('Output_280723/A_1_8_03_top100_ftdf_nf150kmh_cloaking_changes.csv', index=False)
desc_df_csv



#%% look at increases in rg
for i in range(len(il_l)):
    print(i)
    print(il_l[i].masking_method.unique()[0])
    print(round(il_l[i].rg_km_change.median(), 2))

#%%
# il_l[1]
# Cloaking_top2_500m_all
# median rg change = 0.4
rg_inc = il_l[1].loc[il_l[1]['rg_km_decrease'] == 'increase'].copy() # 61 user with increased rg
print(rg_inc.rg_km_change.min())
print(rg_inc.rg_km_change.median())  # 0.87 median increase
print(rg_inc.rg_km_change.max())
print(rg_inc.rg_km_change.std())
rg_inc.sort_values(by=['rg_km_change'], ascending=False)
# uid 395f27c5f3520fe7bac57d9bdeb34ae458550223
# pts before masking: 4977
# pts after masking: 138
# information loss: 97%
# change in trajectory length: -980km
# radius of gyration before masking: 5km
# radius of gyration after masking: 12km

#%% plt trajectory
import folium
# prep data for mapping
# look at one user only
u_c_t2_b500 = cloaked_t2_b500.loc[cloaked_t2_b500['uid'] == '395f27c5f3520fe7bac57d9bdeb34ae458550223'].copy()
u_t_2193 = t_2193_sig.loc[t_2193_sig['uid'] == '395f27c5f3520fe7bac57d9bdeb34ae458550223'].copy()
# remove timestamp data
u_c_t2_b500['datetime_akl_tz_str'] = u_c_t2_b500['datetime_akl_tz_dt'].astype(str).copy()         
u_c_t2_b500.drop(columns=['datetime_akl_tz_dt'], inplace=True)
u_t_2193['datetime_akl_tz_str'] = u_t_2193['datetime_akl_tz_dt'].astype(str).copy()         
u_t_2193.drop(columns=['datetime_akl_tz_dt'], inplace=True)

#%%
# set trajectory geometry to centroid of significant locations (5)
sig_loc_5 = u_t_2193.loc[u_t_2193['rank_5050_round_down'] <=5].copy()       
sig_loc_5.drop_duplicates(subset=['cluster_id'], inplace=True)

sig_loc_5_gdf = gpd.GeoDataFrame(
    sig_loc_5, geometry=gpd.points_from_xy(sig_loc_5.centroid_lng, sig_loc_5.centroid_lat))

# set crs
sig_loc_5_gdf_2193 = sig_loc_5_gdf.set_crs(4326, allow_override=True).to_crs(2193)
print(sig_loc_5_gdf_2193.crs)
print(sig_loc_5_gdf_2193.geometry)
sig_loc_5_gdf_2193.head(10)

#%% map trajectories of one user
# raw trajectory points
m = u_t_2193.explore(color='red')
# centroid of significant locations (5)
sig_loc_5_gdf_2193.explore(m=m, color='black')
# cloaked trajectories
print(u_c_t2_b500.crs)
print('number of tid', u_c_t2_b500.tid.nunique())
u_c_t2_b500.explore(m=m, column='tid')

# use folium to add layer control and change basemap
folium.LayerControl().add_to(m)  
folium.TileLayer('stamenterrain').add_to(m)

# show map
m 

#%% map of raw trajectory
m = u_t_2193.explore(column='tid')
folium.TileLayer('stamenterrain').add_to(m)
m

#%% calculate rg for user
rg_u = radius_of_gyration(u_t_2193)
rg_u.rename(columns={'radius_of_gyration':'radius_of_gyration_raw'}, inplace=True)
rg_u_c = radius_of_gyration(u_c_t2_b500)
rg_u_c.rename(columns={'radius_of_gyration':'radius_of_gyration_cloaked'}, inplace=True)

rg = rg_u.merge(rg_u_c, on='uid')
rg
#%% min, median, max, and standard deviation of rg for one user
rg_raw_all_u = il_l[0][['uid','rg_km_raw']].copy()
print(round(rg_raw_all_u['rg_km_raw'].min(), 2))
print(round(rg_raw_all_u['rg_km_raw'].median(), 2))
print(round(rg_raw_all_u['rg_km_raw'].max(), 2))
print(round(rg_raw_all_u['rg_km_raw'].std(), 2)) # 4.03km stdv

#%% heterogeneity of rg
# uncorrelated entropy: "the temporal uncorrelated entropy characterizes the heterogeneity of u's visitation patterns"
uncor_entropy_ur = skmob.measures.individual.uncorrelated_entropy(u_t_2193)
uncor_entropy_uc = skmob.measures.individual.uncorrelated_entropy(u_c_t2_b500)

uncor_entropy = uncor_entropy_ur.merge(uncor_entropy_uc, on='uid')
uncor_entropy # smaller after cloaking

# interpretation of entropy (Vanni and Lambert, 2021)
# lower entropy = higher predictability (time spent at sinificnat loctaions)
# high entropy = prediciting an individuals location is difficult

#%% median uncorrelated entropy and change in uncorrelated entropy
# before cloaking
uncor_entropy_rw = []
for i in t_2193_sig['uid'].unique():
    # subset trajectories by user
    print(i)
    u_uncor_entropy_rw = t_2193_sig.loc[t_2193_sig['uid'] == i].copy()
    uncor_entropy_ur = skmob.measures.individual.uncorrelated_entropy(u_uncor_entropy_rw)
    uncor_entropy_ur.rename(columns={'uncorrelated_entropy' : 'uncorrelated_entropy_raw'}, errors='raise', inplace=True)
    uncor_entropy_rw.append(uncor_entropy_ur)
# list to df
uncor_entropy_rw_df = pd.concat(uncor_entropy_rw) 
uncor_entropy_rw_df
#%% get median uncorrelated entropy
uncor_entropy_rw_df['masking_method'] = 'raw_trajectories'
uncor_entropy_rw_median = uncor_entropy_rw_df.groupby(['masking_method'])['uncorrelated_entropy_raw'].median().to_frame().reset_index()
uncor_entropy_rw_median.rename(columns={'uncorrelated_entropy_raw':'median_uncorrelated_entropy_raw'}, errors='raise', inplace=True)
uncor_entropy_rw_median

#%% after cloaking
masked = [cloaked_t2_b200, cloaked_t2_b500, cloaked_t5_b200, cloaked_t5_b500,
            cloaked_t2_b200_u10s, cloaked_t2_b500_u10s, cloaked_t5_b200_u10s, cloaked_t5_b500_u10s,
            cloaked_t2_b200_o10s, cloaked_t2_b500_o10s, cloaked_t5_b200_o10s, cloaked_t5_b500_o10s,
            cloaked_t2_b200_u60s, cloaked_t2_b500_u60s, cloaked_t5_b200_u60s, cloaked_t5_b500_u60s,
            cloaked_t2_b200_o60s, cloaked_t2_b500_o60s, cloaked_t5_b200_o60s, cloaked_t5_b500_o60s]

uncor_entropy_clkd = []

for m in masked:
    for i in m['uid'].unique():
        # subset trajectories by user
        #print(m['masking_method'].unique()[0])
        print(i)
        u_uncor_entropy_clkd = t_2193_sig.loc[t_2193_sig['uid'] == i].copy()
        uncor_entropy_uclkd = skmob.measures.individual.uncorrelated_entropy(u_uncor_entropy_clkd)
        uncor_entropy_uclkd.rename(columns={'uncorrelated_entropy' : 'uncorrelated_entropy_cloaked'}, errors='raise', inplace=True)
        uncor_entropy_uclkd['masking_method'] = m['masking_method'].unique()[0]
        uncor_entropy_clkd.append(uncor_entropy_uclkd)

uncor_entropy_clkd_df = pd.concat(uncor_entropy_clkd) 
uncor_entropy_clkd_df

#%%
uncor_entropy_clkd_median = uncor_entropy_clkd_df.groupby(['masking_method'])['uncorrelated_entropy_cloaked'].median().to_frame().reset_index()
uncor_entropy_clkd_median.rename(columns={'uncorrelated_entropy_cloaked':'median_uncorrelated_entropy_cloaked'}, errors='raise', inplace=True)
uncor_entropy_clkd_median

#%%
uncor_entropy_clkd_median['median_uncorrelated_entropy_raw'] = uncor_entropy_rw_median['median_uncorrelated_entropy_raw']
uncor_entropy_clkd_median.fillna(method='ffill', inplace=True)
uncor_entropy_clkd_median['change_uncorrelated_entropy'] = (uncor_entropy_clkd_median['median_uncorrelated_entropy_cloaked'] - uncor_entropy_clkd_median['median_uncorrelated_entropy_raw'])*-1
uncor_entropy_clkd_median.round(2)
#%%
uncor_entropy_clkd_median.round(2).to_csv('Output_280723/A_1_8_03_top100_ftdf_nf150kmh_cloaking_changes_uncrrltEntropy.csv', index=False)




#%%
skmob.measures.evaluation.kullback_leibler_divergence(u_t_2193, u_c_t2_b500)

#%%