#%%
import pandas as pd
import geopandas as gpd
import numpy as np
# set wd
#os.chdir('H:/DataProcessing/MovementAnonymisation/')
os.chdir('/Users/maikegatzlaff/Library/CloudStorage/OneDrive-TheUniversityofAuckland/DataProcessing/MovementAnonymisation/Cloaking_top100_alltime/')

from datetime import date, datetime, timedelta
todaydate=date.today()
today = todaydate.strftime("%b-%d-%Y")


#%%# load data
stop_segments_clustered_df = pd.read_csv('Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_stop_segments_clustered_centroids_u100k_Mar-28-2024.csv')

#%% add datetime from unix timestamp
stop_segments_clustered_df['datetime_gmt'] = pd.to_datetime(stop_segments_clustered_df['unix_timestamp'], unit='s') 
print('currently no timezone assigned: ', stop_segments_clustered_df['datetime_gmt'].dt.tz is None, 'expect True')
stop_segments_clustered_df['datetime_gmt_tz'] = stop_segments_clustered_df['datetime_gmt'].dt.tz_localize('UTC')
stop_segments_clustered_df['datetime_akl_tz'] = stop_segments_clustered_df['datetime_gmt_tz'].dt.tz_convert('Pacific/Auckland') # works, start and end time in local time
print('currently no timezone assigned? ', stop_segments_clustered_df['datetime_akl_tz'].dt.tz is None, 'expect False')
print(stop_segments_clustered_df.dtypes)
stop_segments_clustered_df.head()

#%%
print(len(stop_segments_clustered_df))
print(stop_segments_clustered_df.uid.nunique())
print(stop_segments_clustered_df.tid.nunique())



#%% look at locations as stop, i.e., not the number of stay segments building a cluster, but the unique stop_segment_ids in a cluster
# as we are interested in the frequency of visits to a location
cluster_stops = stop_segments_clustered_df.drop_duplicates(subset=['stop_id'])
print(len(stop_segments_clustered_df)) # 1,029,003 stop segments
print(len(cluster_stops)) # 5,6091 stops
cluster_stops.head()

#%% remove noise
print(cluster_stops.cluster.min())
cluster_stops_nn = cluster_stops.loc[cluster_stops['cluster'] != -1].copy()
print(cluster_stops_nn.cluster.min())
print('number of noisy clusters removed: ', len(cluster_stops) - len(cluster_stops_nn)) # 1,532
#%%
print(len(cluster_stops_nn))
print(cluster_stops_nn.uid.nunique())
print(cluster_stops_nn.tid.nunique())


#%% Average number of stops (per user? Per day?) to show that deleting a few should not have a big impact
cluster_stops_nn.stop_duration_sec.median()/60 # average stop time in minutes
#%%
cluster_stops_nn.stop_duration_sec.min() # 180 seconds




#%%
# NO moving window of 28 days 
# Luchini et al. (2021): "for each user i and stop si(t) in a day t, we aggregate the time spent in t-14,t+14 days into two buckets:
# potential residential time: we sum the time between 8pm and 4 am spent in stop si
# potential work time: we sum the weekday time between 9am and 5pm spent in stop s.
# we assume that a work day should last at least 30 minutes and have a frequency of 5 visits per week"



#%% proxy for work location - frequency of visits during weekdays (min 3 days a week for work)
# calculate average number of weekly visits to cluster (i.e., stop location)
# utilise week and year information of stop locations to count by week
cluster_stops_nn['Year_WeekNr']
#%%

# add hour and weekday information to stop segments to calculate proxy location for work time
# make date a datetime value
cluster_stops_nn['date'] = pd.to_datetime(cluster_stops_nn['date']) 
print(cluster_stops_nn.dtypes)
cluster_stops_nn['day'] = cluster_stops_nn['date'].dt.weekday # where Monday is 0 and Sunday is 7

cluster_stops_nn['stop_start'] = pd.to_datetime(cluster_stops_nn['stop_start']) 
cluster_stops_nn['hour_stop_start'] = cluster_stops_nn['stop_start'].dt.hour
cluster_stops_nn.head()
# daily 
cluster_stops_nn['year_week_day'] = cluster_stops_nn['Year_WeekNr'].astype('str') + '::' + cluster_stops_nn['day'].astype('str')
cluster_stops_nn.head()



#%% ###
print(len(cluster_stops_nn) == cluster_stops_nn.stop_id.nunique(), 'True, info on stop duration etc only once, no duplicates')

#%% number of clusters by user
cluster_stops_nn.groupby(['uid'])['cluster_id'].nunique()




#%% PROXY FOR WORK
# min 3 visits a week, during weekdays
# frequency of weekly visits to a stop location - WEEKDAYS and WEEKENDS
cluster_stops_nn['WeekendWeekday'] = np.where(cluster_stops_nn['day'] >=5, 'weekend', 'weekday')
cluster_stops_nn_freq = cluster_stops_nn.groupby(['uid','cluster_id', 'Year_WeekNr', 'WeekendWeekday'])['stop_id'].count().reset_index()
cluster_stops_nn_freq

# get median number of visits to cluster
cluster_stops_nn_freq_median = cluster_stops_nn_freq.groupby(['uid', 'cluster_id', 'WeekendWeekday'])['stop_id'].median().reset_index()
cluster_stops_nn_freq_median.rename(columns={'stop_id' : 'median_weekly_visits'}, inplace=True)

# min 3 visits during the week
cluster_stops_nn_freq_median['min3'] = np.where(cluster_stops_nn_freq_median['median_weekly_visits'] >=3, True, False)
cluster_stops_nn_freq_median

#%% clusters to keep for potential work location
#drop info on weekend as only interested in weekdays for work
cluster_stops_nn_freq_median_weekday = cluster_stops_nn_freq_median.loc[cluster_stops_nn_freq_median['WeekendWeekday'] == 'weekday'].copy()
cluster_stops_nn_freq_median_weekday

# min 3 visits per week
cluster_stops_nn_freq_median_weekday_min3 = cluster_stops_nn_freq_median_weekday.loc[cluster_stops_nn_freq_median_weekday['min3'] == True].copy()
cluster_stops_nn_freq_median_weekday_min3

#%% clean datafroame
# drop uid, weekendweekday and min3 columns
cluster_stops_nn_freq_median_weekday_min3_r = cluster_stops_nn_freq_median_weekday_min3[['cluster_id', 'median_weekly_visits']].copy()
cluster_stops_nn_freq_median_weekday_min3_r.rename(columns={'median_weekly_visits':'median_weekly_visits_weekdays'}, inplace=True)
cluster_stops_nn_freq_median_weekday_min3_r
#%%
# reduce clusters to potential work locations / join info 
pot_work = cluster_stops_nn.merge(cluster_stops_nn_freq_median_weekday_min3_r, on='cluster_id', how='right')
pot_work

#%% make sure to only look at workdays
pot_work_weekdays = pot_work.loc[pot_work['WeekendWeekday'] == 'weekday']
pot_work_weekdays
#%% we assume that a work day should last at least 30 minutes daily (1800 seconds) and within working hours 9 to 17
# within working hours
pot_work_a9 = pot_work_weekdays.loc[(pot_work['hour_stop_start']>=9) & (pot_work['hour_stop_start']<=17)].copy()
pot_work_a9
#%% get stop time of at least 30 minutes = 1800 seconds
pot_work_a9_o30 = pot_work_a9.loc[pot_work_a9['stop_duration_sec'] >= 1800]
print(pot_work_a9_o30.stop_id.nunique() == len(pot_work_a9_o30), 'expectedt True') # one stop id per cluster
pot_work_a9_o30
###

#%% daily time spent at location
pot_work_a9_o3_dailytotal = pot_work_a9_o30.groupby(['cluster_id','date'])['stop_duration_sec'].sum().to_frame().reset_index() 
pot_work_a9_o3_dailytotal.rename(columns={'stop_duration_sec': 'stop_duration_s_sum_daily_weekday'}, inplace=True)
pot_work_a9_o3_dailytotal
#%%  weekly time spent at potential work cluster
# get year and week 
pot_work_a9_o3_dailytotal['Year_WeekNr'] = pot_work_a9_o3_dailytotal['date'].dt.isocalendar().year.astype('str') + '_' + pot_work_a9_o3_dailytotal['date'].dt.isocalendar().week.astype('str')
pot_work_a9_o3_dailytotal

#%% weekly time spent at cluster
pot_work_a9_o3_weeklytotal = pot_work_a9_o3_dailytotal.groupby(['cluster_id','Year_WeekNr'])['stop_duration_s_sum_daily_weekday'].sum().to_frame().reset_index() 
pot_work_a9_o3_weeklytotal.rename(columns={'stop_duration_s_sum_daily_weekday': 'stop_duration_s_sum_weekly_weekday'}, inplace=True)
print('min time spent at cluster during the week:', pot_work_a9_o3_weeklytotal.stop_duration_s_sum_weekly_weekday.min()) #1801.0 seconds
print('max time spent at cluster during the week:', pot_work_a9_o3_weeklytotal.stop_duration_s_sum_weekly_weekday.max()) #236999.0 seconds
pot_work_a9_o3_weeklytotal
#%%
# weekly average
pot_work_a9_o3_weeklymedian = pot_work_a9_o3_weeklytotal.groupby(['cluster_id'])['stop_duration_s_sum_weekly_weekday'].median().to_frame().reset_index()
pot_work_a9_o3_weeklymedian.head() # median time spent at cluster during a week (in seconds)

#%% work proxy per user: cluster most time spent in and at least 3 visits a week of more than 30 minutes
# allocate work_proxy by user, based on most time spent at cluster
# add uid
pot_work_a9_o3_weeklymedian['uid'] = pot_work_a9_o3_weeklymedian['cluster_id'].str.split('_').str[0]
# find cluster max time spent at
work_proxies_max_cluster = pot_work_a9_o3_weeklymedian.loc[pot_work_a9_o3_weeklymedian.groupby('uid')['stop_duration_s_sum_weekly_weekday'].transform(max) == pot_work_a9_o3_weeklymedian['stop_duration_s_sum_weekly_weekday']]
work_proxies_max_cluster['work_proxy'] = True
print(work_proxies_max_cluster.uid.nunique(), 'expected 22, one work proxy per user')
work_proxies_max_cluster








#%% home proxy allocation - potential residential time: we sum the time between 8pm and 4 am spent in stop si
# calculate sum of time spent between 8pm and 4am at cluster
cluster_stops_nn_20to4 = cluster_stops_nn.loc[(cluster_stops_nn['hour_stop_start'] >= 20 ) | (cluster_stops_nn['hour_stop_start'] <= 4 )].copy() # interested in hour - between 20 and 4am (inclusive)
print(cluster_stops_nn_20to4['hour_stop_start'].min())
print(cluster_stops_nn_20to4['hour_stop_start'].max())
print(cluster_stops_nn_20to4['hour_stop_start'].unique())
cluster_stops_nn_20to4
#%%
cluster_stops_nn_20to4_weekly = cluster_stops_nn_20to4.groupby(['cluster_id','Year_WeekNr'])['stop_duration_sec'].sum().to_frame().reset_index() 
cluster_stops_nn_20to4_weekly.rename(columns={'stop_duration_sec': 'stop_duration_s_sum_weekly'}, inplace=True)

print('min time spent at cluster:', cluster_stops_nn_20to4_weekly.stop_duration_s_sum_weekly.min()) #1469 seconds
print('max time spent at cluster:', cluster_stops_nn_20to4_weekly.stop_duration_s_sum_weekly.max()) #9922263 seconds
# weekly average
cluster_stops_nn_20to4_weekly_median = cluster_stops_nn_20to4_weekly.groupby(['cluster_id'])['stop_duration_s_sum_weekly'].median().to_frame().reset_index()
cluster_stops_nn_20to4_weekly_median.head()

#%% find cluster where user spends most time between 8pm and 4am
# add uid
cluster_stops_nn_20to4_weekly_median['uid'] = cluster_stops_nn_20to4_weekly_median['cluster_id'].str.split('_').str[0]
# max time spent at cluster by user
home_proxy = cluster_stops_nn_20to4_weekly_median.loc[cluster_stops_nn_20to4_weekly_median.groupby('uid')['stop_duration_s_sum_weekly'].transform(max) == cluster_stops_nn_20to4_weekly_median['stop_duration_s_sum_weekly']]
print(len(home_proxy)) # 22, same as number of users
home_proxy['home_proxy'] = True
home_proxy.drop(columns=['uid','stop_duration_s_sum_weekly'], inplace=True)
home_proxy




#%% combine home and work prixies into one df 
work_proxies_max_cluster.drop(columns=['stop_duration_s_sum_weekly_weekday', 'uid'], inplace=True)
work_proxies_max_cluster.head()

#%%
cluster_proxies = work_proxies_max_cluster.merge(home_proxy, on = ['cluster_id'], how = 'outer')
print(len(cluster_proxies))
print(cluster_proxies.cluster_id.nunique())
cluster_proxies
#%%
cluster_proxies['proxy'] = np.where((cluster_proxies['work_proxy'] == True) & (cluster_proxies['home_proxy'] == True),
                                    "WorkHome", np.where(cluster_proxies['work_proxy'] == True, 'work',
                                             np.where(cluster_proxies['home_proxy'] == True, 'home', 999)
                                             )
                                    )
cluster_proxies.drop(columns=['work_proxy', 'home_proxy'], inplace=True)
cluster_proxies
#%%
# add uid
cluster_proxies['uid'] = cluster_proxies['cluster_id'].str.split('_').str[0]
print(cluster_proxies.uid.nunique()) # 22, each user has home and work proxy assigned
# drop uid
cluster_proxies.drop(columns=['uid'], inplace=True)
cluster_proxies

#%% add info on on proxies to df
cluster_stops_nn_proxies = cluster_stops_nn.merge(cluster_proxies, on='cluster_id', how='outer')
print(len(cluster_stops_nn) - len(cluster_stops_nn_proxies), 'expected 0')
cluster_stops_nn_proxies


#%% save as csv
cluster_stops_nn_proxies.to_csv(f'Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_stop_segments_clustered_centroids_u100k_workhome_nn_{today}.csv', index=False)  
print(f'Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_stop_segments_clustered_centroids_u100k_workhome_nn_{today}.csv')