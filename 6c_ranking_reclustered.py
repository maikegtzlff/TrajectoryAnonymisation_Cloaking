
#%% import packages and set working directory
import os
import numpy as np
import pandas as pd 
import geopandas as gpd

# set wd
os.chdir('H:/DataProcessing/MovementAnonymisation/')
#os.chdir('/Users/maikegatzlaff/Desktop/trajectories')
#%%


#%%# load data
clustered_stop_segments_centroids_gdf_4326 = pd.read_csv('Output_141223/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_t2_b100_reclustered.csv')
#clustered_stop_segments_centroids_gdf_4326 = pd.read_csv('Output_040124/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg_stops_clustered.csv')
clustered_stop_segments_centroids_gdf_4326.cluster.unique() # not only noisy clusters
#%% add datetime
clustered_stop_segments_centroids_gdf_4326['datetime_akl_tz_dt'] = pd.to_datetime(clustered_stop_segments_centroids_gdf_4326['datetime_akl_tz']) 
print('currently no timezone assigned? ', clustered_stop_segments_centroids_gdf_4326['datetime_akl_tz_dt'].dt.tz)
clustered_stop_segments_centroids_gdf_4326['datetime_akl_tz_dt'] = clustered_stop_segments_centroids_gdf_4326['datetime_akl_tz_dt'].dt.tz_convert('Pacific/Auckland')
print('currently no timezone assigned? ', clustered_stop_segments_centroids_gdf_4326['datetime_akl_tz_dt'].dt.tz)
print(clustered_stop_segments_centroids_gdf_4326.dtypes)

clustered_stop_segments_centroids_gdf_4326.head()

#%%
print(len(clustered_stop_segments_centroids_gdf_4326))
print(clustered_stop_segments_centroids_gdf_4326.uid.nunique())
print(clustered_stop_segments_centroids_gdf_4326.tid.nunique())

#%% proxies for work home locations

#%% remove noise
print(clustered_stop_segments_centroids_gdf_4326['cluster'].unique()) # all noise
stop_segments_clustered_df_nn = clustered_stop_segments_centroids_gdf_4326.loc[clustered_stop_segments_centroids_gdf_4326['cluster'] != -1].copy()
stop_segments_clustered_df_nn.cluster.min()

#%%
print(len(stop_segments_clustered_df_nn))
print(stop_segments_clustered_df_nn.uid.nunique())
print(stop_segments_clustered_df_nn.tid.nunique()) 

#%%
# moving window of 28 days // data sample only covers one week
# Luchini et al. (2021): "for each user i and stop si(t) in a day t, we aggreaget the time spent in t-14,t+14 days into two buckets:
# potential residential time: we sum the time between 8pm and 4 am spent in stop si
# potential work time: we sum the weekday time between 9am and 5pm spent in stop s.
#   we assume that a work day should last at least 30 minutes and have a frequency of 5 visits per week"

# location = cluster
# look at clusters

# add hour and weekday information to stop segments
stop_segments_clustered_df_nn['hour'] = stop_segments_clustered_df_nn['datetime_akl_tz_dt'].dt.hour
stop_segments_clustered_df_nn['day'] = stop_segments_clustered_df_nn['datetime_akl_tz_dt'].dt.weekday # where Monday is 0 and Sunday is 6

# column for frequency of visits (min 3 days a week)
# stop_id = 1 visit
# interested in visits to cluster_ids on differnet days
c_visits_daily = stop_segments_clustered_df_nn.groupby(['cluster_id','day'])['stop_id'].count().to_frame().reset_index() # clustered stay points by day

# c_visits_daily # i.e. cluster_id 0.0_05001957978e7d64c4c542c191feb5e9d5365a13 has visits on 5 days, cluster 9.0_fbe906873514e9223ef147d6b827dd559c378aa7	 has visits on 1 day
c_vistis_weekly = c_visits_daily.groupby(['cluster_id'])['day'].count().to_frame().reset_index()
c_vistis_weekly.rename(columns={'day': 'n_weekly_visits'}, inplace=True) # WEEKLY BECAUSE DATA SAMPLE IS FOR ONE WEEK ONLY
c_vistis_weekly['n_weekly_visits'] = c_vistis_weekly['n_weekly_visits'].astype(float)
c_vistis_weekly.head()

# add information on frequency of visits to df
stop_segments_clustered_df_nn_freq = stop_segments_clustered_df_nn.merge(c_vistis_weekly, on='cluster_id')
print('keep all data points', len(stop_segments_clustered_df_nn) - len(stop_segments_clustered_df_nn_freq), 'expected 0')
stop_segments_clustered_df_nn_freq
#%%
print(stop_segments_clustered_df_nn_freq['n_weekly_visits_x'].equals(stop_segments_clustered_df_nn_freq['n_weekly_visits_y']))
# number of visits to "cluster" changes after cloaking and re-clustering
stop_segments_clustered_df_nn_freq.rename(columns={'n_weekly_visits_x': 'n_weekly_visits_1', 'n_weekly_visits_y': 'n_weekly_visits', 'time_cluster':'time_cluster_1', 'freq_stops_cluster':'freq_stops_cluster_1' }, inplace=True) 


#%%
#%% recalculate time spent at cluster and number of weekly visits
# number of weekly visits
freq_c = stop_segments_clustered_df_nn_freq.groupby(['cluster_id'])['stop_id'].nunique().reset_index()

# recalucalte time spent at cluster
# only one representative stop_id per cluster to calculate sum of time spent at cluster needed, hence drop duplicae stop_ids
stop_duration = stop_segments_clustered_df_nn_freq.drop_duplicates(subset='stop_id')
stop_duration_c = stop_duration.groupby(['cluster_id'])['stop_duration_s'].sum().reset_index()
# add new calculations to df
# time spent at cluster: stop_duration_c
# frequency of stops at cluster: freq_c
print(len(stop_duration_c)== len(freq_c)) # same number of clusters
ranking_i = stop_duration_c.merge(freq_c)
print(len(stop_duration_c)== len(freq_c) == len(ranking_i)) # no clusters lost
# rename columns for clarity
ranking_i.rename(columns={'stop_duration_s':'time_cluster', 'stop_id':'freq_stops_cluster'}, errors='raise', inplace=True)

# add info on clusters to df
reclustered_stops = stop_segments_clustered_df_nn_freq.merge(ranking_i, on='cluster_id')
print(len(stop_segments_clustered_df_nn_freq) == len(reclustered_stops)) # no points lost
reclustered_stops

#%%
print(reclustered_stops['time_cluster_1'].equals(reclustered_stops['time_cluster']))
print(reclustered_stops['freq_stops_cluster_1'].equals(reclustered_stops['freq_stops_cluster']))


#%%
# weekdays are from 0-4, weekend is 5 & 6
reclustered_stops.rename(columns={'pot_loc': 'pot_loc_1'}, inplace=True) 

reclustered_stops['pot_loc'] = np.where(
                                        # conditions for potential work locations
                                        # must be a weekday
                                        (reclustered_stops['day']<5) & # 5 & 6 = saturaday and sunday
                                        # must be between 9 am and 5pm
                                        (reclustered_stops['hour'] >= 9) & (reclustered_stops['hour'] <= 17) &
                                        # any stop duration for work must be at least 30 minutes
                                        (reclustered_stops['stop_duration_s'] >= 1800) &
                                        # must have at least 3 visits to location a week - data sample is only for one week
                                        (reclustered_stops['n_weekly_visits'] >=3),
                                        # potential work location
                                        'work', 
                                        # conditions for home locations
                                        # must be between 8 pm and 4 am
                                        np.where((reclustered_stops['hour'] >= 20) | (reclustered_stops['hour'] <= 4),
                                        # potential home location
                                        'home',
                                        # otherwise not a potential home or work location
                                        'na'))
reclustered_stops.head()     
#%%
print(reclustered_stops['pot_loc_1'].equals(reclustered_stops['pot_loc']))
reclustered_stops['pot_loc_dif'] = reclustered_stops['pot_loc_1'] == reclustered_stops['pot_loc']
# look at changes in proxy locations
proxy_dif = reclustered_stops[reclustered_stops['pot_loc_dif']==False] # proxies have changed for 38 stop points
print(len(proxy_dif))
print(proxy_dif['pot_loc_1'].unique())
print(proxy_dif['pot_loc'].unique())
proxy_dif[['pot_loc_1', 'pot_loc']] # from work to na


#%% per user, find cluster most time spent at for potential work and home location
#  aggregate the time spent at potential home/ work cluster 
# keep only one stay point representing the stop_id per cluster (stop_id is linked to stop length)
reclustered_stops_stopid = reclustered_stops.sort_values('stop_id').drop_duplicates(subset=['stop_id']) # keeps first occurance of stop_id
# get total time spent at cluster
c_time = reclustered_stops_stopid.groupby('cluster_id')['stop_duration_s'].sum().to_frame().reset_index()
c_time.rename(columns={'stop_duration_s': 'c_sum_stop_duration_s'}, inplace=True)

# add info on time spent at cluster to df
reclustered_stops_tc = reclustered_stops.merge(c_time, on='cluster_id')
print(len(reclustered_stops) == len(reclustered_stops_tc))
reclustered_stops_tc




#%% sum_stop_duration_s is not the same in  both dataframes
print(reclustered_stops_tc['c_sum_stop_duration_s_x'].equals(reclustered_stops_tc['c_sum_stop_duration_s_y']))
reclustered_stops_tc.rename(columns={'c_sum_stop_duration_s_x': 'c_sum_stop_duration_s_raw', 'c_sum_stop_duration_s_y': 'c_sum_stop_duration_s_reclustered'}, inplace=True)




#%% assign home location based on most time spent at location
home_stops = reclustered_stops_tc.loc[reclustered_stops_tc['pot_loc']=='home']
list(home_stops.columns)
#%%
home_max_stay = home_stops.groupby('uid')['c_sum_stop_duration_s_reclustered'].max().to_frame().reset_index()
home_max_stay.head()
#%%
home_max_stay.rename(columns={'c_sum_stop_duration_s_reclustered': 'home_max_stay'}, inplace=True)
# add aggregated time to df
home_stops_max_stay = home_stops.merge(home_max_stay, on='uid')
print(len(home_stops) - len(home_stops_max_stay), 'expected 0')

# final home allocation
home_stops_max_stay['home'] = np.where((home_stops_max_stay['c_sum_stop_duration_s_reclustered'] == home_stops_max_stay['home_max_stay']), 'home', 'other')
print(home_stops_max_stay.groupby('uid')['home'].count().min() > 0, 'expected True') # every user has a home assigned
home_stops_max_stay



#%% assign work location based on most time spent at location
work_stops = reclustered_stops_tc.loc[reclustered_stops_tc['pot_loc']=='work']
work_max_stay = work_stops.groupby('uid')['c_sum_stop_duration_s_reclustered'].max().to_frame().reset_index()
work_max_stay.rename(columns={'c_sum_stop_duration_s_reclustered': 'work_max_stay'}, inplace=True)
# add aggregated time to df
work_stops_max_stay = work_stops.merge(work_max_stay, on='uid')
print(len(work_stops) - len(work_stops_max_stay), 'expected 0')

# final work allocation
work_stops_max_stay['work'] = np.where((work_stops_max_stay['c_sum_stop_duration_s_reclustered'] == work_stops_max_stay['work_max_stay']), 'work', 'other')
print(work_stops_max_stay.groupby('uid')['work'].count().min() > 0, 'expected True') # every user has a work assigned
work_stops_max_stay



#%% add home and work locations to df
# combine home and work df
workhomeloc = work_stops_max_stay.append(home_stops_max_stay)
workhomeloc['proxy_home_work'] = np.where((workhomeloc['work'] == 'work'), 'work', 
                                        np.where((workhomeloc['home'] == 'home'), 'home', 
                                        'other'))
workhomeloc.drop(columns=['work_max_stay', 'work', 'home_max_stay', 'home'], inplace=True)                                        
workhomeloc

#%%
print(len(reclustered_stops_tc))
print('number of points work related', len(work_stops_max_stay))
print('number of points home related', len(home_stops_max_stay))
print(len(work_stops_max_stay) + len(home_stops_max_stay))
print(len(workhomeloc))
print(workhomeloc.point_id.nunique())

#%% add home and work locations to df
workhomeloc_id = workhomeloc[['point_id', 'proxy_home_work']].copy()

stop_segments_clustered_workhome = reclustered_stops_tc.merge(workhomeloc_id, how='left', on='point_id')
print(len(reclustered_stops_tc) - len(stop_segments_clustered_workhome), 'expected 0 ')

stop_segments_clustered_workhome





#%%
# number of work and home locations assigned
cluster_proxy = stop_segments_clustered_workhome.groupby(['cluster_id', 'proxy_home_work_y'])['nzl'].count().to_frame().reset_index()
# some clusters have home and work assigned - i.e. cluster 0.0_05001957978e7d64c4c542c191feb5e9d5365a13: 2,023 stay points for home, 950 stay points for work
# each cluster should only have one function, therefore count should be 1
cluster_proxy_count = cluster_proxy.groupby('cluster_id')['proxy_home_work_y'].count().to_frame().reset_index()
# look at clusters with more than one function assigned
cluster_proxy_o1 = cluster_proxy_count.loc[cluster_proxy_count['proxy_home_work_y'] > 1].copy()
cluster_proxy_o1 # 89 clusters out of 547 have more than one function assigned

# list of clusters that need final assignment of work vs home location
cluster_proxy_o1_l = cluster_proxy_o1['cluster_id'].values.tolist()
cluster_proxy_o1_l

#%% look at cluster ids with two different proxies
cluster_proxy_o1_df = stop_segments_clustered_workhome[stop_segments_clustered_workhome['cluster_id'].isin(cluster_proxy_o1_l)]
cluster_proxy_o1_count = cluster_proxy_o1_df.groupby(['cluster_id', 'proxy_home_work_y'])['nzl'].count().to_frame().reset_index()

print(cluster_proxy_o1_count.cluster_id.nunique())
print(cluster_proxy_o1_count.proxy_home_work_y.unique())
cluster_proxy_o1_count 
#%%
cluster_proxy_o1_df['proxy_home_work_nnan'] = cluster_proxy_o1_df['proxy_home_work_y'].copy()
cluster_proxy_o1_df['proxy_home_work_nnan'] = cluster_proxy_o1_df['proxy_home_work_nnan'].fillna(-999)
cluster_proxy_o1_count_nnan = cluster_proxy_o1_df.groupby(['cluster_id', 'proxy_home_work_nnan'])['stop_id'].count().to_frame().reset_index()

print(cluster_proxy_o1_count_nnan.cluster_id.nunique())
print(cluster_proxy_o1_count_nnan.proxy_home_work_nnan.unique())
cluster_proxy_o1_count_nnan 

#%% prioritise home location over work, work over other, other over -999
# sort by cluster_id and proxy_home_work, only keep first occurence
# rename proxies to reflect prioritisation
cluster_proxy_o1_count_nnan['proxy_home_work_nnan_p'] = np.where(
                                        cluster_proxy_o1_count_nnan['proxy_home_work_nnan'] == 'home', 
                                        'a_home', 
                                        np.where(cluster_proxy_o1_count_nnan['proxy_home_work_nnan'] == 'work',
                                        # potential home location
                                        'b_work',
                                        # otherwise not a potential home or work location
                                        np.where(cluster_proxy_o1_count_nnan['proxy_home_work_nnan'] == 'other',
                                        # potential home location
                                        'c_other',
                                        'd_999')))

# order
cluster_proxy_o1_count_nnan_s = cluster_proxy_o1_count_nnan.sort_values(['cluster_id', 'proxy_home_work_nnan_p'],
              ascending = [True, True])
# drop duplicates, keep first occurence
cluster_proxy_o1_count_nnan_s_p = cluster_proxy_o1_count_nnan_s.drop_duplicates(subset=['cluster_id'])
print(cluster_proxy_o1_count_nnan_s_p.groupby(['proxy_home_work_nnan'])['stop_id'].count()) # mostly home locations, 2 work clusters
cluster_proxy_o1_count_nnan_s_p

#%% add final cluster home work allocation to df
cluster_proxy_final = cluster_proxy_o1_count_nnan_s_p[['cluster_id', 'proxy_home_work_nnan']].copy()
cluster_proxy_final.rename(columns={'proxy_home_work_nnan': 'proxy_home_work_final'}, inplace=True)
# merge
stop_segments_clustered_workhome_final = stop_segments_clustered_workhome.merge(cluster_proxy_final, how='left', on='cluster_id')
print(len(stop_segments_clustered_workhome) - len(stop_segments_clustered_workhome_final), 'expected 0')
stop_segments_clustered_workhome_final

#%%
print(len(stop_segments_clustered_workhome_final))
print(stop_segments_clustered_workhome_final.uid.nunique())
print(stop_segments_clustered_workhome_final.tid.nunique())
#%% save as csv
stop_segments_clustered_workhome_final.to_csv('Output_040124/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg_stops_reclustered_workhome.csv', index=False)  







#%%
stop_segments_clustered_workhome_df = stop_segments_clustered_workhome_final.copy()
#%% ranking significant locations - find 5 significant locations
# "Note that places are not points, but are represented as stop segments, i.e. sub-trajectories. 
#  To identify significant places, we calculate the frequency of recurrence and the amount of time spent in a location for all the stop segments from phase 1 
#  and use these two measures as a proxy for significance. 
#  The most frequently visited place with the longest total duration of visits is considered to be home." (Siła-Nowicka et al., 2016)

# (1) # ranking based on frequency (number) of visits - linked to stop id - all visits, not just weekday, - minimum stay length?
# "we ciscretize the counts into four categories: 
#  count = 0, 
#  count = 1,
#  2 <= count <=3, 
#  and count >= 4." (Liao et al. 2007)

# count number of unique stopid in cluster
stop_segments_clustered_workhome_df['stop_id_duplicated'] = stop_segments_clustered_workhome_df['stop_id'].duplicated() # False for first occurence of stop id
# only interested in "False"
cluster_visits = stop_segments_clustered_workhome_df.loc[stop_segments_clustered_workhome_df['stop_id_duplicated'] == False]
cluster_visits_count = cluster_visits.groupby(['cluster_id', 'stop_id_duplicated'])['nzl'].count().to_frame().reset_index()
cluster_visits_count.rename(columns={'nzl': 'n_weekly_visits'}, inplace=True) # WEEKLY BECAUSE DATA SAMPLE IS FOR ONE WEEK ONLY
cluster_visits_count


# add user id column
cluster_visits_count[['cluster', 'uid']] = cluster_visits_count['cluster_id'].str.split('_', n=-1, expand=True)
# sort by user and weekly visits to cluster
cluster_visits_count_sd = cluster_visits_count.sort_values(['uid', 'n_weekly_visits'], ascending=[True, False])

# add info on home/ work location to cluster
# split df in home and work
home_proxy_final = stop_segments_clustered_workhome_df.loc[stop_segments_clustered_workhome_df['proxy_home_work_final_y'] == 'home']
print(home_proxy_final['proxy_home_work_final_y'].unique())
work_proxy_final = stop_segments_clustered_workhome_df.loc[stop_segments_clustered_workhome_df['proxy_home_work_final_y'] == 'work']
print(work_proxy_final['proxy_home_work_final_y'].unique())

# create list for home and work
home_proxy_final_l = home_proxy_final['cluster_id'].values.tolist()
work_proxy_final_l = work_proxy_final['cluster_id'].values.tolist()

# assign cluster in final df to home or work
cluster_visits_count_sd['home_work'] = np.where(cluster_visits_count_sd['cluster_id'].isin(home_proxy_final_l),
    'home',
    np.where(cluster_visits_count_sd['cluster_id'].isin(work_proxy_final_l),
    'work',
    np.nan))
cluster_visits_count_sd

#%% only keep top 5 clusters per user
sigloc_t5_f = cluster_visits_count_sd.groupby('uid').head(5).copy()
sigloc_t5_f.drop(columns=['stop_id_duplicated'], inplace=True)

#%% rank top 5 clusters per user - rank from 1 to 5
sigloc_t5_f['rank_frequency'] = sigloc_t5_f.groupby('uid', as_index=False).cumcount()
print(len(sigloc_t5_f))
sigloc_t5_f['rank_frequency'] = sigloc_t5_f['rank_frequency'] + 1 # start ranking from 1
sigloc_t5_f 



#%% (2) amount of time spent in a location - ranking based on time spent at location - total time spent in data sample
# time spent at location - linked to stop id, aggregated to cluster in c_sum_stop_duration_s
# only count once per cluster, only keep first occurence of cluster
sigloc_t = stop_segments_clustered_workhome_df.drop_duplicates(subset=['cluster_id'])
sigloc_t



#%% groubby uid , cluster_id, c_sum_stop_duration_s
#sigloc_t5_t = sigloc_t.groupby(['uid', 'cluster_id'])['c_sum_stop_duration_s'].nlargest(5).to_frame().reset_index()
# nlargest NOT WORKING?
sigloc_t_sum = sigloc_t.groupby(['uid', 'cluster_id'])['c_sum_stop_duration_s_reclustered'].sum().to_frame().reset_index()

# sort by user and weekly time spent at cluster
cluster_time = sigloc_t_sum.sort_values(['uid', 'c_sum_stop_duration_s_reclustered'], ascending=[True, False])

# only keep top 5 clusters per user
sigloc_t5_t = cluster_time.groupby('uid').head(5).copy()
sigloc_t5_t

#%% rank top 5 clusters per user - rank from 1 to 5
sigloc_t5_t['rank_time'] = sigloc_t5_t.groupby('uid', as_index=False).cumcount()
print(len(sigloc_t5_t))
sigloc_t5_t['rank_time'] = sigloc_t5_t['rank_time'] + 1 # start ranking from 1
sigloc_t5_t 





#%% (3) combine ranking
print(stop_segments_clustered_workhome_df['cluster_id'].nunique()) #2051
print(len(sigloc_t5_t)) 
print(len(sigloc_t5_f)) 
print(sigloc_t5_t['rank_time'].unique()) # expected ranks up to 5
print(sigloc_t5_f['rank_frequency'].unique()) # [1 2 3 4 5]
# same number of clusters as top 5 locations, but are they the same clusters?
cid_sigloc_t5_t = sigloc_t5_t.copy()
l_cid_sigloc_t5_f = sigloc_t5_f['cluster_id'].values.tolist()

cid_sigloc_t5_t['cid'] = np.where(cid_sigloc_t5_t['cluster_id'].isin(l_cid_sigloc_t5_f),
    'same',
    'different')

cid_sigloc_t5_t.groupby(by=['cid']).count() # 171 clusters are different

#%%
# join significant locations ranked by time and frequency
sigloc = sigloc_t5_t.merge(sigloc_t5_f,  how='outer', on=['cluster_id', 'uid'])
print(len(sigloc)) # 642 
print(len(sigloc) - len(sigloc_t5_t)) # 171 significant locations are different based on ranking method
sigloc

#%% combine ranking, weight 50/50
sigloc[['rank_time', 'rank_frequency']] = sigloc[['rank_time', 'rank_frequency']].fillna(0) # setting nan to 0 for ranking
# ranking value = 0.5 * number of visits to cluster + 0.5 * time spent at cluster 
sigloc['rank_5050'] = 0.5*sigloc['rank_time'] + 0.5*sigloc['rank_frequency']
print(sigloc.rank_5050.unique())
print(sigloc.rank_5050.nunique())

sigloc['rank_5050_round_down'] = sigloc['rank_5050'].apply(np.floor)
print(sigloc['rank_5050_round_down'].unique())

sigloc



#%% get min, max, and median significant places per user
print('ranked by number of visits')
sigloc_u_t = sigloc_t5_t.groupby(['uid'])['cluster_id'].count().to_frame().reset_index()
print(sigloc_u_t.cluster_id.min()) 
print(sigloc_u_t.cluster_id.median())
print(sigloc_u_t.cluster_id.max())

print('ranked by time spent at location')
sigloc_u_f = sigloc_t5_f.groupby(['uid'])['cluster_id'].count().to_frame().reset_index()
print(sigloc_u_f.cluster_id.min()) 
print(sigloc_u_f.cluster_id.median())
print(sigloc_u_f.cluster_id.max())

print('combined ranking')
sigloc_u = sigloc.groupby(['uid'])['cluster_id'].count().to_frame().reset_index()
print(sigloc_u.cluster_id.min()) 
print(sigloc_u.cluster_id.median())
print(sigloc_u.cluster_id.max()) # 9, because significant locations ranked by time are not all the same as ranked by frequency of visits 
sigloc_u

#%% min, max, median visits to any cluster
sigloc_nnan = sigloc.dropna()
sigloc_nnan_int = sigloc_nnan.astype({'n_weekly_visits':'int'})

print(sigloc_nnan_int['n_weekly_visits'].min())
print(sigloc_nnan_int.n_weekly_visits.median())
print(sigloc_nnan_int.n_weekly_visits.max())

#%% min, max, median time spent at any cluster
print(sigloc.c_sum_stop_duration_s_reclustered.min()/60) # in minutes
print(sigloc.c_sum_stop_duration_s_reclustered.median()/60/60) # in hours
print(sigloc.c_sum_stop_duration_s_reclustered.max()/60/60) # in hours

#%%
print(len(sigloc))
print(sigloc.uid.nunique())

#%% join sig info to clutser df
# clean df
sigloc.drop(columns=['uid', 'c_sum_stop_duration_s_reclustered', 'n_weekly_visits', 'cluster', 'home_work'], inplace=True)

# merge
print(len(stop_segments_clustered_workhome_df))
print(len(sigloc))
sigloc_stop_segments = stop_segments_clustered_workhome_df.merge(sigloc, how='left', on='cluster_id')
print(len(sigloc_stop_segments))
print(len(stop_segments_clustered_workhome_df) == len(sigloc_stop_segments)) 
sigloc_stop_segments
#%%
print(len(sigloc_stop_segments))
print(sigloc_stop_segments.uid.nunique())
print(sigloc_stop_segments.tid.nunique())

#%% save as csv
sigloc_stop_segments.to_csv('Output_040124/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg_stops_reclustered_workhome_ranked.csv', index=False)  




#%%
sigloc_stop_segments.rank_5050_round_down.unique()



#%%
# time spent at location - linked to stop id, aggregated to cluster in c_sum_stop_duration_s
# only count once per cluster, only keep first occurence of cluster
sigloc_t = sigloc_stop_segments.drop_duplicates(subset=['cluster_id'])

# only interested in home or work locations
hw_t=sigloc_t.loc[(sigloc_t['proxy_home_work_final_y'] == 'home') | (sigloc_t['proxy_home_work_final_y'] == 'work' )].copy()
print( 'number of users without a home or work cluster: ', stop_segments_clustered_workhome_df.uid.nunique() - hw_t.uid.nunique())
hw_t['c_sum_stop_duration_s_dailyavg_r'] = hw_t['c_sum_stop_duration_s_reclustered']/7
print('median average number of hours spent at home or work cluster daily:', hw_t['c_sum_stop_duration_s_dailyavg_r'].median()/60/60)
# median daily time spent at cluster in hours
print(hw_t.groupby('proxy_home_work_final_y')['c_sum_stop_duration_s_dailyavg_r'].median()/60/60)
hw_t.groupby('proxy_home_work_final_y')['c_sum_stop_duration_s_dailyavg_r'].count()

#%%
stopid = stop_segments_clustered_workhome_df.drop_duplicates(subset=['stop_id'])
# only interested in home or work locations
hw_stopid=stopid.loc[(stopid['proxy_home_work_final_y'] == 'home') | (stopid['proxy_home_work_final_y'] == 'work' )].copy()

# all clusters (either home or work)
clusterid_t_d = hw_stopid.groupby(['cluster_id', 'day'])['stop_duration_s'].sum().to_frame().reset_index()     
clusterid_t_d_m = clusterid_t_d.groupby(['cluster_id'])['stop_duration_s'].median().to_frame().reset_index()         
print(clusterid_t_d_m.stop_duration_s.median()/60/60) # median of median dailt time spent at cluster                     

# split by home and work
clusterid_t_d_hw = hw_stopid.groupby(['cluster_id', 'proxy_home_work_final_y', 'day'])['stop_duration_s'].sum().to_frame().reset_index()     
clusterid_t_d_m_hw = clusterid_t_d_hw.groupby(['cluster_id', 'proxy_home_work_final_y'])['stop_duration_s'].median().to_frame().reset_index()         
clusterid_t_d_m_h = clusterid_t_d_m_hw.loc[(clusterid_t_d_m_hw['proxy_home_work_final_y'] == 'home')].copy()
clusterid_t_d_m_w = clusterid_t_d_m_hw.loc[(clusterid_t_d_m_hw['proxy_home_work_final_y'] == 'work')].copy()

print(clusterid_t_d_m_w.stop_duration_s.median()/60/60)# median of median daily time spent at cluster    
print(clusterid_t_d_m_h.stop_duration_s.median()/60/60) # median of median daily time spent at cluster    

#%%