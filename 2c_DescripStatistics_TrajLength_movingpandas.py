#%% get trajectory length - movingpandas
#%% load libraries and data
import movingpandas as mpd
mpd.show_versions()

import pandas as pd
import geopandas as gpd
import numpy as np
# set wd
os.chdir('H:/DataProcessing/MovementAnonymisation/')

#%% read data
ftdf_df = pd.read_csv('Output_Cloaking_top100_alltime/A_1_8_03_top100_alltime_activeusers_ftdf_150kmh_noisefiltered.csv')
print(ftdf_df.tid.nunique()) # 7,297
#%% AttributeError: 'Index' object has no attribute 'tzinfo'
# datetime from unix timestamp
df = ftdf_df.copy()
df['datetime_gmt'] = pd.to_datetime(df['unix_timestamp'], unit='s') 
print('currently no timezone assigned: ', df['datetime_gmt'].dt.tz is None, 'expect True')
df['datetime_gmt_tz'] = df['datetime_gmt'].dt.tz_localize('UTC')
df['datetime_akl_tz'] = df['datetime_gmt_tz'].dt.tz_convert('Pacific/Auckland') # works, start and end time in local time
print('currently no timezone assigned? ', df['datetime_akl_tz'].dt.tz is None, 'expect False')
print(df.dtypes)
df.head()
#%% data into movingpandas format
traj_collection = mpd.TrajectoryCollection(df, 'tid', t='datetime_akl_tz', x='lng', y='lat')
# TimeZoneWarning: Time zone information dropped from trajectory. All dates and times will use local time. This is applied by doing df.tz_localize(None). To use UTC or a different time zone, convert and drop time zone information prior to trajectory creation.
# crs='epsg:4326' default
#%%
print('number of trajectroy ids the same? ', ftdf_df.tid.nunique() == len(traj_collection))
print('input number of trajectory ids: ', ftdf_df.tid.nunique())
print('number of tids lost: ', ftdf_df.tid.nunique() - len(traj_collection)) # 9 trajectory ids
traj_collection # TrajectoryCollection with 7,288  trajectories


#%% sampling interval and trajectory length
traj_collection_l = [] # empty list

for traj in traj_collection:
    tid = traj.df.tid.unique()[0]
    #print(tid)
    # "computed as the median time difference between consecutice rows in th the trajectory's df"
    # same result as t.df.timedelta.median()
    t_si = traj.get_sampling_interval()
    #print(t_si) 
    # "Length is calculated using CRS units, except if the CRS is geographic (e.g. EPSG:4326 WGS84) then length is calculated in meters."
    #print(traj.crs) # epsg:4326 -> length in m
    t_l_m = traj.get_length()
    #print(t_l_m)

    traj_collection_l.append((tid, t_si, t_l_m )) # save trajectory sampling interval and length to list

traj_collection_df = pd.DataFrame(traj_collection_l, columns=['tid', 't_si' , 't_l_m'])
traj_collection_df


#%% tidy up df
# sampling interval to seconds
traj_collection_df['traj_sampling_s'] = traj_collection_df['t_si'] /np.timedelta64(1,'s')
# trajectory length to km
traj_collection_df['traj_length_km'] = traj_collection_df['t_l_m'] / 1000
traj_collection_df

#%% add sampling rate and trajectory length to full df
ftdf_df_si_tl = ftdf_df.merge(traj_collection_df, left_on='tid', right_on='tid')
print(len(ftdf_df_si_tl) == len(ftdf_df))
ftdf_df_si_tl

#%%
print(ftdf_df_si_tl.uid.nunique())
print(ftdf_df_si_tl.tid.nunique())
print(len(ftdf_df_si_tl))

#%% save to csv
ftdf_df_si_tl.to_csv('Output_Cloaking_top100_alltime/metrics/bytid/A_1_8_03_top100_alltime_activeusers_ftdf_150kmh_noisefiltered_samplinginterval_trajectorylength.csv', index=False)




#%% get min, max, median by trajectory
# get trajectory points
tp = ftdf_df_si_tl.groupby('tid')['point_id'].count()
tp_df = tp.to_frame().reset_index()
tp_df.rename(columns={'point_id':'n_tid_points'}, errors='raise', inplace=True)

# only keep unique trajectory ids
traj_t = ftdf_df_si_tl.drop_duplicates(subset=['tid'])
print(len(traj_t) == len(traj_collection_df))

# sampling interval
traj_t_si_d = pd.DataFrame(np.array(  
                            [['min', round(traj_t.traj_sampling_s.min(), 1)], 
                            ['max', round(traj_t.traj_sampling_s.max(), 1)],
                            ['median', round(traj_t.traj_sampling_s.median(), 1)]],),
                columns=['traj_stats', 't_si_s'])
print(traj_t_si_d)

# trajectory length
traj_t_tl_d = pd.DataFrame(np.array(  
                            [['min', round(traj_t.traj_length_km.min(), 3)], 
                            ['max', round(traj_t.traj_length_km.max(), 1)],
                            ['median', round(traj_t.traj_length_km.median(), 1)]],),
                columns=['traj_stats', 't_l_km'])
print(traj_t_tl_d)

# points by trajectory
traj_t_n_tp = pd.DataFrame(np.array(  
                            [['min', round(tp_df.n_tid_points.min(), 3)], 
                            ['max', round(tp_df.n_tid_points.max(), 1)],
                            ['median', round(tp_df.n_tid_points.median(), 1)]],),
                columns=['traj_stats', 't_n_tp'])
print(traj_t_n_tp)

# combine descriptive statitsics for all trajectories
traj_t_d = traj_t_n_tp.merge(traj_t_si_d, left_on='traj_stats', right_on='traj_stats')
traj_t_d = traj_t_d.merge(traj_t_tl_d, left_on='traj_stats', right_on='traj_stats')
traj_t_d
#%%
traj_t_d.to_csv('Output_Cloaking_top100_alltime/metrics/bytid/A_1_8_03_top100_alltime_activeusers_ftdf_150kmh_noisefiltered_samplinginterval_trajectorylength_medianByTid.csv', index=False)
traj_t_d


#%% get min, max, median by user
# sampling interval and trajectory length averages by user
# minimum per user
traj_t_min = traj_t.groupby(['uid'])['traj_sampling_s', 'traj_length_km'].min().reset_index()
traj_t_min.rename(columns={'traj_sampling_s':'u_min_traj_sampling_s'}, errors='raise', inplace=True)
traj_t_min.rename(columns={'traj_length_km':'u_min_traj_length_km'}, errors='raise', inplace=True)
print(traj_t_min.head())

# maximum per user
traj_t_max = traj_t.groupby(['uid'])['traj_sampling_s', 'traj_length_km'].max().reset_index() 
traj_t_max.rename(columns={'traj_sampling_s':'u_max_traj_sampling_s'}, errors='raise', inplace=True)
traj_t_max.rename(columns={'traj_length_km':'u_max_traj_length_km'}, errors='raise', inplace=True)
print(traj_t_max.head())

# combine min and max df
traj_t_min_max = traj_t_min.merge(traj_t_max, left_on='uid', right_on='uid')
print(traj_t_min_max.head())

# median per user
traj_t_median = traj_t.groupby(['uid'])['traj_sampling_s', 'traj_length_km'].median().reset_index() 
traj_t_median.rename(columns={'traj_sampling_s':'u_median_traj_sampling_s'}, errors='raise', inplace=True)
traj_t_median.rename(columns={'traj_length_km':'u_median_traj_length_km'}, errors='raise', inplace=True)
print(traj_t_median.head())

# combine min, max, and median df
traj_t_min_max_median = traj_t_min_max.merge(traj_t_median, left_on='uid', right_on='uid')
traj_t_min_max_median
#%%
traj_t_min_max_median.to_csv('Output_Cloaking_top100_alltime/metrics/byuid/A_1_8_03_top100_alltime_activeusers_ftdf_150kmh_noisefiltered_samplinginterval_trajectorylength_medianByUser.csv', index=False)

#%% add to full df
ftdf_df_si_tl_d = ftdf_df_si_tl.merge(traj_t_min_max_median, left_on='uid', right_on='uid')
print(len(ftdf_df_si_tl_d) == len(ftdf_df_si_tl))
ftdf_df_si_tl_d
#%%
ftdf_df_si_tl_d.to_csv('Output_Cloaking_top100_alltime/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg_npts_si_tl_d.csv', index=False)




#%% CLASSIFY TRAJECTORY LENGTH AND SAMPLING INTERVALS
t = ftdf_df_si_tl_d.copy()
print(t.uid.nunique())
print(t.tid.nunique())
print(len(t))

#%% classify trajectory length
import matplotlib.pyplot as plt

print(round(t.traj_length_km.min(), 3)) # 0 km
print(round(t.traj_length_km.median(), 2)) # 82 km
print(round(t.traj_length_km.max(), 2)) # 1620 km
print(round(t.traj_length_km.std(), 2))# 111 km

plt.hist(t['traj_length_km'])
plt.axvline(t['traj_length_km'].median(), color='k', linestyle='dashed', linewidth=1)
min_ylim, max_ylim = plt.ylim()
plt.text(t['traj_length_km'].median()*1.1, max_ylim*0.9, 'Median: {:.2f}'.format(t['traj_length_km'].median()))
plt.xlabel('trajectory length in km')
plt.ylabel('count')
plt.show() 

#%%
t['tid_traj_length_km_u105km'] = np.where(t['traj_length_km']<105, True, False)
t['tid_traj_length_km_u50km'] = np.where(t['traj_length_km']<50, True, False)
t['tid_traj_length_km_u25km'] = np.where(t['traj_length_km']<25, True, False)
t['tid_traj_length_km_u10km'] = np.where(t['traj_length_km']<10, True, False)
t['tid_traj_length_km_u5km'] = np.where(t['traj_length_km']<5, True, False)
t['tid_traj_length_km_u1km'] = np.where(t['traj_length_km']<1, True, False)


#%% classify sampling rates into over and under 60 seconds
print(round(t.traj_sampling_s.min(), 3)) # 1
print(round(t.traj_sampling_s.median(), 2)) # 9
print(round(t.traj_sampling_s.max(), 2)) # 13243
print(round(t.traj_sampling_s.std(), 2)) # 112.3

plt.hist(t['traj_sampling_s'])

plt.axvline(t['traj_sampling_s'].median(), color='k', linestyle='dashed', linewidth=1)
min_ylim, max_ylim = plt.ylim()
plt.text(t['traj_sampling_s'].median()*1.25, max_ylim*0.96, 'Median: {:.2f}'.format(t['traj_sampling_s'].median()))
plt.xlabel('trajectory sampling rate in seconds')
plt.ylabel('count')
plt.show() 

#%%
t['tid_sampling_rate_u60s'] = np.where(t['traj_sampling_s']<60, True, False)
t['tid_sampling_rate_u30s'] = np.where(t['traj_sampling_s']<30, True, False)
t['tid_sampling_rate_u10s'] = np.where(t['traj_sampling_s']<10, True, False)
t['tid_sampling_rate_u5s'] = np.where(t['traj_sampling_s']<5, True, False)

t.groupby(['tid_sampling_rate_u60s'])['tid'].count()


#%%
t.to_csv('Output_Cloaking_top100_alltime/A_1_8_03_top100_ftdf_150kmh_noisefiltered_desc.csv', index=False)


#%% read other metrics
metrics_scikit_humobi = pd.read_csv('Output_Cloaking_top100_alltime/metrics/byuid/A_1_8_03_top100_alltime_activeusers_ftdf_150kmh_noisefiltered_metrics.csv')

metrics_scikit_humobi.drop(columns=['tpts_t'], inplace=True)
metrics_scikit_humobi.rename(columns= {'CenterOfMass':'u_CenterOfMass', 'radius_of_gyration_u_km':'u_radius_of_gyration_km', 'tpts_u':'u_tpts', 'stationarity':'u_stationarity', 'regularity':'u_regularity'}, inplace=True)
metrics_scikit_humobi.head()

#%% median sampling rate and trajectroy length by user
u_ftdf_df_si_tl_d = ftdf_df_si_tl_d.drop_duplicates(subset='uid')
u_ftdf_df_si_tl_si_lkm = u_ftdf_df_si_tl_d[['uid', 'u_median_traj_sampling_s', 'u_median_traj_length_km']].copy().reset_index(drop=True)
u_ftdf_df_si_tl_si_lkm
#%% same results
ut = ftdf_df_si_tl_d.groupby(['uid', 'tid'])['traj_sampling_s', 'traj_length_km'].median().reset_index()
u_si_tl = ut.groupby('uid')['traj_sampling_s', 'traj_length_km'].median().reset_index()
u_si_tl.rename(columns= {'traj_sampling_s':'u_median_traj_sampling_s', 'traj_length_km':'u_median_traj_length_km'}, inplace=True)
u_si_tl

#%% combine metrics - by user: add to rog, total points by user, center of mass, stationary, and regularity info
user_metrics = metrics_scikit_humobi.merge(u_si_tl, on='uid')
user_metrics
#%%
user_metrics.to_csv('Output_Cloaking_top100_alltime/metrics/byuid/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rog_npts_mc_stat_reg_si_tl.csv', index=False)
