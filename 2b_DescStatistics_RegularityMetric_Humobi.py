#%% REGULARITY METRIC (humobi)
#%% load libraries and data
import humobi
import pandas as pd
import geopandas as gpd
# set wd
os.chdir('H:/DataProcessing/MovementAnonymisation/')
#%% DESCRIPTIVE STATISTICS on noise filtered data
ftdf_df = pd.read_csv('Output_Cloaking_top100_alltime/A_1_8_03_top100_alltime_activeusers_ftdf_150kmh_noisefiltered.csv')
#%%
ftdf_df.rename(columns={'lng': 'lon'}, inplace=True)
ftdf_df_dt_utc = ftdf_df.copy()
ftdf_df_dt_utc['datetime'] = ftdf_df_dt_utc['datetime_gmt_tz']
ftdf_df_dt_utc.head()
#%%
fgdf_4326_utc = gpd.GeoDataFrame(
    ftdf_df_dt_utc, geometry=gpd.points_from_xy(ftdf_df.lon, ftdf_df.lat), crs='EPSG:4326'
)

#%%
from humobi.structures import trajectory as tr
#import humobi
#print(humobi.__file__)
#)
#then go to folder "structures" -> open a file named "trajectory" and change line 159 from
#self.crs = data._crs
#to
#self.crs = data.crs
#  TrajectoriesFrame(df, {'crs': 4326})

df = tr.TrajectoriesFrame(fgdf_4326_utc)  # CONVERT TO TRAJECTORIESFRAME
# in_path = """ .csv"""
# df = tr.TrajectoriesFrame(in_path, {'crs':4326})
print(df.geom_cols)
print(df.crs)
geom_cols = df.geom_cols
crs = df.crs
#%% data preprocessing to get metrics
from humobi.preprocessing.filters import stop_detection
from humobi.tools.user_statistics import *
from humobi.tools.processing import start_end
#%% fraction of empty records
frac = fraction_of_empty_records(df, resolution='1H')
frac.to_frame()
#%% total number of records
count = count_records(df)
print('minimum total number of records by a user: ', count.to_frame().nzl.min()) # 13,651
count.to_frame()
#%% total number of records calculated per time frame
#TypeError: 'Series' object is not callable
count_per_time_frame = count_records_per_time_frame(df, resolution='1D')  # TOTAL NUMBER OF RECORDS PER TIME FRAME
count_per_time_frame
#%% trajectories duration
trajectories_duration = user_trajectories_duration(df, resolution='1H', count_empty=False)
trajectories_duration.to_frame()
#%%number of consecutive records
consecutive = consecutive_record(df, resolution='1H')
consecutive.to_frame()


#%% stop detection
stops= stop_detection(df, distance_condition=65, time_condition='3min')
stops

#%% only look at stops
df_stops = stops[stops['is_stop'] == True]
# drop duplicates
df_stops = df_stops.drop_duplicates()
# compress stops to a single row of data
df_stops = start_end(df_stops)

#%% data aggregation
from humobi.preprocessing.temporal_aggregation import TemporalAggregator
from humobi.preprocessing.spatial_aggregation import GridAggregation, ClusteringAggregator, LayerAggregator
from humobi.preprocessing.filters import next_location_sequence
#%% spatial aggregation --> to get labels column for regularity metric
# clustering aggregatro
from sklearn.cluster import DBSCAN
eps = 60  # DEFINE SPATIAL UNIT
min_pts = 4  # OTHER HYPERPARAMETERS
clust_agg = ClusteringAggregator(DBSCAN, **{"eps": eps, "min_samples": min_pts})  # DEFINE SPATIAL AGGREGATION ALGORITHM
df_sel_dbscan = clust_agg.aggregate(df_stops)  # SPATIAL AGGREGATION CALL

df_sel_dbscan.labels.unique() # all labels 0 --> no noise, no more than one cluster per user...


#%% temporal aggregation 
time_unit = '1H'  # DEFINE TEMPORAL UNIT
time_agg = TemporalAggregator(time_unit)

df_sel_dbscan_time = time_agg.aggregate(df_sel_dbscan, parallel=True) 
#%%
print(df_sel_dbscan_time.labels.unique()) # all in one cluster, no noise..
#%% metrics
from humobi.structures import trajectory as tr
from humobi.measures.individual import *
from humobi.measures.collective import *
# number of distinct locations
distinct_total = num_of_distinct_locations(df_sel_dbscan_time)
distinct_total_df = distinct_total.to_frame() 
distinct_total_df[0].unique() # all users have two distinct locations
#%% visitation frequency
vfreq = visitation_frequency(df_sel_dbscan_time)
vfreq.to_frame()
#%% number of distinct locations over time
distinct_over_time = distinct_locations_over_time(df_sel_dbscan_time, resolution='1H', reaggregate=False)
distinct_over_time.to_frame()

#%% jump lengths
# calculates the length of all trips between locations in the movement sequence
jump = jump_lengths(df_sel_dbscan_time)
jump.to_frame().geometry.unique() # 0 for all...

#%% nonzero trips
trips = nonzero_trips(df_sel_dbscan_time)
trips # empty, no trups cover a distance >0


#%% self-transtition - number of situations when the user stayed in the same location for the next time-bin
st = self_transitions(df_sel_dbscan_time)
st.to_frame()

#%% waiting times for each transition
wt = waiting_times(df_sel_dbscan_time, time_unit = 'h')
wt.to_frame() # NaN

#%% center of mass
mc = center_of_mass(df_sel_dbscan_time)
mc_df = mc.to_frame().reset_index()
mc_df.rename(columns={0: 'CenterOfMass', 'index':'uid'}, inplace = True)
mc_df.head()



#%% radius of gyration
rog = radius_of_gyration(df_sel_dbscan_time, time_evolution=False)
rog_time = radius_of_gyration(df_sel_dbscan_time, time_evolution=True)
print(rog) # 0
print(rog_time) # 0

#%% mean square displacement
msd = mean_square_displacement(df_sel_dbscan_time, time_evolution=False)
msd_time = mean_square_displacement(df_sel_dbscan_time, time_evolution=True)

print(msd)
print(msd_time)

#%% return time for ach unqiue location in each user's trajectory
rt = return_time(df_sel_dbscan_time, time_unit = 'h')
rt
#%% count of returns and mean time to return
rt_place = return_time(df_sel_dbscan_time, by_place=True)
rt_place

#%% random entropy and predictability
ran_ent = random_entropy(df_sel_dbscan_time)
print(ran_ent)
random_pred = random_predictability(df_sel_dbscan_time)
random_pred

#%% uncorrelated entropy and predictability
unc_ent = unc_entropy(df_sel_dbscan_time)
print(unc_ent)
unc_pred = unc_predictability(df_sel_dbscan_time)
unc_pred

#%% real entropy - CUDA driver library cannot be found.
real_ent = real_entropy(df_sel_dbscan_time)
print(real_ent)
real_pred = real_predictability(df_sel_dbscan_time)
real_pred




#%% stationarity
stat = stationarity(df_sel_dbscan_time)
stat_df = stat.to_frame().reset_index()
stat_df.rename(columns={'index': 'uid', 0:'stationarity'}, inplace=True)
stat_df

#%% get regularity metric
regul = regularity(df_sel_dbscan_time) # requires labels column, which is generated during spatial aggregation
regul_df = regul.to_frame().reset_index()
regul_df.rename(columns={'index': 'uid', 0:'regularity'}, inplace=True)
regul_df

#%% merge info on stationary, regularity, and center of mass
metrics_df = mc_df.merge(stat_df, on='uid')
metrics_df = metrics_df.merge(regul_df, on='uid')

#%%
print(len(metrics_df)==(ftdf_df.uid.nunique())) 
metrics_df

#%% load radius of gyration calculated in scikit
scikitrog = pd.read_csv('Output_Cloaking_top100_alltime/A_1_8_03_top100_alltime_activeusers_ftdf_150kmh_noisefiltered_rg_npts.csv')
#%% only keep one rog per user
scikitrog.drop_duplicates(subset=['uid'], inplace=True)
print(len(scikitrog))
#%%
scikitrog_u = scikitrog[['uid', 'radius_of_gyration_u_km', 'tpts_u', 'tpts_t']]
scikitrog_u.insert(1, 'method', 'raw_noisefiltered')
scikitrog_u.insert(1, 'dataSample', 'A_1_8_03_top100_alltime_activeusers')
scikitrog_u.reset_index(drop=True, inplace=True)

scikitrog_u

#%%
metrics_scikit_humobi = scikitrog_u.merge(metrics_df, on='uid')
print(len(metrics_scikit_humobi)==(ftdf_df.uid.nunique())) 
metrics_scikit_humobi
#%%
metrics_scikit_humobi.to_csv('Output_Cloaking_top100_alltime/A_1_8_03_top100_alltime_activeusers_ftdf_150kmh_noisefiltered_metrics.csv', index=False)