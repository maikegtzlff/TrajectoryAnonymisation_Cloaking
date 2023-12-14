#%%
import pandas as pd
import numpy as np
# set wd
os.chdir('H:/DataProcessing/MovementAnonymisation/')

#%%# load data
stop_segments_clustered_workhome_df = pd.read_csv('Output_291123/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg_stops_clustered_workhome.csv')

# add datetime
stop_segments_clustered_workhome_df['datetime_akl_tz_dt'] = pd.to_datetime(stop_segments_clustered_workhome_df['datetime_akl_tz']) 
print('currently no timezone assigned? ', stop_segments_clustered_workhome_df['datetime_akl_tz_dt'].dt.tz)
stop_segments_clustered_workhome_df['datetime_akl_tz_dt'] = stop_segments_clustered_workhome_df['datetime_akl_tz_dt'].dt.tz_convert('Pacific/Auckland')
print('currently no timezone assigned? ', stop_segments_clustered_workhome_df['datetime_akl_tz_dt'].dt.tz)
print(stop_segments_clustered_workhome_df.dtypes)

stop_segments_clustered_workhome_df.head()
#%%
print(len(stop_segments_clustered_workhome_df))
print(stop_segments_clustered_workhome_df.uid.nunique())
print(stop_segments_clustered_workhome_df.tid.nunique())

#%% total time spent at cluster and number of weekly visits to cluster
print(stop_segments_clustered_workhome_df.c_sum_stop_duration_s.min()) # 180 s
print(stop_segments_clustered_workhome_df.n_weekly_visits.min()) # 1

#%% recalculate time spent at cluster and number of weekly visits
# number of weekly visits
freq_c = stop_segments_clustered_workhome_df.groupby(['cluster_id'])['stop_id'].nunique().reset_index()
freq_c

#%% compare frequency of visits to clusters to previous calculation 
n_w = stop_segments_clustered_workhome_df[['cluster_id', 'n_weekly_visits']].copy()
comp = n_w.merge(freq_c) # difference in number of visits to cluster 
comp_c = comp.drop_duplicates(subset='cluster_id')
comp_c['comp']=comp_c['n_weekly_visits'] == comp_c['stop_id']
comp_c.groupby(['comp']).count() # 611 (out of 2051) clusters do not have the same count of visits

#%% recalucalte time spent at cluster
stop_segments_clustered_workhome_df[['point_id', 'stop_id', 'stop_duration_s']] # stop_duration_s is the same per stop_id
# only one representative stop_id per cluster to calculate sum of time spent at cluster needed, hence drop duplicae stop_ids
stop_duration = stop_segments_clustered_workhome_df.drop_duplicates(subset='stop_id')
stop_duration_c = stop_duration.groupby(['cluster_id'])['stop_duration_s'].sum().reset_index()
stop_duration_c
#%% compare stop duration to previously calculated stop duration
c_sum_stop_duration_s = stop_segments_clustered_workhome_df[['cluster_id', 'c_sum_stop_duration_s']].copy()
c_sum_stop_duration_s.drop_duplicates(subset='cluster_id', inplace=True)
tsum_c = c_sum_stop_duration_s.merge(stop_duration_c)
tsum_c['comp']= tsum_c['c_sum_stop_duration_s'] == tsum_c['stop_duration_s']
tsum_c.groupby(['comp']).count()


#%% add new calculations to df
# time spent at cluster: stop_duration_c
# frequency of stops at cluster: freq_c
print(len(stop_duration_c)== len(freq_c)) # same number of clusters
ranking_i = stop_duration_c.merge(freq_c)
print(len(stop_duration_c)== len(freq_c) == len(ranking_i)) # no clusters lost
# rename columns for clarity
ranking_i.rename(columns={'stop_duration_s':'time_cluster', 'stop_id':'freq_stops_cluster'}, errors='raise', inplace=True)

# add info on clusters to df
clustered_stops = stop_segments_clustered_workhome_df.merge(ranking_i, on='cluster_id')
print(len(stop_segments_clustered_workhome_df) == len(clustered_stops)) # no points lost
clustered_stops






#%% ranking per user and cluster, not overall df
# ranking based on total time spnet at cluster and weekly visit to cluster, hence drop dublicate cluster ids as they represent individual stops
clustered_stops_unique = clustered_stops.drop_duplicates(subset='cluster_id')
print(clustered_stops_unique.cluster_id.nunique())
print(len(clustered_stops_unique) == clustered_stops_unique.cluster_id.nunique())

r_list = []
for i in clustered_stops_unique.uid.unique():
    print(i)
    # subset data, only look at one user
    df = clustered_stops_unique.loc[clustered_stops_unique['uid'] == i]
    # rank
    # "Note that places are not points, but are represented as stop segments, i.e. sub-trajectories. 
    #  To identify significant places, we calculate the frequency of recurrence and the amount of time spent in a location for all the stop segments from phase 1 
    #  and use these two measures as a proxy for significance." (Siła-Nowicka et al., 2016)

    # clusters with the same characteristics (i.e., same samount of time spent at location, and same number of visits to location) are assigned the same significance rank
    df['sig_rank'] = (df['time_cluster']* 0.5 + df['freq_stops_cluster'] * 0.5).rank(ascending=False).astype('int64')

    # append to list
    r_list.append(df)
df_ranked = pd.concat(r_list)
df_ranked





#%% look at ranking - ranking by user
df_ranked_tr = df_ranked.copy()
df_ranked_tr['ranking_criteria']= df_ranked_tr['time_cluster']* 0.5 + df_ranked_tr['freq_stops_cluster'] * 0.5 

# sort by uid and weighted average
df_ranked_tr.sort_values(['uid', 'ranking_criteria'], ascending=[False, False]) # ranking is correct

#%% number of clusters by user - at least 5 significant locations?
df_ranked_nclusters = df_ranked.groupby('uid')['sig_rank'].max().to_frame().reset_index().sort_values(by='sig_rank') 
df_ranked_nclusters.rename(columns={'sig_rank': 'num_of_clusters_by_uid'}, inplace=True)
print(df_ranked_nclusters.num_of_clusters_by_uid.min()) # 1
print(df_ranked_nclusters.num_of_clusters_by_uid.median()) # 17
print(df_ranked_nclusters.num_of_clusters_by_uid.max()) # 89
df_ranked_nclusters
#%% how many users have less than 5 clusters aka significant locations
len(df_ranked_nclusters.loc[df_ranked_nclusters['num_of_clusters_by_uid'] <5]) # 5 out of 100 users have less than 5 significant locations


#%%
# add note that sig level has been assigned multiple times
df_ranked_n = df_ranked.groupby(['uid', 'sig_rank'])['cluster_id'].count().to_frame().reset_index().sort_values(by='cluster_id', ascending=False) # multiple clusters assigned the same rank...
df_ranked_n.rename(columns={'cluster_id': 'num_of_clusters_assigned_rank'}, inplace=True) 

df_ranked_n['uid_rank']= df_ranked_n['uid'].astype(str) + '_' + df_ranked_n['sig_rank'].astype(str)
df_ranked['uid_rank']= df_ranked['uid'].astype(str) + '_' + df_ranked['sig_rank'].astype(str)

# join info on multiple rank assignment to clusters
c_rc = df_ranked.merge(df_ranked_n, on=['uid_rank', 'uid', 'sig_rank'], how='outer')
print(len(c_rc)==len(df_ranked))
print(c_rc.num_of_clusters_assigned_rank.unique()) # up to 4 clusters have been assigned the same significane level
c_rc

#%%
clusters = c_rc.merge(df_ranked_nclusters)
clusters['sigloc5'] = clusters.sig_rank <= 5
clusters['sigloc10'] = clusters.sig_rank <= 10
clusters

#%% add all data points to cluster info
# add all clustered points based on cluster id
#stops_ranked = clusters.merge(stop_segments_clustered_workhome_df)
stops_ranked = stop_segments_clustered_workhome_df.merge(clusters, how='outer')

print(len(stop_segments_clustered_workhome_df)==len(stops_ranked))
# fill NaN for cluster_ids
stops_ranked['time_cluster'].fillna(method='ffill', inplace=True)
stops_ranked['freq_stops_cluster'].fillna(method='ffill', inplace=True)
stops_ranked['sig_rank'].fillna(method='ffill', inplace=True)
stops_ranked['uid_rank'].fillna(method='ffill', inplace=True)
stops_ranked['num_of_clusters_assigned_rank'].fillna(method='ffill', inplace=True)
stops_ranked['num_of_clusters_by_uid'].fillna(method='ffill', inplace=True)
stops_ranked['sigloc5'].fillna(method='ffill', inplace=True)
stops_ranked['sigloc10'].fillna(method='ffill', inplace=True)

stops_ranked


#%% save output to csv
stops_ranked.to_csv('Output_141223/A_1_8_03_top100_stops_ranked.csv', index=False)  






#%% add all trajectory points, i.e not stops
# load data
df = pd.read_csv('Output_291123/A_1_8_03_top100_ftdf_150kmh_noisefiltered_d.csv')
# add datetime
df['datetime_akl_tz_dt'] = pd.to_datetime(df['datetime_akl_tz']) 
print('currently no timezone assigned? ', df['datetime_akl_tz_dt'].dt.tz)
df['datetime_akl_tz_dt'] = df['datetime_akl_tz_dt'].dt.tz_convert('Pacific/Auckland')
print('currently no timezone assigned? ', df['datetime_akl_tz_dt'].dt.tz)
print(df.dtypes)
df.head(1)
#%% add all trajectory points, i.e. stops that are not stops
# df_ranked = df.merge(stops_ranked, on='point_id', how='outer')
print(len(df))
# remove ranked stop points (i.e. keep noisy stop points which have not been ranked)
ranked_stops_list = list(stops_ranked.point_id)
# oppositie of isin
df_nrstops = df[~df['point_id'].isin(ranked_stops_list)]
print(len(df_nrstops))

# add ranked and clustered stop points
df_rankedstops = pd.concat([df_nrstops, stops_ranked])
# make sure no data is missing
print(len(df_rankedstops))
print(len(df_rankedstops)==len(df))
df_rankedstops

#%% add ranked info to all trajectory points
tm = df.merge(stops_ranked, on='point_id', how='outer')
#%%
print(len(df) == len(tm))
#%%
tm[['uid_x', 'uid_y', 'point_id', 'stop_id','cluster','sig_rank']]
#%% remove NaN columns introduced by merge
tm_clean = tm[tm.columns[~tm.columns.str.endswith('_y')]]

#%% save to csv
tm_clean.to_csv('Output_141223/A_1_8_03_top100_trajectories_ranked.csv', index=False)  

