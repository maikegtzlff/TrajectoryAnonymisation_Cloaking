#%% load libraries and data
import pandas as pd
import numpy as np
import geopandas as gpd
import shapely as shp
import matplotlib.pyplot as plt
import datetime

#import movingpandas as mpd
#mpd.show_versions()

import skmob

from geopandas import GeoDataFrame, read_file
from shapely.geometry import Point, LineString, Polygon
from datetime import datetime, timedelta

import warnings
warnings.filterwarnings('ignore')


# set wd
os.chdir('H:/DataProcessing/MovementAnonymisation/')
#%% DESCRIPTIVE STATISTICS on noise filtered data
ftdf = pd.read_csv('Output_291123/A_1_8_03_top100_ftdf_150kmh_noisefiltered.csv')

#%% get radius of gyration - skmob
from skmob.measures.individual import radius_of_gyration # computes radius of gyration for each user in km
rg_df = radius_of_gyration(ftdf)
rg_df.head()

#%% add radius of gyration to df
ftdf_rg = ftdf.merge(rg_df)
ftdf_rg.rename(columns={'radius_of_gyration':'radius_of_gyration_u_km'}, errors='raise', inplace=True)
print('difference in data points after merging', len(ftdf)-len(ftdf_rg), 'expected 0')
ftdf_rg.head()

#%%
print(ftdf_rg.uid.nunique())
print(ftdf_rg.tid.nunique())
print(len(ftdf_rg))
#%% save to csv
ftdf_rg.to_csv('Output_291123/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg.csv', index=False)



#%% get other descriptive statitsics
#%% read data
ftdf_rg_df = pd.read_csv('Output_291123/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg.csv')

#%% get data points per user
print('Unique users in sample: ', ftdf_rg_df.uid.nunique()) # 100 users after noise filtering points over 150kmh
print('data points: ', len(ftdf_rg_df)) # 634,845
ftdf_count = ftdf_rg_df.groupby(['uid'])['uid'].count().to_frame()

print('min data points per user', ftdf_count.uid.min())
print('median data points per user', ftdf_count.uid.median())
print('max data points per user', ftdf_count.uid.max())

t_descr_pts = pd.DataFrame(np.array(  
                            [['min', ftdf_count.uid.min()], 
                            ['max', ftdf_count.uid.max()],
                            ['median', ftdf_count.uid.median()]]),
                columns=['traj_stats', 'data_points_u'])
t_descr_pts

#%% number of data points by user
ftdf_count.rename(columns={'uid': 'tpts_u'}, inplace=True)
ftdf_count.reset_index(inplace=True)

#%% number of data points by trajectory id
ftdf_count_t = ftdf_rg_df.groupby(['tid'])['tid'].count().to_frame()
print('Unique trajectories in sample: ', ftdf_count_t.tid.nunique()) # 100 users after noise filtering points over 150kmh
print('min data points per trajectory id', ftdf_count_t.tid.min())
print('median data points per trajectory id', ftdf_count_t.tid.median())
print('max data points per trajectory id', ftdf_count_t.tid.max())

ftdf_count_t.rename(columns={'tid': 'tpts_t'}, inplace=True)
ftdf_count_t.reset_index(inplace=True)
ftdf_count_t

#%% add info on trajectory points by user to df
ftdf_rg_ptsu = ftdf_rg_df.merge(ftdf_count)

print(len(ftdf_rg_df))
print(len(ftdf_count))
print(len(ftdf_rg_ptsu))
print(len(ftdf_rg_ptsu) == len(ftdf_rg_df)) # expect True

ftdf_rg_ptsu


#%% add info on trajectory points by tid to df
ftdf_rg_pts = ftdf_rg_ptsu.merge(ftdf_count_t, left_on='tid', right_on='tid')

print(len(ftdf_rg_pts))
print(len(ftdf_count_t))
print(len(ftdf_rg_pts))
print(len(ftdf_rg_pts) == len(ftdf_rg_df)) # expect True, no data points lost

ftdf_rg_pts

#%%
print(ftdf_rg_pts.uid.nunique())
print(ftdf_rg_pts.tid.nunique())
print(len(ftdf_rg_pts))
#%% save to csv
ftdf_rg_pts.to_csv('Output_291123/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg_npts.csv', index=False)


#%% get trajectory length - movingpandas
#%% load libraries and data
import pandas as pd
import numpy as np
import geopandas as gpd
import shapely as shp
import matplotlib.pyplot as plt
import datetime

import movingpandas as mpd
mpd.show_versions()

from geopandas import GeoDataFrame, read_file
from shapely.geometry import Point, LineString, Polygon
from datetime import datetime, timedelta

import warnings
warnings.filterwarnings('ignore')

# set wd
os.chdir('H:/DataProcessing/MovementAnonymisation/')

#%% read data
ftdf_rg_pts = pd.read_csv('Output_291123/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg_npts.csv')
print(ftdf_rg_pts.tid.nunique()) # 679

#%% data into movingpandas format
traj_collection = mpd.TrajectoryCollection(ftdf_rg_pts, 'tid', t='datetime_akl_tz', x='lng', y='lat')
# crs='epsg:4326' default
traj_collection # TrajectoryCollection with 679 trajectories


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
ftdf_rg_pts_si_tl = ftdf_rg_pts.merge(traj_collection_df, left_on='tid', right_on='tid')
print(len(ftdf_rg_pts_si_tl) == len(ftdf_rg_pts))
ftdf_rg_pts_si_tl

#%%
print(ftdf_rg_pts_si_tl.uid.nunique())
print(ftdf_rg_pts_si_tl.tid.nunique())
print(len(ftdf_rg_pts_si_tl))

#%% save to csv
ftdf_rg_pts_si_tl.to_csv('Output_291123/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg_npts_si_tl.csv', index=False)




#%% get min, max, median by trajectory
# only keep unique trajectory ids
traj_t = ftdf_rg_pts_si_tl.drop_duplicates(subset=['tid'])
print(len(traj_t) == len(traj_collection_df))
traj_t

# trajectory points
traj_t_tpts_d = pd.DataFrame(np.array(  
                            [['min', round(traj_t.tpts_t.min(), 1)], 
                            ['max', round(traj_t.tpts_t.max(), 1)],
                            ['median', round(traj_t.tpts_t.median(), 1)]],),
                columns=['traj_stats', 'tpts_t'])
print(traj_t_tpts_d)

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

# combine descriptive statitsics for all trajectories
traj_t_d = traj_t_tpts_d.merge(traj_t_si_d, left_on='traj_stats', right_on='traj_stats')
traj_t_d = traj_t_d.merge(traj_t_tl_d, left_on='traj_stats', right_on='traj_stats')

traj_t_d.to_csv('Output_291123/A_1_8_03_descstats_trajectories.csv', index=False)
traj_t_d


#%% get min, max, median by user
traj_u = traj_t.drop_duplicates(subset=['uid'])
print(len(traj_u) == (ftdf_rg_pts_si_tl.uid.nunique()))
traj_u
# radius of gyration by user
traj_u_rg_d = pd.DataFrame(np.array(  
                            [['min', round(traj_u.radius_of_gyration_u_km.min(), 1)], 
                            ['max', round(traj_u.radius_of_gyration_u_km.max(), 1)],
                            ['median', round(traj_u.radius_of_gyration_u_km.median(), 1)]],),
                columns=['traj_stats', 'radius_of_gyration_u_km'])
print(traj_u_rg_d)

# points by user
traj_u_tpts_u_d = pd.DataFrame(np.array(  
                            [['min', round(traj_u.tpts_u.min(), 1)], 
                            ['max', round(traj_u.tpts_u.max(), 1)],
                            ['median', round(traj_u.tpts_u.median(), 1)]],),
                columns=['traj_stats', 'tpts_u'])
print(traj_u_tpts_u_d)

traj_u_d = traj_u_rg_d.merge(traj_u_tpts_u_d, left_on='traj_stats', right_on='traj_stats')
traj_u_d

#%% sampling interval and trajectory length averages by user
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

#%% add to full df
ftdf_rg_pts_si_tl_d = ftdf_rg_pts_si_tl.merge(traj_t_min_max_median, left_on='uid', right_on='uid')
print(len(ftdf_rg_pts_si_tl_d) == len(ftdf_rg_pts_si_tl))

ftdf_rg_pts_si_tl_d.to_csv('Output_291123/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg_npts_si_tl_d.csv', index=False)

ftdf_rg_pts_si_tl_d


#%% CLASSIFY TRAJECTORY LENGTH AND SAMPLING INTERVALS
t = ftdf_rg_pts_si_tl_d.copy()
print(t.uid.nunique())
print(t.tid.nunique())
print(len(t))

#%% classify trajectory length
print(round(t.traj_length_km.min(), 3))
print(round(t.traj_length_km.median(), 2)) # 105 km
print(round(t.traj_length_km.max(), 2)) # 424 km
print(round(t.traj_length_km.std(), 2))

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
print(round(t.traj_sampling_s.min(), 3)) # 2
print(round(t.traj_sampling_s.median(), 2)) # 8
print(round(t.traj_sampling_s.max(), 2)) # 1308
print(round(t.traj_sampling_s.std(), 2)) # 30.77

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
t.to_csv('Output_291123/A_1_8_03_top100_ftdf_150kmh_noisefiltered_d.csv', index=False)

#%% REGULARITY METRIC (humobi)
