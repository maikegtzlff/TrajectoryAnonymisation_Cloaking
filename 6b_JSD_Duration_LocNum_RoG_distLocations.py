#%% import packages and set working directory
import os
import numpy as np
import pandas as pd 
import geopandas as gpd
import shapely
import shapely.geometry

from datetime import date

import skmob
from skmob.measures.individual import radius_of_gyration


# set wd
#os.chdir('H:/DataProcessing/MovementAnonymisation/')
os.chdir('/Users/maikegatzlaff/Library/CloudStorage/OneDrive-TheUniversityofAuckland/DataProcessing/MovementAnonymisation/Cloaking_top100_alltime/')



#%%# load data
# cloaked trajectories
cloaked = pd.read_csv('Output_Cloaking_top100_alltime/anonymised/cloaked/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_Mar-15-2024.csv')  
cloaking_uo60s_df = pd.read_csv('Output_Cloaking_top100_alltime/anonymised/cloaked/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_si_uo60s.csv')  
cloaking_uo10s_df = pd.read_csv('Output_Cloaking_top100_alltime/anonymised/cloaked/A_1_8_03_top100_ftdf_150kmh_noisefiltered_cloaked_si_uo10s.csv')  
# raw ranked trajectories with some characteristics
# ('dataSample', 'method', 'u_radius_of_gyration_km','u_tpts', 'u_CenterOfMass', 'u_stationarity', 'u_regularity','u_median_traj_sampling_s', 'u_median_traj_length_km','traj_sampling_s', 'traj_length_km', 't_l_m')
t_2193_sig_desc = pd.read_csv('Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_significantLocations_incrawcharacteristics.csv')  
t_2193_sig_desc.method.unique()

#%% DURATION and LocNum
# Duration: "indicates the time spent at the same location by an individual"
# given: stop duration at each stop...
# needed: reoccurance of stops by individuals to get total time spent at location
# --> links to LocNum: "indicates the number of distinct locations visited by an individual." 

# stops detected with humobi

# humobi metrics
# number of distinct locations
# distinct_total = num_of_distinct_locations(df_sel_dbscan_time)
# visitation frequency
# vfreq = visitation_frequency(df_sel_dbscan_time)

t_2193_sig_desc.head() # raw df

#%%

#%% JS divergence
# https://stats.stackexchange.com/questions/483871/what-is-the-correct-way-to-implement-jensen-shannon-distance
# 23 jul 2021 by Shiva Parsa Rad
import scipy
from scipy.stats import entropy
from numpy.linalg import norm
import numpy as np

def JSD(P, Q):
    _P = P / norm(P, ord=1)
    _Q = Q / norm(Q, ord=1)
    _M = 0.5 * (_P + _Q)
    return 0.5 * (entropy(_P, _M) + entropy(_Q, _M))


#%%
def get_LocNum_jsd(raw_df, cloaked_df):
    # get number of distinct locations visited by an individual for raw trajectories
    # interetsed in distinct locations only --> drop noisy clusters and nans
    clusters_raw = raw_df.dropna(subset='cluster_id') 
    clusters_raw_nnc = clusters_raw.loc[clusters_raw['cluster'] != -1]
    
    # LocNum: count number of distinct locations by user
    LocNum_raw = clusters_raw_nnc.groupby(['uid'])['cluster_id'].nunique().to_frame().reset_index()
    LocNum_raw.rename(columns={'cluster_id': 'LocNum_raw'}, inplace=True)


    # get number of distinct locations visited by an individual for cloaked trajectories
    grouped_c = cloaked_df.groupby(['method']) 
    LocNum_list = []
    jsd_list = []
    for key, group in grouped_c:
        print(key) # method
        #print(group) # df of each method
        clusters_cloaked = group.dropna(subset='cluster_id') 
        clusters_cloaked_nnc = clusters_cloaked.loc[clusters_cloaked['cluster'] != -1]
        # LocNum: count number of distinct locations by user
        LocNum_cloaked = clusters_cloaked_nnc.groupby(['uid'])['cluster_id'].nunique().to_frame().reset_index()
        LocNum_cloaked.rename(columns={'cluster_id': 'LocNum_cloaked'}, inplace=True)

        # join cloaked data to raw data based on uid, keep all stops from raw data
        LocNum = LocNum_raw.merge(LocNum_cloaked, on='uid', how='left')
        LocNum['method'] = key
        print(len(LocNum_raw) == len(LocNum), 'expected True')
        # safe to list
        LocNum_list.append(LocNum)

        # get JSD
        jsd_LocNum = JSD(LocNum.LocNum_raw, LocNum.LocNum_cloaked)
        # save JSD
        jsd_duration_df = pd.DataFrame([[key, jsd_LocNum]],columns=['cloaking_method','JSD_LocNum'])
        jsd_list.append(jsd_duration_df)

    LocNum_df = pd.concat(LocNum_list)
    jsd_df = pd.concat(jsd_list)  
    return(LocNum_df, jsd_df)


#%%
LocNum_df, LocNum_jsd = get_LocNum_jsd(t_2193_sig_desc, cloaked)

print(LocNum_jsd)

#%% save to csv
from datetime import date

today=date.today()
LocNum_df.to_csv(f'Output_Cloaking_top100_alltime/metrics/DistLoc_byuid/A_1_8_03_top100_ftdf_150kmh_nf_distloc_LocNum_{today}.csv', index=False) 
LocNum_jsd.to_csv(f'Output_Cloaking_top100_alltime/metrics/DistLoc_byuid/A_1_8_03_top100_ftdf_150kmh_nf_distloc_LocNum_jsd_{today}.csv', index=False) 




#########
#%% look at cluster info of uncloaked trajectories
t_2193_sig_desc_clusters = t_2193_sig_desc.dropna(subset='cluster_id') # dropping trajectory points that are not in clusters
print(len(t_2193_sig_desc)-len(t_2193_sig_desc_clusters), 'points not assigned a cluster') # 2,020,128
t_2193_sig_desc_clusters.head()
#%%
t_2193_sig_desc_clusters_nn = t_2193_sig_desc_clusters.loc[t_2193_sig_desc_clusters['cluster'] != -1] # dropping noisy clusters as these are not distinct locations
print(len(t_2193_sig_desc_clusters)-len(t_2193_sig_desc_clusters_nn), 'points in noisy clusters') # 3,675
t_2193_sig_desc_clusters_nn.head()

#%% recalculate time spent at cluster
# t_2193_sig_desc_clusters_nn.stop_duration_s.isna() # False
# stop duration linked to stop id
print(t_2193_sig_desc_clusters_nn.stop_segment_id_x.nunique())
print(t_2193_sig_desc_clusters_nn.cluster_id.nunique())
len(t_2193_sig_desc_clusters_nn)

#%% drop duplicate stop_segments to calculate time spent at cluster
t_2193_sig_desc_clusters_nn_stopsegments = t_2193_sig_desc_clusters_nn.drop_duplicates(subset=['stop_segment_id_x']) 
print(t_2193_sig_desc_clusters_nn_stopsegments.stop_segment_id_x.nunique())
print(t_2193_sig_desc_clusters_nn_stopsegments.cluster_id.nunique())
len(t_2193_sig_desc_clusters_nn_stopsegments)

#%% calculate time spent at cluster
duration_cluster_raw = t_2193_sig_desc_clusters_nn_stopsegments.groupby(['cluster_id'])['stop_duration_s'].sum().reset_index()
duration_cluster_raw.rename(columns={'stop_duration_s': 'time_spent_raw'}, inplace=True)
duration_cluster_raw

#%%
duration_cluster_raw.isna().any()
#%% cluster id and time spent at cluster
duration_cluster_raw


#%% look at clusters remaining after cloaking
cloaked.head()

#%% get cluster_id after cloaking
cloaked_clusters = cloaked.groupby(['method', 'cluster_id', 'cluster'])['nzl'].count().to_frame().reset_index()
#%% remove noisy clusters
cloaked_clusters_nnc = cloaked_clusters.loc[cloaked_clusters['cluster'] != -1]
cloaked_clusters_nnc.drop(columns=['cluster', 'nzl'], inplace=True)
cloaked_clusters_nnc
#%% join info on remaining clusters to uncloaked clusters
grouped_c = cloaked_clusters_nnc.groupby(['method']) 
duration_list = []
jsd_duration_dict = {'cloaking_method':[], 'JSD_duration':[]}
for key, group in grouped_c:
    print(key) # method
    duration = duration_cluster_raw.merge(group, on='cluster_id', how='left')
    print(len(duration)==len(duration_cluster_raw), 'expected True')
    # NAN are cluster_ids not existent in cloaked df, as they have been obfuscated
    # set time spent at location to 0 if location has been cloaked
    duration['time_spent_cloaked'] = np.where(duration['method']==key, duration['time_spent_raw'], 0)
    duration['method'] = duration['method'].fillna(key)
    duration_list.append(duration) # safe to list

    # get JSD for duration
    jsd_duration = JSD(duration.time_spent_raw, duration.time_spent_cloaked)
    jsd_duration_dict['cloaking_method'].append(key)
    jsd_duration_dict['JSD_duration'].append(jsd_duration)

duration_df = pd.concat(duration_list)
jsd_duration_df = pd.DataFrame.from_dict(jsd_duration_dict)

#%%
duration_df
#%%
jsd_duration_df


#%%
today=date.today()
duration_df.to_csv(f'Output_Cloaking_top100_alltime/metrics/DistLoc_byuid/A_1_8_03_top100_ftdf_150kmh_nf_distloc_duration_{today}.csv', index=False) 
jsd_duration_df.to_csv(f'Output_Cloaking_top100_alltime/metrics/DistLoc_byuid/A_1_8_03_top100_ftdf_150kmh_nf_distloc_duration_jsd_{today}.csv', index=False) 



#############################################
#%% coombine JSD df
jsd_df = jsd_duration_df.merge(LocNum_jsd, on='cloaking_method')
jsd_df

#############################################
#%% radius of gyration
#%% get raw rog
t_2193_sig_desc_gdf = gpd.GeoDataFrame(
    t_2193_sig_desc, geometry=gpd.points_from_xy(t_2193_sig_desc.lng, t_2193_sig_desc.lat), crs='EPSG:4326'
)
t_2193_sig_desc_gdf['datetime_gmt_'] = pd.to_datetime(t_2193_sig_desc_gdf['unix_timestamp'], unit='s') 
t_2193_sig_desc_gdf['datetime_gmt_tz_'] = t_2193_sig_desc_gdf['datetime_gmt_'].dt.tz_localize('UTC')
t_2193_sig_desc_gdf['datetime'] = t_2193_sig_desc_gdf['datetime_gmt_tz_'].dt.tz_convert('Pacific/Auckland') # works, start and end time in local time

t_2193_sig_desc_tdf = skmob.TrajDataFrame(t_2193_sig_desc_gdf, latitude='lat', longitude = 'lng', datetime='datetime', user_id='uid', trajectory_id='tid', crs={'init':'epsg:4326'}) 

# get radius of gyration - skmob
from skmob.measures.individual import radius_of_gyration # computes radius of gyration for each user in km
rg_df_raw = radius_of_gyration(t_2193_sig_desc_tdf)
rg_df_raw.head()


#%% DESCRIPTIVE STATISTICS on cloaked  data
cloaked_4326 = gpd.GeoDataFrame(
    cloaked, geometry=gpd.points_from_xy(cloaked.lng, cloaked.lat), crs='EPSG:4326'
)
cloaked_4326['datetime_gmt_'] = pd.to_datetime(cloaked_4326['unix_timestamp'], unit='s') 
cloaked_4326['datetime_gmt_tz_'] = cloaked_4326['datetime_gmt_'].dt.tz_localize('UTC')
cloaked_4326['datetime'] = cloaked_4326['datetime_gmt_tz_'].dt.tz_convert('Pacific/Auckland') # works, start and end time in local time

#preprocessing: create trajectories (TrajDaTaFrame in skmob)
cloaked_tdf_4326 = skmob.TrajDataFrame(cloaked_4326, latitude='lat', longitude = 'lng', datetime='datetime', user_id='uid', trajectory_id='tid', crs={'init':'epsg:4326'}) 
type(cloaked_tdf_4326)

#%% get rog by cloaking method
grouped_c = cloaked_tdf_4326.groupby(['method'])
rg_cloaked_l = []
for key, group in grouped_c:
        print(key) # method
        rg_df_cloaked = radius_of_gyration(group)
        rg_df_cloaked.rename(columns={'radius_of_gyration': 'rg_cloaked'}, inplace=True)
        rg_df_cloaked['method'] = key
        #
        print('median rog: ', round(rg_df_cloaked.rg_cloaked.median(),2)) 
        print('min rog: ', round(rg_df_cloaked.rg_cloaked.min(),2)) 
        print('max rog: ', round(rg_df_cloaked.rg_cloaked.max(),2)) 
        print('stdv rog: ', round(rg_df_cloaked.rg_cloaked.std(),2)) 
        # safe to list
        rg_cloaked_l.append(rg_df_cloaked)
rg_cloaked = pd.concat(rg_cloaked_l)
rg_cloaked



#%% JOIN RAW AND CLOAKED ROG 
rg_df_raw.rename(columns={'radius_of_gyration': 'rg_raw'}, inplace=True)

rg = rg_cloaked.merge(rg_df_raw, on='uid')
print(len(rg_cloaked)==len(rg), 'expected true')
rg



#%%
grouped_rg = rg.groupby(['method'])
rg_dict = {'cloaking_method':[],'JSD_RoG':[]};
for key, group in grouped_rg:
      print(key)
      rg_jsd = JSD(group.rg_raw, group.rg_cloaked)
      print(rg_jsd)
      rg_dict['cloaking_method'].append(key)
      rg_dict['JSD_RoG'].append(rg_jsd)
jsd_rg = pd.DataFrame.from_dict(rg_dict)
jsd_rg

#%%
today=date.today()
rg.to_csv(f'Output_Cloaking_top100_alltime/metrics/DistLoc_byuid/A_1_8_03_top100_ftdf_150kmh_nf_distloc_rog_{today}.csv', index=False) 
jsd_rg.to_csv(f'Output_Cloaking_top100_alltime/metrics/DistLoc_byuid/A_1_8_03_top100_ftdf_150kmh_nf_distloc_rog_jsd_{today}.csv', index=False) 


#%% add rog to jsd df
jsd_df = jsd_df.merge(jsd_rg, on='cloaking_method')
jsd_df
#%%
jsd_df.to_csv(f'Output_Cloaking_top100_alltime/metrics/DistLoc_byuid/A_1_8_03_top100_ftdf_150kmh_nf_distloc_jsd_metrics{today}.csv', index=False) 



######################
#%%
#%% i-rank
# visiting frequency of top 10 locations sorting in descending order with respect to an indiviudal
# descending: from most visited to least visited

# only interested in one point representing the distinct location -> drop duplicates, noisy clusters and nans
t_2193_sig_desc_ndc = t_2193_sig_desc.drop_duplicates(subset=['cluster_id']) 
clusters_raw = t_2193_sig_desc_ndc.dropna(subset='cluster_id') 
clusters_raw_nnc = clusters_raw.loc[clusters_raw['cluster'] != -1]
#%%
clusters_raw_nnc_r = clusters_raw_nnc[['uid', 'cluster_id', 'n_visits', 'visit_rank']].copy()

#%% visiting frequency - n_visits
top10_by_uid = clusters_raw_nnc_r.loc[clusters_raw_nnc_r['visit_rank'] <= 10].copy()
top10_by_uid = top10_by_uid.sort_values(by=['uid','n_visits'], ascending=False)
top10_by_uid.rename(columns={'n_visits': 'n_visits_raw', 'visit_rank':'visit_rank_raw'}, inplace=True)

top10_by_uid
#%% visiting frequency after cloaking
# only interested in one point representing the distinct location -> drop duplicates, noisy clusters and nans
grouped_c = cloaked.groupby(['method'])
l_optionA = []
l_optionB = []
JSD_irank_A_dict = {'cloaking_method':[], 'JSD_irank_a':[]}
JSD_irank_B_dict = {'cloaking_method':[], 'JSD_irank_b':[]}


for key, group in grouped_c:
    cloaked_ndc = group.drop_duplicates(subset=['cluster_id']) 
    clusters_cloaked = cloaked_ndc.dropna(subset='cluster_id') 
    clusters_cloaked_nnc = clusters_cloaked.loc[clusters_cloaked['cluster'] != -1]

    clusters_cloaked_nnc_r = clusters_cloaked_nnc[['method', 'uid', 'cluster_id', 'n_visits', 'visit_rank']].copy()
    clusters_cloaked_nnc_r.rename(columns={'n_visits': 'n_visits_cloaked', 'visit_rank':'visit_rank_cloaked'}, inplace=True)

    # option A: the "same" top 10 locations
    sametop10 = top10_by_uid.merge(clusters_cloaked_nnc_r, on=['uid', 'cluster_id'], how = 'left')
    print(len(top10_by_uid)==len(sametop10), 'expected True')
    # fillna
    sametop10['method'] = sametop10['method'].fillna(key)
    sametop10['n_visits_cloaked'] = np.where(sametop10['n_visits_cloaked'].isna(), 0, sametop10['n_visits_raw'])
    l_optionA.append(sametop10)
    # get JSD
    JSD_irank_A = JSD(sametop10.n_visits_raw, sametop10.n_visits_cloaked)
    JSD_irank_A_dict['cloaking_method'].append(key)
    JSD_irank_A_dict['JSD_irank_a'].append(JSD_irank_A)

    # option B: new top 10 locations after cloaking, comparing visiting freuqency according to rank
    # get new top 10
    newtop10_by_uid = clusters_cloaked_nnc_r.copy()
    newtop10_by_uid['new_rank_visits'] = newtop10_by_uid.groupby('uid')['n_visits_cloaked'].rank(method="dense", ascending=False)
    newtop10_by_uid = newtop10_by_uid.loc[newtop10_by_uid['new_rank_visits'] <= 10].copy()
    newtop10_by_uid = newtop10_by_uid.sort_values(by=['uid','n_visits_cloaked'], ascending=False)

    grouped_uid = newtop10_by_uid.groupby(['uid'])
    for u, group_d in grouped_uid:
        print(u)
        top10_by_uid_key = top10_by_uid.loc[top10_by_uid['uid'] == u].copy()
        # add to old top 10 based on uid and rank
        rawclaoked_top10 = group_d.merge(top10_by_uid_key, left_on=['uid', 'new_rank_visits'], right_on=['uid', 'visit_rank_raw'], how='left')
        # comparing n_visits_raw to n_visits_cloaked
        l_optionB.append(rawclaoked_top10)
    optionB_df = pd.concat(l_optionB)
    # get JSD
    JSD_irank_B= JSD(optionB_df.n_visits_raw, optionB_df.n_visits_cloaked)
    JSD_irank_B_dict['cloaking_method'].append(key)
    JSD_irank_B_dict['JSD_irank_b'].append(JSD_irank_B)


JSD_irank_B_df = pd.DataFrame.from_dict(JSD_irank_B_dict)
 
optionA_df = pd.concat(l_optionA)
JSD_irank_A_df = pd.DataFrame.from_dict(JSD_irank_A_dict)

#%% join both iranks
JSD_irank_df = JSD_irank_A_df.merge(JSD_irank_B_df)
JSD_irank_df

#%%
jsd_df = jsd_df.merge(JSD_irank_df, on='cloaking_method')
jsd_df
#%%
jsd_df.to_csv(f'Output_Cloaking_top100_alltime/metrics/DistLoc_byuid/A_1_8_03_top100_ftdf_150kmh_nf_distloc_jsd_metrics{today}.csv', index=False) 



#%% G-rank
# visting frequency of top 100 locations sorting in descending order with respect to ALL individuals
# descending: from most visited to least visited

# find top 100 locations in data sample
all_top100_raw = clusters_raw_nnc_r.sort_values(by=['n_visits'], ascending=False).head(100)
all_top100_raw.reset_index(drop=True, inplace=True)
all_top100_raw.reset_index(drop=False, names=['loc_rank_all_users'],inplace=True)

all_top100_raw

#%% option a - same 100 locations, visitation frequency reduced to 0 for cloaked clusters
grouped_c = cloaked.groupby(['method'])
l_optionA_grank = []
JSD_grank_A_dict = {'cloaking_method':[], 'JSD_grank_a':[]}
for key, group in grouped_c:
    cloaked_ndc = group.drop_duplicates(subset=['cluster_id']) 
    clusters_cloaked = cloaked_ndc.dropna(subset='cluster_id') 
    clusters_cloaked_nnc = clusters_cloaked.loc[clusters_cloaked['cluster'] != -1]

    clusters_cloaked_nnc_r = clusters_cloaked_nnc[['method', 'uid', 'cluster_id', 'n_visits', 'visit_rank']].copy()
    clusters_cloaked_nnc_r.rename(columns={'n_visits': 'n_visits_cloaked', 'visit_rank':'visit_rank_cloaked'}, inplace=True)

    # find top 100 locations
    sametop100 = all_top100_raw.merge(clusters_cloaked_nnc_r, on=['uid', 'cluster_id'], how = 'left')
    print(len(all_top100_raw)==len(sametop100), 'expected True')
    # fillna
    sametop100['method'] = sametop100['method'].fillna(key)
    sametop100['n_visits_cloaked'] = np.where(sametop100['n_visits_cloaked'].isna(), 0, sametop100['n_visits'])
    l_optionA_grank.append(sametop100)
    # get JSD
    JSD_grank_A = JSD(sametop100.n_visits, sametop100.n_visits_cloaked)
    JSD_grank_A_dict['cloaking_method'].append(key)
    JSD_grank_A_dict['JSD_grank_a'].append(JSD_grank_A)


#%%
optionA_grank = pd.concat(l_optionA_grank)
JSD_grank_A_df = pd.DataFrame.from_dict(JSD_grank_A_dict)
JSD_grank_A_df

#%%
jsd_df = jsd_df.merge(JSD_grank_A_df, on='cloaking_method')
jsd_df
#%%
jsd_df.to_csv(f'Output_Cloaking_top100_alltime/metrics/DistLoc_byuid/A_1_8_03_top100_ftdf_150kmh_nf_distloc_jsd_metrics{today}.csv', index=False) 

#%% option b - top 100 locations
