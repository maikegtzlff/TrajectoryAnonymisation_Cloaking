#%%
import pandas as pd
import numpy as np
# set wd
os.chdir('H:/DataProcessing/MovementAnonymisation/')

#%%# load data
stop_segments_clustered_workhome_df = pd.read_csv('Output_280723/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg_stops_clustered_workhome.csv')

# add datetime
stop_segments_clustered_workhome_df['datetime_akl_tz_dt'] = pd.to_datetime(stop_segments_clustered_workhome_df['datetime_akl_tz']) 
print('currently no timezone assigned? ', stop_segments_clustered_workhome_df['datetime_akl_tz_dt'].dt.tz)
stop_segments_clustered_workhome_df['datetime_akl_tz_dt'] = stop_segments_clustered_workhome_df['datetime_akl_tz_dt'].dt.tz_convert('Pacific/Auckland')
print('currently no timezone assigned? ', stop_segments_clustered_workhome_df['datetime_akl_tz_dt'].dt.tz)
print(stop_segments_clustered_workhome_df.dtypes)

stop_segments_clustered_workhome_df.head()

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
home_proxy_final = stop_segments_clustered_workhome_df.loc[stop_segments_clustered_workhome_df['final_proxy_home_work'] == 'home']
print(home_proxy_final['final_proxy_home_work'].unique())
work_proxy_final = stop_segments_clustered_workhome_df.loc[stop_segments_clustered_workhome_df['final_proxy_home_work'] == 'work']
print(work_proxy_final['final_proxy_home_work'].unique())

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
sigloc_t_sum = sigloc_t.groupby(['uid', 'cluster_id'])['c_sum_stop_duration_s'].sum().to_frame().reset_index()

# sort by user and weekly time spent at cluster
cluster_time = sigloc_t_sum.sort_values(['uid', 'c_sum_stop_duration_s'], ascending=[True, False])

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
print(len(sigloc_t5_t)) # 484, as expected, top 5 clusters only
print(len(sigloc_t5_f)) # 484, as expected, top 5 clusters
print(sigloc_t5_t['rank_time'].unique()) # expected ranks up to 5
print(sigloc_t5_f['rank_frequency'].unique()) # [1 2 3 4 5]
# same number of clusters as top 5 locations, but are they the same clusters?
cid_sigloc_t5_t = sigloc_t5_t.copy()
l_cid_sigloc_t5_f = sigloc_t5_f['cluster_id'].values.tolist()

cid_sigloc_t5_t['cid'] = np.where(cid_sigloc_t5_t['cluster_id'].isin(l_cid_sigloc_t5_f),
    'same',
    'different')

cid_sigloc_t5_t.groupby(by=['cid']).count() # 134 clusters are different

#%%
# join significant locations ranked by time and frequency
sigloc = sigloc_t5_t.merge(sigloc_t5_f,  how='outer', on=['cluster_id', 'uid'])
print(len(sigloc)) # 618 
print(len(sigloc) - len(sigloc_t5_t)) # 134 significant locations are different based on ranking method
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
print(sigloc.c_sum_stop_duration_s.min()/60) # in minutes
print(sigloc.c_sum_stop_duration_s.median()/60/60) # in hours
print(sigloc.c_sum_stop_duration_s.max()/60/60) # in hours


#%% join sig info to clutser df
# clean df
sigloc.drop(columns=['uid', 'c_sum_stop_duration_s', 'n_weekly_visits', 'cluster', 'home_work'], inplace=True)

# merge
print(len(stop_segments_clustered_workhome_df))
print(len(sigloc))
sigloc_stop_segments = stop_segments_clustered_workhome_df.merge(sigloc, how='left', on='cluster_id')
print(len(sigloc_stop_segments))
print(len(stop_segments_clustered_workhome_df) - len(sigloc_stop_segments), 'expected 0') 
sigloc_stop_segments
#%% save as csv
sigloc_stop_segments.to_csv('Output_280723/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg_stops_clustered_workhome_ranked.csv', index=False)  

#%% add info on stop segments to full df
# load data - full trajectories
t_df = pd.read_csv('Output_280723/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg.csv')
#%%
print(sigloc_stop_segments.point_id.nunique() - len(sigloc_stop_segments), 'expected 0, each point is unique')
print(len(t_df))
#%%
t_sigloc = t_df.merge(sigloc_stop_segments, how='left', on='point_id')
print(len(t_df))
print(len(t_sigloc))
print(len(t_df) - len(t_sigloc), 'expected 0')
t_sigloc