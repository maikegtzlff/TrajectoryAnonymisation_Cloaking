#%%
import pandas as pd
import geopandas as gpd
import numpy as np
# set wd
os.chdir('H:/DataProcessing/MovementAnonymisation/')

#%%# load data
stop_segments_clustered_df = pd.read_csv('Output_280723/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg_stops_clustered.csv')

# add datetime
stop_segments_clustered_df['datetime_akl_tz_dt'] = pd.to_datetime(stop_segments_clustered_df['datetime_akl_tz']) 
print('currently no timezone assigned? ', stop_segments_clustered_df['datetime_akl_tz_dt'].dt.tz)
stop_segments_clustered_df['datetime_akl_tz_dt'] = stop_segments_clustered_df['datetime_akl_tz_dt'].dt.tz_convert('Pacific/Auckland')
print('currently no timezone assigned? ', stop_segments_clustered_df['datetime_akl_tz_dt'].dt.tz)
print(stop_segments_clustered_df.dtypes)

stop_segments_clustered_df.head()

#%% remove noise
stop_segments_clustered_df_nn = stop_segments_clustered_df.loc[stop_segments_clustered_df['cluster'] != -1].copy()
stop_segments_clustered_df_nn.cluster.min()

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
c_vistis_weekly.head()
# add information on frequency of visits to df
stop_segments_clustered_df_nn_freq = stop_segments_clustered_df_nn.merge(c_vistis_weekly, on='cluster_id')
print('keep all data points', len(stop_segments_clustered_df_nn) - len(stop_segments_clustered_df_nn_freq), 'expected 0')

#%%
# weekdays are from 0-4, weekend is 5 & 6
stop_segments_clustered_df_nn_freq['pot_loc'] = np.where(
                                        # conditions for potential work locations
                                        # must be a weekday
                                        (stop_segments_clustered_df_nn_freq['day']<5) & # 5 & 6 = saturaday and sunday
                                        # must be between 9 am and 5pm
                                        (stop_segments_clustered_df_nn_freq['hour'] >= 9) & (stop_segments_clustered_df_nn_freq['hour'] <= 17) &
                                        # any stop duration for work must be at least 30 minutes
                                        (stop_segments_clustered_df_nn_freq['stop_duration_s'] >= 1800) &
                                        # must have at least 3 visits to location a week - data sample is only for one week
                                        (stop_segments_clustered_df_nn_freq['n_weekly_visits'] >=3),
                                        # potential work location
                                        'work', 
                                        # conditions for home locations
                                        # must be between 8 pm and 4 am
                                        np.where((stop_segments_clustered_df_nn_freq['hour'] >= 20) | (stop_segments_clustered_df_nn_freq['hour'] <= 4),
                                        # potential home location
                                        'home',
                                        # otherwise not a potential home or work location
                                        'na'))
stop_segments_clustered_df_nn_freq.head()     

#%% per user, find cluster most time spent at for pot work and home location
#  aggregate the time spent at potential home/ work cluster 
# keep only one stay point representing the stop_id per cluster (stop_id is linked to stop length)
stop_segments_clustered_df_nn_freq_stopid = stop_segments_clustered_df_nn_freq.sort_values('stop_id').drop_duplicates(subset=['stop_id']) # keeps first occurance of stop_id
# get total time spent at cluster
c_time = stop_segments_clustered_df_nn_freq_stopid.groupby('cluster_id')['stop_duration_s'].sum().to_frame().reset_index()
c_time.rename(columns={'stop_duration_s': 'c_sum_stop_duration_s'}, inplace=True)

# add info on time spent at cluster to df
stop_segments_clustered_df_nn_freq_tc = stop_segments_clustered_df_nn_freq.merge(c_time, on='cluster_id')
print(len(stop_segments_clustered_df_nn_freq) - len(stop_segments_clustered_df_nn_freq_tc), 'expected 0')
stop_segments_clustered_df_nn_freq_tc



#%% assign home location based on most time spent at location
home_stops = stop_segments_clustered_df_nn_freq_tc.loc[stop_segments_clustered_df_nn_freq_tc['pot_loc']=='home']
home_max_stay = home_stops.groupby('uid')['c_sum_stop_duration_s'].max().to_frame().reset_index()
home_max_stay.rename(columns={'c_sum_stop_duration_s': 'home_max_stay'}, inplace=True)
# add aggregated time to df
home_stops_max_stay = home_stops.merge(home_max_stay, on='uid')
print(len(home_stops) - len(home_stops_max_stay), 'expected 0')

# final home allocation
home_stops_max_stay['home'] = np.where((home_stops_max_stay['c_sum_stop_duration_s'] == home_stops_max_stay['home_max_stay']), 'home', 'other')
print(home_stops_max_stay.groupby('uid')['home'].count().min() > 0, 'expected True') # every user has a home assigned
home_stops_max_stay



#%% assign work location based on most time spent at location
work_stops = stop_segments_clustered_df_nn_freq_tc.loc[stop_segments_clustered_df_nn_freq_tc['pot_loc']=='work']
work_max_stay = work_stops.groupby('uid')['c_sum_stop_duration_s'].max().to_frame().reset_index()
work_max_stay.rename(columns={'c_sum_stop_duration_s': 'work_max_stay'}, inplace=True)
# add aggregated time to df
work_stops_max_stay = work_stops.merge(work_max_stay, on='uid')
print(len(work_stops) - len(work_stops_max_stay), 'expected 0')

# final work allocation
work_stops_max_stay['work'] = np.where((work_stops_max_stay['c_sum_stop_duration_s'] == work_stops_max_stay['work_max_stay']), 'work', 'other')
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
print(len(stop_segments_clustered_df_nn_freq_tc))
print('number of points work related', len(work_stops_max_stay))
print('number of points home related', len(home_stops_max_stay))
print(len(work_stops_max_stay) + len(home_stops_max_stay))
print(len(workhomeloc))
print(workhomeloc.point_id.nunique())

#%% add home and work locations to df
workhomeloc_id = workhomeloc[['point_id', 'proxy_home_work']].copy()

stop_segments_clustered_workhome = stop_segments_clustered_df_nn_freq_tc.merge(workhomeloc_id, how='left', on='point_id')
print(len(stop_segments_clustered_df_nn_freq_tc) - len(stop_segments_clustered_workhome), 'expected 0 ')

stop_segments_clustered_workhome





#%%
# number of work and home locations assigned
cluster_proxy = stop_segments_clustered_workhome.groupby(['cluster_id', 'proxy_home_work'])['nzl'].count().to_frame().reset_index()
# some clusters have home and work assigned - i.e. cluster 0.0_05001957978e7d64c4c542c191feb5e9d5365a13: 2,023 stay points for home, 950 stay points for work
# each cluster should only have one function, therefore count should be 1
cluster_proxy_count = cluster_proxy.groupby('cluster_id')['proxy_home_work'].count().to_frame().reset_index()
# look at clusters with more than one function assigned
cluster_proxy_o1 = cluster_proxy_count.loc[cluster_proxy_count['proxy_home_work'] > 1].copy()
cluster_proxy_o1 # 89 clusters out of 547 have more than one function assigned

# list of clusters that need final assignment of work vs home location
cluster_proxy_o1_l = cluster_proxy_o1['cluster_id'].values.tolist()
cluster_proxy_o1_l

#%% look at cluster ids with two different proxies
cluster_proxy_o1_df = stop_segments_clustered_workhome[stop_segments_clustered_workhome['cluster_id'].isin(cluster_proxy_o1_l)]
cluster_proxy_o1_count = cluster_proxy_o1_df.groupby(['cluster_id', 'proxy_home_work'])['nzl'].count().to_frame().reset_index()

print(cluster_proxy_o1_count.cluster_id.nunique())
print(cluster_proxy_o1_count.proxy_home_work.unique())
cluster_proxy_o1_count 
#%%
cluster_proxy_o1_df['proxy_home_work_nnan'] = cluster_proxy_o1_df['proxy_home_work'].copy()
cluster_proxy_o1_df['proxy_home_work_nnan'] = cluster_proxy_o1_df['proxy_home_work_nnan'].fillna(-999)
cluster_proxy_o1_count_nnan = cluster_proxy_o1_df.groupby(['cluster_id', 'proxy_home_work_nnan'])['nzl'].count().to_frame().reset_index()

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
print(cluster_proxy_o1_count_nnan_s_p.groupby(['proxy_home_work_nnan'])['nzl'].count()) # mostly home locations, 2 work clusters
cluster_proxy_o1_count_nnan_s_p

#%% add final cluster home work allocation to df
cluster_proxy_final = cluster_proxy_o1_count_nnan_s_p[['cluster_id', 'proxy_home_work_nnan']].copy()
cluster_proxy_final.rename(columns={'proxy_home_work_nnan': 'proxy_home_work_final'}, inplace=True)

#%% not working 
stop_segments_clustered_workhome_final = stop_segments_clustered_workhome.merge(cluster_proxy_final, on='cluster_id')
print(len(stop_segments_clustered_workhome) - len(stop_segments_clustered_workhome_final), 'expected 0')
stop_segments_clustered_workhome
#%%
print(len(stop_segments_clustered_workhome))
print(stop_segments_clustered_workhome.cluster_id.nunique()) # same cluster id multiple times in df
#%% assign home/ work location based on lists
# split df in home and work
home_proxy_final = cluster_proxy_final.loc[cluster_proxy_final['proxy_home_work_final'] == 'home']
print(home_proxy_final.proxy_home_work_final.unique())
work_proxy_final = cluster_proxy_final.loc[cluster_proxy_final['proxy_home_work_final'] == 'work']
print(work_proxy_final.proxy_home_work_final.unique())

# create list for home and work
home_proxy_final_l = home_proxy_final['cluster_id'].values.tolist()
work_proxy_final_l = work_proxy_final['cluster_id'].values.tolist()

# assign cluster in final df to home or work
stop_segments_clustered_workhome['final_proxy_home_work'] = np.where(stop_segments_clustered_workhome['cluster_id'].isin(home_proxy_final_l),
    'home',
    np.where(stop_segments_clustered_workhome['cluster_id'].isin(work_proxy_final_l),
    'work',
    np.nan))
stop_segments_clustered_workhome

#%% save as csv
stop_segments_clustered_workhome.to_csv('Output_280723/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg_stops_clustered_workhome.csv', index=False)  

