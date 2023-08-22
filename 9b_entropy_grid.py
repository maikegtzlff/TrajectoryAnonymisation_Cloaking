#%% temporal aggregation - grid based
#df_sel_dbscan_time_grid = time_agg.aggregate(df_sel_grid, parallel=True) 
#df_sel_dbscan_time_grid

#%% import metrics
from humobi.structures import trajectory as tr
from humobi.measures.individual import *
from humobi.measures.collective import *

#%% individual metrics
# number of distinct locations, by user
distinct_total = num_of_distinct_locations(df_sel_dbscan_time_grid)
print('Median Number of distinct locations visited by user', distinct_total.median())

#%% visitation frequencey of visits in each stay-region by user
vfreq = visitation_frequency(df_sel_dbscan_time_grid)
vfreq.to_frame().reset_index().head()

#%% Number of distinct locations over time
# "alculates the number of distinct locations visited from the start of the movement trajectory at each time step"
distinct_over_time = distinct_locations_over_time(df_sel_dbscan_time_grid, resolution='1H', reaggregate=False)
print('median number of distinct locations over time', distinct_over_time.to_frame().reset_index()[0].median())
distinct_over_time.to_frame().reset_index().head()

#%% jump length
# the length of all trips between locations
jump = jump_lengths(df_sel_dbscan_time_grid)
print(jump.to_frame().geometry.unique())
jump.to_frame().head()

#%% Nonzero trips
# the number of all trips (which covered distance >0)
trips = nonzero_trips(df_sel_dbscan_time_grid)
trips # empty

#%% self-transition
# number of situations when the user stayed in the same location for the next time-bin
st = self_transitions(df_sel_dbscan_time_grid)
print('median number of situations when the user stayed in the same location for the next time-bin', st.to_frame().temp.median())
st.to_frame().head()

#%% waiting times
# for each trasnition in the trajectoriesframe
wt = waiting_times(df_sel_dbscan_time_grid, time_unit = 'h')
print(wt.to_frame().dt.unique())
wt.to_frame().head()

#%% center of mass
mc = center_of_mass(df_sel_dbscan_time_grid)
print(mc.to_frame()[0].nunique()) # same for all users
mc.to_frame()


#%% radius of gyration
rog = radius_of_gyration(df_sel_dbscan_time_grid, time_evolution=False)
rog_time = radius_of_gyration(df_sel_dbscan_time_grid, time_evolution=True)
rog[0].unique()

#%% Mean square displacement
msd = mean_square_displacement(df_sel_dbscan_time_grid, time_evolution=False)
msd_time = mean_square_displacement(df_sel_dbscan_time_grid, time_evolution=True)
msd[0].unique()

#%% Return time
#TypeError: Invalid datetime unit in metadata string "[H]"
#rt = return_time(df_sel_dbscan_time_grid, time_unit = 'H')
#rt
# "how long it takes any person to return to that location on average"
rt_place = return_time(df_sel_dbscan_time_grid, by_place=True)
rt_place

#%% random entropy and predictability
ran_ent = random_entropy(df_sel_dbscan_time_grid)
random_pred = random_predictability(df_sel_dbscan_time_grid)
print(ran_ent.to_frame()[0].unique())
ran_ent.to_frame()

#%% uncorrelated entropy and predictability
unc_ent = unc_entropy(df_sel_dbscan_time_grid)
unc_pred = unc_predictability(df_sel_dbscan_time_grid)
unc_ent

#%% real entropy and predicatbility
# CudaSupprtError
#real_ent = real_entropy(df_sel_dbscan_time_grid)
#real_pred = real_predictability(df_sel_dbscan_time_grid)
#real_ent

#%% Stationarity
# average stay length in the location
stat = stationarity(df_sel_dbscan_time_grid)
stat

#%% Regularity
# ratio of sequence length and the number of unique symbols
regul = regularity(df_sel_dbscan_time_grid)
regul
