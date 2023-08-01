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

#%% save as csv
stop_segments_clustered_workhome.to_csv('Output_280723/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg_stops_clustered_workhome.csv', index=False)  

