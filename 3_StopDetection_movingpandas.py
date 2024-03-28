#%% stop detection - movingpandas
#%% load libraries and data
import movingpandas as mpd
mpd.show_versions()

import pandas as pd
import geopandas as gpd
import folium
import numpy as np
from datetime import date, datetime, timedelta
todaydate=date.today()
today = todaydate.strftime("%b-%d-%Y")


# set wd
#os.chdir('H:/DataProcessing/MovementAnonymisation/')
os.chdir('/Users/maikegatzlaff/Library/CloudStorage/OneDrive-TheUniversityofAuckland/DataProcessing/MovementAnonymisation/Cloaking_top100_alltime/')


#%% read data
#ftdf_df = pd.read_csv('Output_Cloaking_top100_alltime/A_1_8_03_top100_alltime_activeusers_ftdf_150kmh_noisefiltered.csv')
t_2193_sig_desc = pd.read_csv('Output_Cloaking_top100_alltime/stops/clustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_significantLocations_incrawcharacteristics.csv')  
#%%
t = t_2193_sig_desc[['uid', 'tid','lat', 'lng', 'unix_timestamp', 'date', 'Year_WeekNr']].copy()
t

#%% AttributeError: 'Index' object has no attribute 'tzinfo'
# datetime from unix timestamp
t['datetime_gmt'] = pd.to_datetime(t['unix_timestamp'], unit='s') 
print('currently no timezone assigned: ', t['datetime_gmt'].dt.tz is None, 'expect True')
t['datetime_gmt_tz'] = t['datetime_gmt'].dt.tz_localize('UTC')
t['datetime_akl_tz'] = t['datetime_gmt_tz'].dt.tz_convert('Pacific/Auckland')
t.dtypes


#%% data into movingpandas format
traj_collection = mpd.TrajectoryCollection(t, 'tid', t='datetime_akl_tz', x='lng', y='lat')
# TimeZoneWarning: Time zone information dropped from trajectory. All dates and times will use local time. This is applied by doing df.tz_localize(None). To use UTC or a different time zone, convert and drop time zone information prior to trajectory creation.
# crs='epsg:4326' default
traj_collection

#%% checking datetimes
my_traj_raw = traj_collection.trajectories[2] # Trajectory 20190717_6de38e429e314e246d7914531e45f7e32864a863 (2019-07-16 13:39:56 to 2019-07-16 23:59:58)
print(my_traj_raw)
my_traj_raw_gdf = my_traj_raw.to_point_gdf().reset_index()
t_my_traj = t.loc[t['tid'] == '20190716_6de38e429e314e246d7914531e45f7e32864a863'] 
print(t_my_traj.datetime_akl_tz.min()) # same as my_taj start and end times
print(t_my_traj.datetime_akl_tz.max())
print(my_traj_raw_gdf.datetime_akl_tz.min()) # same as my_taj start and end times
print(my_traj_raw_gdf.datetime_akl_tz.max())

my_traj_raw_gdf.dtypes # still has time zone attached...

# TypeError: Object of type Timestamp is not JSON serializable
my_traj_raw_gdf['datetime_akl_tz'] = my_traj_raw_gdf['datetime_akl_tz'].astype(str)
my_traj_raw_gdf['datetime_gmt'] = my_traj_raw_gdf['datetime_gmt'].astype(str)
my_traj_raw_gdf['datetime_gmt_tz'] = my_traj_raw_gdf['datetime_gmt_tz'].astype(str)
m = my_traj_raw_gdf.explore(color='black', name='raw')
folium.LayerControl().add_to(m)
m
#%% 1. STOP EVENTS DETECTION 
# does not work if skmob is installed in the same environment (Geopy.point - Value Error: Latitude must be in the [-90;90] range) - not on mac

stay_lenght_s = 180 # Brauer et al. (2023)
stay_diameter_m = 65 # Lucchini et al. (2021)

# detector = mpd.TrajectoryStopDetector(traj_collection)
# default: n_threads = 1, but 4 should be faster
detector = mpd.TrajectoryStopDetector(traj_collection)#, n_threads=4)

# interested in all trajectory points that belong to a stop. not interested in creating a point that represents this stop (get_stop_points function)
stop_segments= detector.get_stop_segments(min_duration=timedelta(seconds=stay_lenght_s), max_diameter=stay_diameter_m)
len(stop_segments) # trajectory collection with 56,091 trajectories

#%%
type(stop_segments) # trajectory collection - one trajectory per stop segment
#%%
my_traj = stop_segments.trajectories[0].to_point_gdf().reset_index()
print(my_traj.tid.unique())
print(len(my_traj))

# TypeError: Object of type Timestamp is not JSON serializable
my_traj['datetime_akl_tz'] = my_traj['datetime_akl_tz'].astype(str)
my_traj['datetime_gmt'] = my_traj['datetime_gmt'].astype(str)
my_traj['datetime_gmt_tz'] = my_traj['datetime_gmt_tz'].astype(str)
my_traj.explore()

#%%
print(my_traj_raw_gdf.tid.unique()[0]) # raw tid: 20190717_6de38e429e314e246d7914531e45f7e32864a863

my_traj2 = stop_segments.trajectories[2].to_point_gdf().reset_index()
print(my_traj2.tid.unique())
print(len(my_traj2))

# TypeError: Object of type Timestamp is not JSON serializable
my_traj2['datetime_akl_tz'] = my_traj2['datetime_akl_tz'].astype(str)
my_traj2['datetime_gmt'] = my_traj2['datetime_gmt'].astype(str)
my_traj2['datetime_gmt_tz'] = my_traj2['datetime_gmt_tz'].astype(str)


m = my_traj_raw_gdf.explore(color='black', name='raw')
m = my_traj.explore(m=m, name='stops 1')
m = my_traj2.explore(m=m, color = 'red', name = 'stops 2')

folium.LayerControl().add_to(m)
m



#%% adding stop_id and start and end time to identified stop points
stopsegments_list = [] # empty list to store df

for i in range(len(stop_segments)):
    print(i)
    t_stop_segments = stop_segments.trajectories[i].to_point_gdf().reset_index()
    # add stop start and end time
    print('stop_start ', t_stop_segments['datetime_akl_tz'].min())
    print('stop_end ', t_stop_segments['datetime_akl_tz'].max())

    t_stop_segments['stop_start'] = t_stop_segments['datetime_akl_tz'].min()
    t_stop_segments['stop_end'] = t_stop_segments['datetime_akl_tz'].max()

    # add stop_id
    # strip whitespace
    # replace:
    t_stop_segments['startstr'] = t_stop_segments['stop_start'].astype(str).str.replace(' ','-')
    t_stop_segments['startstr'] = t_stop_segments['startstr'].astype(str).str.replace(':','-')
    t_stop_segments['endstr'] = t_stop_segments['stop_end'].astype(str).str.replace(' ','-')
    t_stop_segments['endstr'] = t_stop_segments['endstr'].astype(str).str.replace(':','-')
    t_stop_segments['startend'] = t_stop_segments['startstr'] + '_' + t_stop_segments['endstr']
    t_stop_segments['stop_id'] = t_stop_segments['tid'] + '_' + t_stop_segments['startend']

    # append to list
    stopsegments_list.append(t_stop_segments)


# concat
stopsegments_id_gdf = pd.concat(stopsegments_list)

# drop unwanted columns
stopsegments_id_gdf.drop(columns = ['startstr', 'endstr', 'startend'], inplace=True)

#calculate time spent at stop
stopsegments_id_gdf['stop_duration'] = stopsegments_id_gdf['stop_end'] - stopsegments_id_gdf['stop_start']
stopsegments_id_gdf['stop_duration_sec'] = stopsegments_id_gdf['stop_duration'] / np.timedelta64(1,'s')
stopsegments_id_gdf.head()

#%%
print('min stop duration: ',stopsegments_id_gdf.stop_duration.min())
print('max stop duration: ',stopsegments_id_gdf.stop_duration.max()) # 23h 58 minutes

#%% median stop duration
# one point representing a stop
stops_id_gdf = stopsegments_id_gdf.drop_duplicates(subset='stop_id')
stops_id_gdf.stop_duration.median() # 00:23:14

#%%
print(len(stop_segments)) # trajectory collection with 56,091 trajectories
print(stopsegments_id_gdf.stop_id.nunique())
print('number of stop locations is the same as number of unique stop ids: ', len(stop_segments) == stopsegments_id_gdf.stop_id.nunique())

#%% add lat lng to stops
stopsegments_id_gdf['lat'] = stopsegments_id_gdf['geometry'].y
stopsegments_id_gdf['lng'] = stopsegments_id_gdf['geometry'].x
stopsegments_id_gdf.head()

#%% save to csv
stopsegments_id_gdf.to_csv(f'Output_Cloaking_top100_alltime/stops/A_1_8_03_top100_ftdf_150kmh_noisefiltered_stopsegments_{today}.csv', index=False) 




#%% plot stop segments for one user
stopsegments_id_gdf_u = stopsegments_id_gdf.loc[stopsegments_id_gdf['uid'] == '6de38e429e314e246d7914531e45f7e32864a863'].copy()

# TypeError: Object of type Timestamp is not JSON serializable
stopsegments_id_gdf_u['datetime_akl_tz'] = stopsegments_id_gdf_u['datetime_akl_tz'].astype(str)
stopsegments_id_gdf_u['datetime_gmt'] = stopsegments_id_gdf_u['datetime_gmt'].astype(str)
stopsegments_id_gdf_u['datetime_gmt_tz'] = stopsegments_id_gdf_u['datetime_gmt_tz'].astype(str)
stopsegments_id_gdf_u['stop_start'] = stopsegments_id_gdf_u['stop_start'].astype(str)
stopsegments_id_gdf_u['stop_end'] = stopsegments_id_gdf_u['stop_end'].astype(str)
stopsegments_id_gdf_u['stop_duration'] = stopsegments_id_gdf_u['stop_duration'].astype(str)

stopsegments_id_gdf_u.explore('stop_id', cmap='Blues', legend=False)

            

            




# %% histogram of stop duration
import matplotlib
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import seaborn as sns
plt.style.use('ggplot')

#%%
print(len(stops_id_gdf))
print(stops_id_gdf.stop_id.nunique())
stops_id_gdf['stop_duration_min'] = stops_id_gdf['stop_duration_sec']/60

fig, ax = plt.subplots()
#sns.histplot(data=stops_id_gdf, x='stop_duration_sec',binwidth = 3600) # hourly bins
#sns.histplot(data=stops_id_gdf, x='stop_duration_sec',binwidth = 1800) # half hourly bins
#sns.histplot(data=stops_id_gdf, x='stop_duration_sec',binwidth = 300) # 5 min bins
sns.histplot(data=stops_id_gdf, x='stop_duration_min',binwidth = 30) # half hourly bins
ax.set(xlabel='stop duration (min)')

ax.text(0.2, 0.98, f'median: {round(stops_id_gdf.stop_duration_min.median(),1)}min', ha="left", va="top", transform=ax.transAxes, color = 'black')
plt.axvline(x=stops_id_gdf.stop_duration_min.median(), color='black', linestyle='--')
# add thousands seperator
ax.get_yaxis().set_major_formatter(
matplotlib.ticker.FuncFormatter(lambda x, p: format(int(x), ',')))
