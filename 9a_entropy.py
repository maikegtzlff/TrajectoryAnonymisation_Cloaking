

#%%
import humobi
from humobi.structures import trajectory as tr
import pandas as pd



#%%
os.chdir('H:/DataProcessing/MovementAnonymisation/')
t = pd.read_csv('Output_280723/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg.csv')
t_copy = t.copy()
# add datetime
t['datetime'] = pd.to_datetime(t['datetime_akl_tz']) 
t['datetime'] = t['datetime'].dt.tz_convert('Pacific/Auckland')
# rename longitude nad user id column
t.rename(columns={'lng':'lon', 'uid':'id', 'point_id':'place'}, inplace=True)
t.drop(columns=['nzl','unix_timestamp', 'geom', 'datetime_gmt',
       'datetime_gmt_tz', 'datetime_akl_tz', 'date', 'tid',  'n', 'radius_of_gyration_u_km'], inplace=True)
t.head()


#%% data preprocessing
from humobi.structures import trajectory as tr
from humobi.preprocessing.filters import stop_detection
from humobi.tools.user_statistics import *
from humobi.tools.processing import start_end
#%%
in_path = t
df_sel = tr.TrajectoriesFrame(in_path, {'crs': 4326})  

#%% must set local crs, otherwise metrics mostly return 0
df_sel_2193 = df_sel.to_crs(dest_crs = 2193, cur_crs = 4326)
crs = df_sel_2193.crs # STORE CRS
print(crs)
# STORE GEOMETRY COLUMN
geom_cols = ('lon', 'lat') # df_sel_2193.geom_cols # AttributeError: 'TrajectoriesFrame' object has no attribute 'geom_cols'
print(geom_cols) # geom colums must be ('lon', 'lat')




#%% stop detection
stops = stop_detection(df_sel_2193, distance_condition=65, time_condition='3min')
print(stops['is_stop'].unique())
stops.groupby(['is_stop']).count()

# keep stops only
stops_df = stops[stops['is_stop'] == True]
print(type(stops_df))
# drop duplicates
stops_df = stops_df.drop_duplicates()
# decrease data size: compress stops to a single row 
stops_df = start_end(stops_df)
print(type(stops_df))
stops_df

# REREAD STRUCTURE
stops_tdf = tr.TrajectoriesFrame(stops_df, {'crs': crs, 'geom_cols': geom_cols})
print(stops_tdf.geom_cols)
print(stops_tdf.crs)
stops_tdf

#%% Stay-region detection
from humobi.structures import trajectory as tr
from humobi.preprocessing.temporal_aggregation import TemporalAggregator
from humobi.preprocessing.spatial_aggregation import GridAggregation, ClusteringAggregator, LayerAggregator
from humobi.preprocessing.filters import next_location_sequence

# grid aggregator
gird_resolution = 1000  # DEFINE SPATIAL UNIT (GRID)
grid_agg = GridAggregation(gird_resolution)  # DEFINE GRID AGGREGATION ALGORITHM
df_sel_grid = grid_agg.aggregate(stops_tdf, parallel=False)  # CALL AGGREGATION
df_sel_grid

#%% dbscan clustering, needed for entropy
from sklearn.cluster import DBSCAN

eps = 65  # DEFINE SPATIAL UNIT
min_pts = 4  # OTHER HYPERPARAMETERS
clust_agg = ClusteringAggregator(DBSCAN, **{"eps": eps, "min_samples": min_pts})  # DEFINE SPATIAL AGGREGATION ALGORITHM
df_sel_dbscan = clust_agg.aggregate(stops_tdf)  # SPATIAL AGGREGATION CALL
df_sel_dbscan

#%% temporal aggregation: next time-bin
time_unit = '1H'  # DEFINE TEMPORAL UNIT
time_agg = TemporalAggregator(time_unit)  # DEFINE TEMPORAL AGGREGATION ALGORITHM

#%% temporal aggregation - clustering based
# KeyError: "None of ['time'] are in the columns"
#df_sel_dbscan_time_dbscan = time_agg.aggregate(df_sel_dbscan, parallel=True) 
#df_sel_dbscan_time_dbscan


# must check for empty records
df_sel_dbscan_isna = df_sel_dbscan.copy()
df_sel_dbscan_isna['isna'] = df_sel_dbscan_isna.lat.isna()
df_sel_dbscan_isna_u = df_sel_dbscan_isna.loc[df_sel_dbscan_isna['isna'] == True] # user has datetime but no data
df_sel_dbscan_isna_u.reset_index(inplace=True)
print('number of users with empty records: ', df_sel_dbscan_isna_u.user_id.nunique())


# remove empty records
df_sel_dbscan_nisna = df_sel_dbscan_isna.loc[df_sel_dbscan_isna['isna'] == False].copy() 
print('number of rows removed', len(df_sel_dbscan) - len(df_sel_dbscan_nisna)) # removed the 3 datetime entries with no data

# look at users with empty records
df_sel_dbscan_isna_u_ri =df_sel_dbscan_isna_u.reset_index()
for i in df_sel_dbscan_isna_u_ri.user_id.unique(): 
    print('user with empty records: ', i)
    df_sel_dbscan_isna_ri_u = df_sel_dbscan_isna_u_ri.loc[df_sel_dbscan_isna_u_ri['user_id'] == i]
    print('number of data points related to this user: ', len(df_sel_dbscan_isna_ri_u))

df_sel_dbscan_nisna.drop(columns=['isna'], inplace=True)

df_sel_dbscan_time_dbscan = time_agg.aggregate(df_sel_dbscan_nisna, parallel=True) 
df_sel_dbscan_time_dbscan

#%% temporal aggregation - grid based
df_sel_dbscan_time_grid = time_agg.aggregate(df_sel_grid, parallel=True) 
df_sel_dbscan_time_grid


#%% Temporal aggregation - next place
df_sel_time_seq = next_location_sequence(df_sel_dbscan_time_dbscan)  # CREATE NEXT LOCATION SEQUENCES
df_sel_time_seq




#%% import metrics
from humobi.structures import trajectory as tr
from humobi.measures.individual import *
from humobi.measures.collective import *

#%% individual metrics
# number of distinct locations, by user
distinct_total = num_of_distinct_locations(df_sel_dbscan_time_dbscan)
print('Median Number of distinct locations visited by user', distinct_total.median())

#%% visitation frequencey of visits in each stay-region by user
vfreq = visitation_frequency(df_sel_dbscan_time_dbscan)
vfreq.to_frame().reset_index().head()

#%% Number of distinct locations over time
# "alculates the number of distinct locations visited from the start of the movement trajectory at each time step"
distinct_over_time = distinct_locations_over_time(df_sel_dbscan_time_dbscan, resolution='1H', reaggregate=False)
print('median number of distinct locations over time', distinct_over_time.to_frame().reset_index()[0].median())
distinct_over_time.to_frame().reset_index().head()

#%% jump length
# the length of all trips between locations
jump = jump_lengths(df_sel_dbscan_time_dbscan)
print(jump.to_frame().geometry.nunique()) # 375 different jump lengths
jump.to_frame().head()

#%% Nonzero trips
# the number of all trips (which covered distance >0)
trips = nonzero_trips(df_sel_dbscan_time_dbscan)
trips

#%% self-transition
# number of situations when the user stayed in the same location for the next time-bin
st = self_transitions(df_sel_dbscan_time_dbscan)
print('median number of situations when the user stayed in the same location for the next time-bin', st.to_frame().temp.median())
st.to_frame().head()

#%% waiting times
# for each trasnition in the trajectoriesframe
wt = waiting_times(df_sel_dbscan_time_dbscan, time_unit = 'h')
print(wt.to_frame().dt.unique())
wt.to_frame().head()

#%% center of mass
mc = center_of_mass(df_sel_dbscan_time_dbscan)
print(mc.to_frame()[0].nunique())
mc.to_frame().head()


#%% radius of gyration
rog = radius_of_gyration(df_sel_dbscan_time_dbscan, time_evolution=False)
rog_time = radius_of_gyration(df_sel_dbscan_time_dbscan, time_evolution=True)
print(rog[0].nunique())
rog

#%% compare rog
rog.reset_index(inplace=True)
rg = t_copy.merge(rog, left_on='uid', right_on= 'index', how='left')
print(len(t_copy) - len(rg))
rg



#%% Mean square displacement
msd = mean_square_displacement(df_sel_dbscan_time_dbscan, time_evolution=False)
msd_time = mean_square_displacement(df_sel_dbscan_time_dbscan, time_evolution=True)
print(msd[0].nunique())
msd

#%% Return time
#TypeError: Invalid datetime unit in metadata string "[H]"
#rt = return_time(df_sel_dbscan_time_dbscan, time_unit = 'H')
#rt
# "how long it takes any person to return to that location on average"
rt_place = return_time(df_sel_dbscan_time_dbscan, by_place=True)
rt_place

#%% random entropy and predictability
ran_ent = random_entropy(df_sel_dbscan_time_dbscan)
random_pred = random_predictability(df_sel_dbscan_time_dbscan)
print(ran_ent.to_frame()[0].unique())
ran_ent.to_frame()

#%% uncorrelated entropy and predictability
unc_ent = unc_entropy(df_sel_dbscan_time_dbscan)
unc_pred = unc_predictability(df_sel_dbscan_time_dbscan)
unc_ent

#%% real entropy and predicatbility
# CudaSupprtError
#real_ent = real_entropy(df_sel_dbscan_time_dbscan)
#real_pred = real_predictability(df_sel_dbscan_time_dbscan)
#real_ent

#%% Stationarity
# average stay length in the location
stat = stationarity(df_sel_dbscan_time_dbscan)
stat

#%% Regularity
# ratio of sequence length and the number of unique symbols
regul = regularity(df_sel_dbscan_time_dbscan)
regul

#%%
