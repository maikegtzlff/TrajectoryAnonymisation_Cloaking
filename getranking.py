#%%
import pandas as pd
import numpy as np
os.chdir('H:/DataProcessing/MovementAnonymisation/') # set working directory


trajectory_clusters = pd.read_csv('Output/Clustering/trajectory_clusters_A_20_28_04.csv') 
trajectory_clusters = trajectory_clusters.drop(columns=['Unnamed: 0'])

trajectory_clusters.head()

# data sample for the user with the most data points
i = trajectory_clusters['uid'].value_counts().idxmax()
trajectory_clusters_s = trajectory_clusters.loc[trajectory_clusters.uid == i] # subset dataframe for unique user id
df = trajectory_clusters_s

#%% combined ranking: 50/50 based on time spent at location and frequency of visits

def get_ranking(df):
    # prep data
    # classify data point as day or night
    df['hour'] = df['datetime_sftdf_nz'].str[10:] # remove date
    df['hour'] = df['hour'].str[:-6].astype(int) # remove date
    df['day_night'] = np.where((df['hour'] >= 5) & (df['hour'] < 23), 'day', 'night')


    # get cluster labels
    df[['cluster', 'uid_drop']] = df['cluster_id'].str.split('_', expand=True) # split cluster id
    df = df.drop(columns=['uid_drop'])
    df['cluster'] = pd.to_numeric(df['cluster'])

    # remove noisy clusters
    noise_label = df['cluster'].min() # get noise cluster (either -1 or -1.0)
    df_n = df[df.cluster != noise_label] 



    # check if data frame is empty after removing noise clusters
    if not df_n.empty:
        # RANKING BY FREQUENCY
        # get number of points by cluster
        df_daynight_n = df_n.groupby(['cluster_id', 'day_night']).count()
        df_daynight_n = df_daynight_n.reset_index() # to get cluster_id and day_night columns
        df_daynight_n = df_daynight_n[['cluster_id', 'day_night', 'uid']].copy() # only keep columns of interest
        df_daynight_n = df_daynight_n.rename(columns={'uid': 'n'}) # rename to meaningful column name

        # largest day and night time clusters
        df_daynight_n = df_daynight_n.set_index('cluster_id')
        df_top5 = df_daynight_n.groupby(by="day_night")["n"].nlargest(4) # returns 4 highest day and night time clusters
        df_top5 = df_top5.reset_index() # reset index to get hashed_id and say_night columns
        df_top5 = df_top5.rename(columns={"day_night": "cluster_day_night"})

        # get rank
        df_top5 = df_top5.reset_index(names=['rank_points']) # reset index to get index as rank
        df_top5['rank_points'] = df_top5['rank_points'] + 1

        # only interested in the highest ranking night cluster
        df_top5 = df_top5.iloc[0:5] # highest ranked nighttime cluster will always be at index 4 (0-3 for day time clusters, night time clusters begin at index 4)


         # check for data points that have been assigned two different ranks and only keep the highest rank
        df_top5_rf_duplicates = df_top5
        # find duplicate cluster_id's
        df_top5_rf_duplicates['rank_mulitple'] = df_top5_rf_duplicates.cluster_id.duplicated() # clusters are sorted by rank, and we want to keep the highest rank. therefore the lower rank should be classed as duplicate. If we were interested in all occurances of the duplicate cluster_id we could set the parameter to keep=False

        df2 = df_top5_rf_duplicates.loc[df_top5_rf_duplicates['rank_mulitple'] == True, 'cluster_id']
        night_list = df2.values.tolist()
        df_top5_rf_duplicates["night_points"] = np.where(df_top5_rf_duplicates['cluster_id'].isin(night_list), "highest night rank", "other")
        # update cluster_day_night column to day & night for home location?

        # drop the lower rank
        df_top5_rf_tidy = df_top5_rf_duplicates.loc[df_top5_rf_duplicates['rank_mulitple'] == False ]
        df_top5_rf_tidy = df_top5_rf_tidy.drop(columns=['rank_mulitple']) 

        # re-rank
        df_top5_rf_tidy_r = df_top5_rf_tidy.reset_index(drop=True) # reset index to get order
        df_top5_rf_tidy_r = df_top5_rf_tidy_r.reset_index(names=['rerank_points']) # reset index to get index as rank
        df_top5_rf_tidy_r['rerank_points'] = df_top5_rf_tidy_r['rerank_points'] + 1 # because index starts at 0

    

        # add top 5 information to trajectory df
        df_top5_p = df_n.merge(df_top5_rf_tidy_r, on='cluster_id', how='left') # merge to input data with no noise






        # RANKING BY TIME SPENT AT LOCATION
        # get time spent at cluster
        # calculate stop duraction
        df_top5_p['datetime_sftdf_nz_dt'] =  pd.to_datetime(df_top5_p['datetime_sftdf_nz'], format='%Y-%m-%d %H:%M:%S%f')
        df_top5_p['leaving_datetime_sftdf_nz_dt'] =  pd.to_datetime(df_top5_p['leaving_datetime_sftdf_nz'], format='%Y-%m-%d %H:%M:%S%f')
        df_top5_p['stop_duration'] = (df_top5_p['leaving_datetime_sftdf_nz_dt']-df_top5_p['datetime_sftdf_nz_dt']).astype('timedelta64[s]')
        # stop during day or night time: 'day_night' columns
    

        # get total time spent at cluster
        # TypeError: datetime64 type does not support sum operations
        # drop datetime columns
        df_top5_p_ndt = df_top5_p.drop(columns=['datetime_sftdf_nz_dt', 'leaving_datetime_sftdf_nz_dt'])
        df_top5_p_s = df_top5_p_ndt.groupby(['cluster_id', 'day_night']).sum()
        df_top5_p_s = df_top5_p_s.reset_index() # reset index to get cluster_id and day_night as columns

        # largest day and night time clusters
        df_top5_p_s = df_top5_p_s.set_index('cluster_id')
        df_top5 = df_top5_p_s.groupby('day_night')["stop_duration"].nlargest(4) # returns 4 highest day and night time clusters
        df_top5 = df_top5.reset_index() # reset index to get cluster_id and day_night columns
        df_top5 = df_top5.rename(columns={"day_night": "cluster_day_night"})
        # only intersted in the highest ranking night time cluster as a proxy for home location
        # keeping the top 4 day time clusters, and the highest ranking night time location
        df_top5_pt = df_top5.iloc[0:5] # highest ranked nighttime cluster will always be at index 4 (0-3 for day time clusters, night time clusters begin at index 4)
        #ranking
        #df_top5 = df_top5_pt.nlargest(5, 'stop_duration', keep = 'all') # returns 5 highest day and night time clusters
        df_top5_pt = df_top5_pt.sort_values('stop_duration', ascending=False)
        df_top5_pt = df_top5_pt.reset_index(drop=True) # reset index to get order
        df_top5_pt = df_top5_pt.reset_index(names=['rank_time']) # reset index to get index as rank
        df_top5_pt['rank_time'] = df_top5_pt['rank_time'] + 1 # because index starts at 0
        df_top5_pt = df_top5_pt.rename(columns={"stop_duration": "stop_duration_cluster_time_rank"}) # longest stop duration in cluster, used for ranking

        # check for data points that have been assigned two different ranks and only keep the highest rank
        df_top5_rt_duplicates = df_top5_pt
        # find duplicate cluster_id's
        df_top5_rt_duplicates['rank_mulitple'] = df_top5_rt_duplicates.cluster_id.duplicated() # clusters are sorted by rank, and we want to keep the highest rank. therefore the lower rank should be classed as duplicate. If we were interested in all occurances of the duplicate cluster_id we could set the parameter to keep=False
        # keep night information as a proxy for home location
        #df2 = df_top5_rt_duplicates.query('rank_mulitple == True')['cluster_id']
        df2 = df_top5_rt_duplicates.loc[df_top5_rt_duplicates['rank_mulitple'] == True, 'cluster_id']
        home_list = df2.values.tolist()
        df_top5_rt_duplicates["night_time"] = np.where(df_top5_rt_duplicates['cluster_id'].isin(home_list), "highest night rank", "other")
        # update cluster_day_night column to day & night for home location?

        # drop duplicates
        df_top5_rt_tidy = df_top5_rt_duplicates.loc[df_top5_rt_duplicates['rank_mulitple'] == False ]

        # re-rank
        df_top5_rt_tidy_r = df_top5_rt_tidy.reset_index(drop=True) # reset index to get order
        df_top5_rt_tidy_r = df_top5_rt_tidy_r.reset_index(names=['rerank_time']) # reset index to get index as rank
        df_top5_rt_tidy_r['rerank_time'] = df_top5_rt_tidy_r['rerank_time'] + 1 # because index starts at 0



        # add top 5 information to trajectory df
        df_top5_combined = df_top5_p.merge(df_top5_rt_tidy_r, on='cluster_id', how='left')




        # weight 50/50 to get ranking
        # df_top5_r0 = df_top5_r.fillna(0) # setting nan to 0 for ranking
        df_top5_r0 = df_top5_combined
        df_top5_r0[['rerank_points', 'rerank_time']] = df_top5_combined[['rank_points', 'rank_time']].fillna(0) 

        # ranking value = 0.5 * number of points in cluster + 0.5 * time spent at cluster 
        df_top5_r5050 = df_top5_r0
        df_top5_r5050['rank_5050'] = 0.5*df_top5_r0['rerank_points'] + 0.5*df_top5_r0['rerank_time'] 

        # differenting between rank 0 and unranked data points (999)
        df_top5_r5050['rank_5050'] = np.where((df_top5_r5050['rerank_points'] == 0) & (df_top5_r5050['rerank_time'] == 0), 999, df_top5_r5050['rank_5050'] )


        # rank value for points that have no rank in neither ranking method
        print('combined ranks: ', df_top5_r5050.rank_5050.unique()) # ranks: 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5 + 999 (999 for data point with no rank, could have 0 when only one ranking method resulted in a top 5 rank)
        # 999 when both reranks are 0, nan when both reranks are nan
        print('checking cluster label: ', df_top5_r5050.cluster.unique()) # noisy clusters in df ?

   
        return(df_top5_r5050)

    else:
        print('only noisy clusters')


#%% expecting nan values
df_top5_r5050
df_top5_r5050.to_csv('Output/Clustering/trajectory_ranks_5050_0.csv', index=False)  


#%% testing function
get_ranking(trajectory_clusters_s)