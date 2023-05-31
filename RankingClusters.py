# %% load libraries and set wd
import skmob

import pandas as pd
import geopandas as gpd
import matplotlib as plt
import numpy as np

import os

# set working directory
os.chdir('H:/DataProcessing/MovementAnonymisation/')
#os.chdir('C:/Users/Anaconda/OneDrive - The University of Auckland/DataProcessing/CopyOfHDrive_280423/')

os.getcwd()

#%%
trajectory_clusters_raw = trajectory_clusters
#%% load data
trajectory_clusters = pd.read_csv('Output/Clustering/A_20_28_04_descriptivestatistics_binstimedifference_top250_ftdf_150kmh_stops_clusters.csv')
trajectory_clusters['datetime_nz_dt_dt'] = pd.to_datetime(trajectory_clusters['datetime_nz_dt'])
trajectory_clusters['leaving_datetime_dt'] = pd.to_datetime(trajectory_clusters['leaving_datetime'])


print(trajectory_clusters.dtypes)
trajectory_clusters.head() # datetime_nz_dt_dt and leaving_datetime_dt


#%%
#trajectory_clusters['uid'].nunique() # 1,496 users
#user = trajectory_clusters['uid'].value_counts().idxmax() # user with thr most stops
#trajectory_clusters_i = trajectory_clusters.loc[trajectory_clusters.uid == user] # subset dataframe for unique user id
#trajectory_clusters_i
#df = trajectory_clusters_i

#%% ranking significance
#%% combined ranking: 50/50 based on time spent at location and frequency of visits

def get_ranking(df):
    """
    Ranks clusters by significane based on:
    * 50% frequency of stops, 50% time spent at location 
    * the four highest ranking day time locations and the highest ranking night time location (as a proxy for home locations)
    """

    # prep data
    # classify data point as day or night
    df['hour'] = df['datetime_nz_dt_dt'].dt.hour
    df['day_night'] = np.where((df['hour'] >= 5) & (df['hour'] < 23), 'day', 'night')

    # get cluster labels
    df[['cluster', 'uid_drop']] = df['cluster_id'].str.split('_', expand=True) # split cluster id
    df = df.drop(columns=['uid_drop'])
    df['cluster'] = pd.to_numeric(df['cluster'])

    # remove noisy clusters
    noise_label = df['cluster'].min() # get noise cluster (either -1 or -1.0)
    df_n = df[df.cluster != noise_label] 

    print('added date/night info to df and removed noise')

    # check if data frame is empty after removing noise clusters
    if not df_n.empty:
        print('ranking by frequency')

        # RANKING BY FREQUENCY
        # get number of points by cluster
        df_count = df_n.groupby(['cluster_id', 'day_night']).count()
        df_count_id = df_count.reset_index() # to get cluster_id and day_night columns  
        df_count_i = df_count_id[['cluster_id', 'day_night', 'uid']].copy() # only keep columns of interest
        df_count_i = df_count_i.rename(columns={'uid': 'n_pntsclstr'}) # rename to meaningful column name
        print('got number of points by cluster')


        # largest day and night time clusters
        df_count_i_id = df_count_i.set_index('cluster_id')
        df_count_dn = df_count_i_id.groupby(by='day_night')['n_pntsclstr'].nlargest(4) # returns 4 highest day and night time clusters
        df_count_dn_id = df_count_dn.reset_index() # reset index to get cluster_id and day_night columns
        df_count_dn_id = df_count_dn_id.rename(columns={"day_night": "cluster_day_night_count"})
        print('got largest day/night cluster')


        # get rank
        df_count_dn_rank = df_count_dn_id.reset_index(names=['rank_points']) # reset index to get index as rank
        df_count_dn_rank['rank_points'] = df_count_dn_rank['rank_points'] + 1
        print('got rank by points')


        # only interested in the highest ranking night cluster
        df_count_dn_top5 = df_count_dn_rank.iloc[0:5] # highest ranked nighttime cluster will always be at index 4 (0-3 for day time clusters, night time clusters begin at index 4)
        print('got top 5 ranks by points')


        # check for data points that have been assigned two different ranks and only keep the highest rank
        df_count_dn_top5_duplicates = df_count_dn_top5
        # find duplicate cluster_id's
        df_count_dn_top5_duplicates['rank_mulitple'] = df_count_dn_top5_duplicates.cluster_id.duplicated() # clusters are sorted by rank, and we want to keep the highest rank. therefore the lower rank should be classed as duplicate. If we were interested in all occurances of the duplicate cluster_id we could set the parameter to keep=False
        df_count_dn_top5_duplicates_id = df_count_dn_top5_duplicates.loc[df_count_dn_top5_duplicates['rank_mulitple'] == True, 'cluster_id']
        night_list = df_count_dn_top5_duplicates_id.values.tolist()
        df_count_dn_top5_duplicates["night_points"] = np.where(df_count_dn_top5_duplicates['cluster_id'].isin(night_list), "highest night rank", "other")
        # update cluster_day_night column to day & night for home location?
        # drop the lower rank
        df_count_dn_top5_tidy = df_count_dn_top5_duplicates.loc[df_count_dn_top5_duplicates['rank_mulitple'] == False ]
        df_count_dn_top5_tidy = df_count_dn_top5_tidy.drop(columns=['rank_mulitple']) 
        print('removed duplicate clusters')

        # re-rank
        df_count_dn_top5_tidy_o = df_count_dn_top5_tidy.reset_index(drop=True) # reset index to get order
        df_count_dn_top5_tidy_r = df_count_dn_top5_tidy_o.reset_index(names=['rerank_points']) # reset index to get index as rank
        df_count_dn_top5_tidy_r['rerank_points'] = df_count_dn_top5_tidy_r['rerank_points'] + 1 # because index starts at 0
        print('reranked')


        # add top 5 information to trajectory df
        df_top5_count = df_n.merge(df_count_dn_top5_tidy_r, on='cluster_id', how='left') # merge to input data with no noise
        print('added frequency rank info to df')

        # RANKING BY TIME SPENT AT LOCATION
        print('ranking by time spent at location')
        # get time spent at cluster
        # calculate stop duration
        df_top5_count['stop_duration'] = (df_top5_count['leaving_datetime_dt']-df_top5_count['datetime_nz_dt_dt'])
        # stop during day or night time: 'day_night' columns
        print('calculated stop duration')

        # get total time spent at cluster
        # TypeError: datetime64 type does not support sum operations
        # drop datetime columns - get dropped automatically
        # df_top5_count_ndt = df_top5_count.drop(columns=['datetime_nz_dt_dt', 'leaving_datetime_dt'])

        # turn stop_duration into seconds and integer
        df_top5_count['stop_duration_s'] = df_top5_count['stop_duration'].astype('timedelta64[s]').astype(np.int32)
        print('calculated stop duration in seconds')


        df_top5_count_s = df_top5_count.groupby(['cluster_id', 'day_night']).sum() # drops all datetime and timedelta columns
        df_top5_count_s_id = df_top5_count_s.reset_index() # reset index to get cluster_id and day_night as columns
        print('got total time spent at cluster')

        # largest day and night time clusters
        df_top5_count_s_cid = df_top5_count_s_id.set_index('cluster_id')
        df_time_r = df_top5_count_s_cid.groupby('day_night')['stop_duration_s'].nlargest(4) # returns 4 highest day and night time clusters
        df_time_r_id = df_time_r.reset_index() # reset index to get cluster_id and day_night columns
        df_time_r_id = df_time_r_id.rename(columns={"day_night": "cluster_day_night_time"})
        # only intersted in the highest ranking night time cluster as a proxy for home location
        # keeping the top 4 day time clusters, and the highest ranking night time location
        df_time_top5_dn = df_time_r_id.iloc[0:5] # highest ranked nighttime cluster will always be at index 4 (0-3 for day time clusters, night time clusters begin at index 4)

   
        #ranking
        #df_top5 = df_time_top5.nlargest(5, 'stop_duration_s', keep = 'all') # returns 5 highest day and night time clusters
        df_time_top5_dn = df_time_top5_dn.sort_values('stop_duration_s', ascending=False)
        df_time_top5_dn_o = df_time_top5_dn.reset_index(drop=True) # reset index to get order
        df_time_top5_dn_r = df_time_top5_dn_o.reset_index(names=['rank_time']) # reset index to get index as rank   
        df_time_top5_dn_r['rank_time'] = df_time_top5_dn_r['rank_time'] + 1 # because index starts at 0
        df_time_top5_dn_r = df_time_top5_dn_r.rename(columns={"stop_duration_s": "stop_duration_s_cluster_time_rank"}) # longest stop duration in cluster, used for ranking
        print('got top 5 clusters by time spent at location')

        # check for data points that have been assigned two different ranks and only keep the highest rank
        # find duplicate cluster_id's
        df_time_top5_dn_r['rank_mulitple'] = df_time_top5_dn_r.cluster_id.duplicated() # clusters are sorted by rank, and we want to keep the highest rank. therefore the lower rank should be classed as duplicate. If we were interested in all occurances of the duplicate cluster_id we could set the parameter to keep=False
        # keep night information as a proxy for home location
        df_time_top5_dn_r_d = df_time_top5_dn_r.loc[df_time_top5_dn_r['rank_mulitple'] == True, 'cluster_id']
        home_list = df_time_top5_dn_r_d.values.tolist()
        df_time_top5_dn_r["night_time"] = np.where(df_time_top5_dn_r['cluster_id'].isin(home_list), 'highest night rank', 'other')
        # update cluster_day_night column to day & night for home location?
        # drop duplicates
        df_time_dn_top5_tidy = df_time_top5_dn_r.loc[df_time_top5_dn_r['rank_mulitple'] == False ]
        df_time_dn_top5_tidy = df_time_dn_top5_tidy.drop(columns=['rank_mulitple'])     
        print('removed duplicate clusters')

        # re-rank
        df_time_dn_top5_tidy_o = df_time_dn_top5_tidy.reset_index(drop=True) # reset index to get order
        df_time_dn_top5_tidy_r = df_time_dn_top5_tidy_o.reset_index(names=['rerank_time']) # reset index to get index as rank
        df_time_dn_top5_tidy_r['rerank_time'] = df_time_dn_top5_tidy_r['rerank_time'] + 1 # because index starts at 0
        print('reranked')

        # add top 5 information to trajectory df
        df_top5_combined = df_top5_count.merge(df_time_dn_top5_tidy_r, on='cluster_id', how='left')
        print('added ranks by time spent at location to df')


        # COMBINED RANKING: weight 50/50 to get ranking
        print('combining ranks')
        df_top5_r0 = df_top5_combined
        df_top5_r0[['rerank_points', 'rerank_time']] = df_top5_r0[['rank_points', 'rank_time']].fillna(0) # setting nan to 0 for ranking
        # ranking value = 0.5 * number of points in cluster + 0.5 * time spent at cluster 
        df_top5_r5050 = df_top5_r0
        df_top5_r5050['rank_5050'] = 0.5*df_top5_r0['rerank_points'] + 0.5*df_top5_r0['rerank_time'] 

        # differenting between rank 0 and unranked data points (999)
        df_top5_r5050['rank_5050'] = np.where((df_top5_r5050['rerank_points'] == 0) & (df_top5_r5050['rerank_time'] == 0), 999, df_top5_r5050['rank_5050'] )
        print('combined ranks: ', df_top5_r5050.rank_5050.unique()) # 999 when both reranks are 0, nan when both reranks are nan
  
        return(df_top5_r5050)

    else:
        print('only noisy clusters')





#%%
#%% get ranking by uid
trajectory_clusters.columns.values # for empty df

 #%% split df by uid
r_trajectory_clusters = pd.DataFrame(columns = ['nzl', 'uid', 'lat', 'lng', 'unix_timestamp', 'geom', 'datetime',
       'datetime_nz_dt', 'n', 'min_time_diff_s_id', 'max_time_diff_s_id',
       'std_time_diff_s_id', 'mean_time_diff_s_id',
       'median_time_diff_s_id', 'bin_median_time_diff_s_id', 'geometry',
       'date', 'tid', 'leaving_datetime', 'cluster', 'cluster_id',
       'centroid', 'centroid_lng', 'centroid_lat', 'datetime_nz_dt_dt',
       'leaving_datetime_dt']) # empty df

for i in trajectory_clusters.uid.unique():
    print('user id:', i)
    trajectory_clusters_s = trajectory_clusters.loc[trajectory_clusters.uid == i] # subset dataframe for unique user id
    #print(trajectory_clusters_s)

    # get clusters
    ranked_clusters = get_ranking(trajectory_clusters_s) 
    #print(ranked_custers)
    
    r_trajectory_clusters = pd.concat([r_trajectory_clusters, ranked_clusters]) # append trajectory_clusters_s to rnmb_trajectory_clusters

r_trajectory_clusters.head()


#%%
r_trajectory_clusters.to_csv('Output/Clustering/SensitivePoints/trajectory_significant_A_20_28_04.csv', index=False)  
