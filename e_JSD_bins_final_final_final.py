#%%
import pandas as pd
import geopandas as gpd
import numpy as np
from scipy.spatial import distance

#%% bins
#duration_bins = [0,180,300,600,900,1200,1500,1800,2400,3000,3600,7200,10800,14400,21600,28800,36000,43200,50400,57600,64800,72000,86400]
#LocNum_bins = [0,1,2,3,4,5,7,8,9,10,np.inf]
#irank_bins = [0,4,10,15,30,45,100,150,250,300,400,500,600,700,800,900,1000,1500,2000,2500,3000,3500,4000,4500,5000,5500,6000,np.inf]


################# DURATION #################
#%% look at data
# look at info exported here
# (1d) export to parquet in case this info is needed later
#    u = cloaked_traj.uid.unique()[0]
#    duration_mcp_df.to_parquet(f'{opath}duration/{u}_duration_c{ci}.parquet')
#    LocNum.to_parquet(f'{opath}LocNum/{u}_LocNum_c{ci}.parquet')
#    irank_after_newtop10.to_parquet(f'{opath}irank/{u}_irank_{ci}.parquet')
#u6_c2_duration = gpd.read_parquet('E:/data/output/Geolife/cloakedTrajectory/info_jsd_siglvl2_range(200,301)_95mcp/duration/6_duration_c2.parquet')
#u6_c2_duration

#%% get CORRECT COLUMNS 
#%% duration by date
# data before cloaking 
#clusters = gpd.read_parquet('E:/data/output/Geolife/rank_clustered_stppts.parquet')
#clusters.columns

#duration_date = clusters.groupby(['uid', 'date', 'cluster_id'])['duration_s'].sum().reset_index()
#print(duration_date.duration_s.min())
#print(duration_date.duration_s.median())
#print(duration_date.duration_s.max())
#print('over 24 hours?', duration_date.duration_s.max()/3600)

#%%
#duration_date.head() # input for bins
#q_distribution, base = np.histogram(duration_date['duration_s'].values, bins= duration_bins)
#print(f'distribution before cloaking: {q_distribution}')

#%% getting probability distributions --> UPDATE COLUMNS
#q_distribution, base = np.histogram(u6_c2_duration['sum_time_sec'].values, bins= duration_bins)
#p_distribution, base = np.histogram(u6_c2_duration['sum_time_aclkng_sec'].values, bins= duration_bins)

#print(f'distribution before cloaking: {q_distribution}')
#print(f'distribution after cloaking: {p_distribution}')

# normalise distribution - not properly normalised, adss to more than 1

#Q_norm = q_distribution / q_distribution.sum()
#print(f'normalised distribution before cloaking: {Q_norm}')
#P_norm = p_distribution / p_distribution.sum()
#print(f'normalised distribution before cloaking: {P_norm}')

# get JS divergence
# input not normalised, because JS function normalises before calcualting JS
#distance.jensenshannon(Q_norm, P_norm)** 2 # scipy JS distance is the squareoot of JS divergence, hence **2 to get JS Divergence
# 0.16389659003355966 same as if not normalised





################# LOCNUM #################
#%%
#clusters['date'] = clusters['start_time'].dt.date
#LocNum = clusters.groupby(['uid','date'])['cluster_id'].nunique().reset_index() # number of clusters by date
#LocNum
#%%
#duration_date.head() # input for bins
#q_distribution, base = np.histogram(LocNum['cluster_id'].values, bins= LocNum_bins)
#print(f'distribution before cloaking: {q_distribution}')




#%%
################# IRANK #################
# (1c) i-rank metric: top 10 locations for an indvidual (i-rank)
#irank_l = []
#grouped = clusters.groupby('uid')
#for u, u_df in grouped:
#    irank = u_df.groupby(['uid', 'cluster_id'])['stop_id'].nunique().reset_index().sort_values(by='stop_id', ascending=False).head(10)
#    irank_l.append(irank)
#irank = pd.concat(irank_l)
#irank.rename(columns={'stop_id': 'freq_stop'}, inplace=True)
#print(irank.freq_stop.min())
#print(irank.freq_stop.max())
#print(irank.freq_stop.median())

#irank
#%%
#q_distribution, base = np.histogram(irank['freq_stop'].values, bins= LocNum_bins)
#print(f'distribution before cloaking: {q_distribution}')

#%%
################# function to calculate JSD #################
#%% function to prep data to get jsd from cloaked_t
# all users, not just one
#cloaked_t = gpd.read_parquet('E:\data\output\Geolife\cloakedTrajectory\siglvl2_range(200,301)_95mcp\clkd_traj_siglvl2_range(200,301)_95mcp_2.parquet')
#cloaked_t.head()
#%% look at one user only
#cloaked_t_u = cloaked_t[cloaked_t['uid']==6] # user 6 has no clusters left after cloaking
#%% full cloaked trajectory... only interested in the remaining clustered stops...
# link of stop_id and cluster
# hence working with lists of stop_id
#l_stops_aclkng = cloaked_t_u['stop_id_clustered'].dropna().unique().tolist()
# why a list? work with df instead
#clusters_aclkng_u = cloaked_t_u.dropna(subset=['stop_id_clustered']) # trajectory points remining in clusters
#clusters_aclkng_u.head()



#%% stop_id clustered but not cluster id, need cluster_id
# get cluster_id
def get_cluster_id(df_raw, df_cloaked):
    stops_cluster = df_raw[['stop_id', 'cluster_id']].copy() # ideally not calculated everytime, should be an input
    df_cloaked = df_cloaked.merge(stops_cluster, on='stop_id')
    return(df_cloaked)
#%%
#id_clusters_aclkng_u = get_cluster_id(clusters, clusters_aclkng_u)
#id_clusters_aclkng_u.head()

#%% test functions
# WHAT IF clusters_aclkng_u IS EMPTY becuase all clusters are cloaked! --> all set to 0
#duration_date_u, LocNum_u, irank_u = get_metricsjsd(clusters_aclkng_u, 'cloaked')
#print(duration_date_u)
#print(LocNum_u)
#print(irank_u)

#%% function to get input for JSD
# raw: clustered stop_point: clusters = gpd.read_parquet('E:/data/output/Geolife/rank_clustered_stppts.parquet')
from typing import Literal

def get_metricsjsd(df, raworcloaked: Literal['raw', 'cloaked']):
    
    df['date'] = df['start_time'].dt.date


    duration_date = df.groupby(['uid', 'date', 'cluster_id'])['duration_s'].sum().reset_index()
    duration_date.rename(columns={'duration_s': f'duration_s_date_{raworcloaked}'}, inplace=True)


    LocNum = df.groupby(['uid','date'])['cluster_id'].nunique().reset_index() # number of clusters by date
    LocNum.rename(columns={'cluster_id': f'Loc_num_{raworcloaked}'}, inplace=True)


    irank_l = []
    grouped = df.groupby('uid')
    for u, u_df in grouped:
        irank = u_df.groupby(['uid', 'cluster_id'])['stop_id'].nunique().reset_index().sort_values(by='stop_id', ascending=False).head(10)
        irank_l.append(irank)

    # debugging
    #print('debugging')
    #print('irank', irank.shape)  # should not be empty   
    #print('irank_l', len(irank_l))  # list should have data to append

    irank = pd.concat(irank_l)
    irank.rename(columns={'stop_id': f'freq_stop_{raworcloaked}'}, inplace=True)

    return(duration_date, LocNum, irank)

#%%
def compare_metricsjsd(df_raw, df_cloaked, column_after):
    # look at the same user - df before: for all users, df after: only one user
    u = df_cloaked.uid.unique()[0] 
    df_raw_u = df_raw[df_raw['uid']== u]

    # merge df before and after cloaking
    if column_after.startswith('duration_s_date_'):    
        # duration: cluster_id AND Date
        metricjsd = df_raw_u.merge(df_cloaked, on = ['uid', 'cluster_id','date'], how='left')
    elif column_after.startswith('Loc_num_'):
        # LocNum: based on date (and user)
        metricjsd = df_raw_u.merge(df_cloaked, on = ['uid', 'date'], how='left')
    elif column_after.startswith('freq_stop_'):
        # irank: based on cluster_id
        metricjsd = df_raw_u.merge(df_cloaked, on = ['uid', 'cluster_id'], how='left')
    else:
        raise ValueError('column should be either of these: duration_s_date_, Loc_num_, freq_stop_')
    # replace nan with 0 for probability distributions
    metricjsd[column_after] = metricjsd[column_after].fillna(0) 

    return(metricjsd)


#%% make sure before/after are aligned
def get_jsd(df, column_before, column_after, metric_bins):
    q_distribution, base = np.histogram(df[column_before].values, bins= metric_bins)
    p_distribution, base = np.histogram(df[column_after].values, bins= metric_bins)

    #print(f'distribution before cloaking: {q_distribution}')
    #print(f'distribution after cloaking: {p_distribution}')

    Q_norm = q_distribution / q_distribution.sum()
    P_norm = p_distribution / p_distribution.sum()
    #print(f'normalised distribution before cloaking: {Q_norm}')
    #print(f'normalised distribution after cloaking: {P_norm}')

    # get JS divergence
    # input not normalised, because JS function normalises before calcualting JS
    jsd = distance.jensenshannon(Q_norm, P_norm)** 2 # scipy JS distance is the squareoot of JS divergence, hence **2 to get JS Divergence
    return(jsd)
