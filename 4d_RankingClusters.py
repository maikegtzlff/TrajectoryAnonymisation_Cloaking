#%%
import pandas as pd
import numpy as np
# set wd
os.chdir('H:/DataProcessing/MovementAnonymisation/')

#%%# load data
stop_segments_clustered_workhome_nn_df = pd.read_csv('Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_stop_segments_clustered_centroids_u100k_workhome_nn.csv')

#%% add datetime from unix timestamp
stop_segments_clustered_workhome_nn_df['datetime_gmt'] = pd.to_datetime(stop_segments_clustered_workhome_nn_df['unix_timestamp'], unit='s') 
print('currently no timezone assigned: ', stop_segments_clustered_workhome_nn_df['datetime_gmt'].dt.tz is None, 'expect True')
stop_segments_clustered_workhome_nn_df['datetime_gmt_tz'] = stop_segments_clustered_workhome_nn_df['datetime_gmt'].dt.tz_localize('UTC')
stop_segments_clustered_workhome_nn_df['datetime_akl_tz'] = stop_segments_clustered_workhome_nn_df['datetime_gmt_tz'].dt.tz_convert('Pacific/Auckland') # works, start and end time in local time
print('currently no timezone assigned? ', stop_segments_clustered_workhome_nn_df['datetime_akl_tz'].dt.tz is None, 'expect False')
print(stop_segments_clustered_workhome_nn_df.dtypes)

stop_segments_clustered_workhome_nn_df.head()
#%%
print(len(stop_segments_clustered_workhome_nn_df))
print(stop_segments_clustered_workhome_nn_df.uid.nunique())
print(stop_segments_clustered_workhome_nn_df.tid.nunique())


#%% ranking rules
# we are looking at locations as stop, i.e., not the number of stay segments building a cluster, but the unique stop_segment_ids in a cluster
# as we are interested in the frequency of visits to a location
# one point represents a stop
print(len(stop_segments_clustered_workhome_nn_df) == stop_segments_clustered_workhome_nn_df.stop_segment_id_x.nunique(), 'expetced True')

# ranking: total time spent at cluster*0.5 + frequency of stops to cluster*0.5

# get total time spent at cluster - cluster id is user based
totaltime_cluster = stop_segments_clustered_workhome_nn_df.groupby(['cluster_id'])['stop_duration_s'].sum().to_frame().reset_index() 
totaltime_cluster.rename(columns={'stop_duration_s': 'sum_time_cluster_s'}, inplace=True)
totaltime_cluster
#%% rank clusters by total time spent by user
# add uid
totaltime_cluster['uid'] = totaltime_cluster['cluster_id'].str.split('_').str[0]
totaltime_cluster['time_rank'] = totaltime_cluster.groupby(['uid'])['sum_time_cluster_s'].rank('dense', ascending=False)
totaltime_cluster

#%% get number of weekly visits to cluster - cluster id is user based
totalvisits_cluster = stop_segments_clustered_workhome_nn_df.groupby(['cluster_id'])['stop_duration_s'].count().to_frame().reset_index() 
totalvisits_cluster.rename(columns={'stop_duration_s': 'n_visits'}, inplace=True)
totalvisits_cluster

#%% rank by number of visits to cluster (per user)
totalvisits_cluster['uid'] = totalvisits_cluster['cluster_id'].str.split('_').str[0]
totalvisits_cluster['visit_rank'] = totalvisits_cluster.groupby(['uid'])['n_visits'].rank('dense', ascending=False)
totalvisits_cluster


#%% join info on time spent at cluster and number of visits
clusters_ranked = totaltime_cluster.merge(totalvisits_cluster, on=['cluster_id', 'uid'])
print(len(clusters_ranked)== len(totaltime_cluster)==len(totalvisits_cluster), 'expected True')
print('min time spent at a cluster', clusters_ranked.sum_time_cluster_s.min()) # 6785
print('max time spent at a cluster', clusters_ranked.sum_time_cluster_s.max()) # 230893777
print('min number of visits to a cluster', clusters_ranked.sum_time_cluster_s.min()) #6785
print('max number of visits to a cluster', clusters_ranked.sum_time_cluster_s.max()) #230893777
clusters_ranked

#%% weighted combined rank
clusters_ranked['sig_rank'] = (clusters_ranked['time_rank']* 0.5 + clusters_ranked['visit_rank'] * 0.5)
clusters_ranked

#%% annotate top 5 clusters, top 10 clusters etc
clusters_ranked['sig_top5'] = clusters_ranked['sig_rank'] <= 5
clusters_ranked['sig_top10'] = clusters_ranked['sig_rank'] <= 10

clusters_ranked

#%% save to csv
clusters_ranked.to_csv('Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_stop_segments_clustered_centroids_u100k_workhome_nn_ranked.csv', index=False)  

#%% add ranking info to all clustered points (i.e., stop segments)
# load clustered stops
stop_segments_clustered = pd.read_csv('Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_stop_segments_clustered_centroids_u100k.csv')
stop_segments_clustered.head()
#%%
print(len(stop_segments_clustered))
stop_segments_clustered_ranked = stop_segments_clustered.merge(clusters_ranked, on=['cluster_id', 'uid'], how='outer')
print(len(stop_segments_clustered_ranked))
print(len(stop_segments_clustered) == len(stop_segments_clustered_ranked), 'expected True')
print(stop_segments_clustered_ranked.sig_rank.unique()) # nan for noisy clusters
stop_segments_clustered_ranked


#%% save to csv
stop_segments_clustered_ranked.to_csv('Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_stop_segments_clustered_centroids_u100k_workhome_nn_stops_ranked.csv', index=False)  





#%%
stop_segments_clustered_ranked = pd.read_csv('Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_stop_segments_clustered_centroids_u100k_workhome_nn_stops_ranked.csv')  

#%% add trajectory points that are not stop - based on point_id
# load preprocessed trajectory points
ftdf_df = pd.read_csv('Output_Cloaking_top100_alltime/A_1_8_03_top100_alltime_activeusers_ftdf_150kmh_noisefiltered.csv')
print(len(ftdf_df))
#%% check users
print(ftdf_df.uid.nunique())
# only keep users for whom stops have been detected and ranked
ftdf_df_u = ftdf_df[ftdf_df['uid'].isin(stop_segments_clustered_ranked.uid.unique())]
print(ftdf_df_u.uid.nunique())
print(ftdf_df_u.uid.nunique() == stop_segments_clustered_ranked.uid.nunique())

#%% add ranking info to preprocessed data
ftdf_df_u_sigloc = ftdf_df_u.merge(stop_segments_clustered_ranked, how='left')
print(len(ftdf_df_u_sigloc) == len(ftdf_df_u), 'expected True')
print(ftdf_df_u_sigloc.uid.nunique()) # only have stops for 22
ftdf_df_u_sigloc



#%% save to csv
ftdf_df_u_sigloc.to_csv('Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_significantLocations.csv', index=False)  

