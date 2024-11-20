#%% import libraries and set working directory
import os 
#os.chdir('R:/AdvancedCloaking/data/')
os.chdir('/Volumes/ressci202400127-anonymisationdata/AdvancedCloaking/data/')

import geopandas as gpd
import pandas as pd
import numpy as np


from importlib import reload

import warnings
warnings.filterwarnings("ignore")
warnings.filterwarnings("ignore", category=DeprecationWarning, message=".*np.find_common_type.*")

#%%
strava_gdf = gpd.read_file('Maike_export_240223_London_BritishNationalGrid.gpkg')
strava_gdf = strava_gdf[['id', 'capture_time', 'file_name', 'geometry']].copy()
strava_gdf['capture_time'] = pd.to_datetime(strava_gdf['capture_time'])
strava_gdf['date'] = strava_gdf['capture_time'].dt.date
print('crs', strava_gdf.crs) # EPSG:27700, OSGB36
strava_gdf['lng_27700'] = strava_gdf.geometry.x
strava_gdf['lat_27700'] = strava_gdf.geometry.y
print(strava_gdf.date.nunique()) # data for 87 days

strava_gdf.head()

#%% add missing columns
strava_gdf['unix_timestamp'] = strava_gdf['capture_time'].apply(lambda x: x.timestamp())
strava_gdf['uid'] = 'mgat'
strava_gdf['tid'] = strava_gdf['file_name'].str.split('.').str[0] + '_' + strava_gdf['uid']
strava_gdf.head()
#%%
print(strava_gdf.capture_time.min())
print(strava_gdf.capture_time.max())
print(strava_gdf.tid.nunique())
print(len(strava_gdf))

#%%
strava_gdf.tid.nunique() # 125 trips

#%% try in wgs84
strava_gdf_4326 = strava_gdf.to_crs(4326)
strava_gdf_4326['lng_4326'] = strava_gdf_4326.geometry.x
strava_gdf_4326['lat_4326'] = strava_gdf_4326.geometry.y

del strava_gdf
#%% noise filtering data, not making sure users are active on at least 14 days as this is for visualisation purposes only
# noise filtering in skmob MUST BE IN 4326
import skmob
from skmob.preprocessing import filtering

# create trajectories (TrajDaTaFrame in skmob)
tdf = skmob.TrajDataFrame(strava_gdf_4326, latitude='lat_4326', longitude = 'lng_4326', datetime='capture_time', user_id='uid', trajectory_id='tid', crs={'init':'epsg:4326'}) 
print(tdf.crs)
print(tdf.geometry)
del strava_gdf_4326
tdf.head()

#%%
# filter out all points with a speed (in km/h) from the previous point higher than 150 km/h - double the speed limit
ftdf = filtering.filter(tdf, max_speed_kmh=150)
print(ftdf.parameters)
print('points deleted:', len(tdf) - len(ftdf)) # points deleted: 50
print('points after noise filtering (max speed = 150 km/h) sample:', len(ftdf)) # points after noise filtering (max speed = 150 km/h) sample: 239649
print('final crs', ftdf.crs) 
del tdf
#%% transform skmob trajdataframe to geopandas
strava_nf_gdf_4326 = gpd.GeoDataFrame(ftdf, geometry=gpd.points_from_xy(ftdf.lng, ftdf.lat), crs='EPSG:4326')
del ftdf
#%% distinguish between weekdays and weekends (Saturday=5, Sunday=6)
strava_nf_gdf_4326['is_weekend'] = strava_nf_gdf_4326['datetime'].dt.weekday >= 5
strava_nf_gdf_4326.head()
#%%
print(strava_nf_gdf_4326.datetime.min())
print(strava_nf_gdf_4326.datetime.max())
print(strava_nf_gdf_4326.tid.nunique())
print(len(strava_nf_gdf_4326))
strava_nf_gdf_4326.date.nunique()
#%% percentage of days with data
d_w_d = strava_nf_gdf_4326.date.nunique()
d_total = (strava_nf_gdf_4326.datetime.max() - strava_nf_gdf_4326.datetime.min()).days
(d_w_d/d_total)*100
#%%
d = strava_nf_gdf_4326.groupby(['date'])['tid'].nunique().reset_index()
print(d.tid.max())
print(d.tid.median())
d.groupby(['tid']).size()
#%%
#%% find active users
# must have a minimum number of points within a certain daily time range
# i.e., 12 points between 8 am and 8pm daily, for at least 14 days (~ 1 point per hour)
import p_preprocessing as pping
strava_nf_gdf_4326['point_id'] = strava_nf_gdf_4326['id']
strava_active = pping.get_active_users(strava_nf_gdf_4326)
strava_active
#%% stats on strava
import movingpandas as mpd
# get data in movingpandas format
traj_collection_bc = mpd.TrajectoryCollection(strava_active, 'tid', t='datetime', x='lng', y='lat')
del strava_active
#%% sampling interval and trajectory length
%%time
traj_collection_l = [] # empty list

for traj in traj_collection_bc:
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

#%% get median trajectory rate and sampling interval
print(traj_collection_df['t_si'].min())
print(traj_collection_df['t_si'].median())
print(traj_collection_df['t_si'].max())
print('')
print(traj_collection_df['t_l_m'].min())
print(traj_collection_df['t_l_m'].median())
print(traj_collection_df['t_l_m'].max())
#%%
# % of trajectories with a sampling rate under 5s
s_u5s = len(traj_collection_df[traj_collection_df['t_si']<=  pd.Timedelta(seconds=5)])
(s_u5s/len(traj_collection_df))*100

#%%
# radius of gyration for user
from skmob.measures.individual import radius_of_gyration
# Compute the radii of gyration (in kilometers)
tdf_c = skmob.TrajDataFrame(strava_nf_gdf_4326, latitude='lat', longitude='lng', datetime='datetime_gmt', user_id='uid')
rg_df_c = radius_of_gyration(tdf_c)
rg_df_c


#%% GET STOP POINTS
%%time
import movingpandas as mpd
import s_stopdetection as stpdt

from importlib import reload
reload(stpdt)
#%%
%%time
strava_stop_points = stpdt.get_mpd_stop_points(df=strava_nf_gdf_4326, stay_lenght_s=180, stay_diameter_m=65)
print(type(strava_stop_points))
print(strava_stop_points.crs)
#%% look for weekdays
strava_stop_points['is_weekend'] = strava_stop_points['start_time'].dt.weekday >= 5
strava_stop_points.head()
#%% all stop points
print(strava_stop_points.stop_id.nunique()) # 148
strava_stop_points.explore() 
#%% stop points on weekdays
strava_stop_points_wd = strava_stop_points[strava_stop_points['is_weekend'] == False]
print(strava_stop_points_wd.stop_id.nunique()) # 123
strava_stop_points_wd.explore()
#%%
#%% get stop segments for visualisation
%%time
from datetime import timedelta
traj_collection = mpd.TrajectoryCollection(strava_nf_gdf_4326,'tid', t='datetime', x='lng', y='lat')
# crs='epsg:4326' default
# stop detection
detector = mpd.TrajectoryStopDetector(traj_collection) #, n_threads=4)
strava_stop_segments_tc = detector.get_stop_segments(min_duration=timedelta(seconds=180), max_diameter=65)
#print(type(stop_segments))
#strava_stop_segments = strava_stop_segments_tc.to_point_gdf()
strava_stop_segments = strava_stop_segments_tc.to_traj_gdf()
print(strava_stop_segments.crs)
#%%
strava_stop_segments['is_weekend'] = strava_stop_segments['start_t'].dt.weekday >= 5
strava_stop_segments_wd = strava_stop_segments[strava_stop_segments['is_weekend'] == False]
m = strava_stop_segments_wd.explore(color = 'black')
strava_stop_points_wd.explore(m=m)

#%% date for file name
from datetime import datetime
unix_timestamp = int(datetime.now().timestamp())
# create new outputfolder
#directory = 'R:/AdvancedCloaking/Figures/'
directory = '/Volumes/ressci202400127-anonymisationdata/AdvancedCloaking/Figures/'

output_folder_now = f'Figures_{str(unix_timestamp)}' 
path_to_output_folder_now = os.path.join(directory, output_folder_now)

# Create the new directory
try:
    os.makedirs(path_to_output_folder_now)
    print(f"Folder '{path_to_output_folder_now}' created successfully.")
except FileExistsError:
    print(f"Folder '{path_to_output_folder_now}' already exists.")
except Exception as e:
    print(f"An error occurred: {e}")



#%% CLUSTERING - cluster stop points, and ranking clusters for cloaking
%%time 
import s_clustering as clst
reload(clst)
rank_clustered_stppts, cluster_centroid_ranked = clst.get_ranked_clusters(strava_stop_points, 0.06, 4)

#%%
# 93 stop points, 7 clusters when min sample points is 4
# 77 stop points, 3 clusters when min sample points is 5

print(rank_clustered_stppts.stop_id.nunique()) 
print(rank_clustered_stppts.cluster_id.nunique()) 
rank_clustered_stppts.head()
#%%
print(rank_clustered_stppts.crs)
#%% mcp will be calculated in meters, set crs to local
rank_clustered_stppts_red = rank_clustered_stppts[['cluster_id', 'rank', 'stop_id', 'traj_id', 'geometry']]
#%%
rank_clustered_stppts_red.to_crs(27700, inplace=True)
print(rank_clustered_stppts_red.crs)
rank_clustered_stppts_red['lng'] = rank_clustered_stppts_red.geometry.x
rank_clustered_stppts_red['lat'] = rank_clustered_stppts_red.geometry.y
rank_clustered_stppts_red.to_csv('output/stppts_strava_min_5.csv', index=False)
rank_clustered_stppts_red
#%%
rank_clustered_stppts_red.to_file(f"output/{unix_timestamp}_stppts_strava_min_5.gpkg", layer='stppts_strava_min_5', driver='GPKG')
#%%
rank_clustered_stppts_red.groupby('cluster_id')['stop_id'].size()










#%% get health POI, match to building footprint, buffer footprint by 30m (or 50m)
#%% APPLY FUNCTION TO GET TRAJECTORY SEGMENTS
%%time
reload(pping)
#strava_seg = pping.get_traj_segments(strava_nf_gdf_4326) # or traj_collection
strava_seg, strava_seg_lines = pping.get_traj_segments(traj_collection)
strava_seg.segment_type.unique()

#%% remove trajectory points in proximity to health poi
%%time
# osm building outlines downloaded from geofabrik
gdf_buildings = gpd.read_file('London_POI/25102024_greater-london-latest-free.shp/gis_osm_buildings_a_free_1.shp')
reload(pping)
strava_seg_poi_removed, il_poi = pping.get_traj_poi_removed(osm_location='London, United Kingdom', lng_stops_lines_df = strava_stop_segments, traj_seg_lines_df= strava_seg_lines, traj_seg_pts_df = strava_seg, bldng_fttprnt_df= gdf_buildings, expected_crs=27700)
print(il_poi)
strava_seg_poi_removed.head() 




###################################################

#%% CALCULATE MCP
import c_mcp as mcp
reload(mcp)

#%%
mcp_level = 95
mgat_mcp = mcp.get_mcp_u(rank_clustered_stppts_red, mcp_level, 27700)
m = mgat_mcp.explore(tiles='CartoDB Positron')
rank_clustered_stppts_red.explore(m=m, color='red')
m 





#######################################################



#%% CLOAKING
# prep data: only one uid column
# remove duplicate columns
rank_clustered_stppts_27700 = rank_clustered_stppts.to_crs(epsg=27700)
rank_clustered_stppts_27700.rename(columns={'uid_x': 'uid'}, inplace=True)
list(rank_clustered_stppts_27700.columns)

#%% add trajectory length and sampling rate columns
%%time
reload(pping)

# get traj length for oroiginal trajectory
traj_collection_tc_pts_27700_length = pping.get_traj_length_sampling(traj_collection_tc_pts_27700)
traj_collection_tc_pts_27700_length.head()

#%% add datetime column
traj_collection_tc_pts_27700 = pping.get_datetime(traj_collection_tc_pts_27700_length, 'Europe/London')
traj_collection_tc_pts_27700_length.head()

#%%
print(traj_collection_tc_pts_27700.tid.nunique()) #966
#%% get total length per user

#%%
import c_cloaking_functions_Nov24 as clk
reload(mcp)
#%% repeat cloaking 100 times to look at median information (and other metrics)
%%time
reload(clk)
ni =2
cloaked_t_final, t_cloaked_rpt_il_df, t_cloaked_rpt_changeL_df = clk.cloaking_traj(ni, traj_collection_tc_pts_27700_length, rank_clustered_stppts_27700, [2, 4, 5, 10], 95, [range(100,151), range(200,301), range(400,501)], expected_crs = 27700)
# 7 mins for 10 reps of strava sample
#%%
t_cloaked_rpt_changeL_stats_final = t_cloaked_rpt_changeL_df.groupby(['uid', 'og_cloaking_range', 'siglvl'])['decrease_dist_u_per'].agg(['median', 'min', 'max', 'std']).reset_index()
t_cloaked_rpt_changeL_stats_final
#%%
cloaked_t_rpt_il_stats_final = t_cloaked_rpt_il_df.groupby(['uid', 'og_cloaking_range', 'siglvl'])['il_per_u'].agg(['median', 'min', 'max', 'std']).reset_index()
cloaked_t_rpt_il_stats_final

#%% export data
%%time
cloaked_t_rpt_il_stats_final.to_csv(f'R:/AdvancedCloaking/stats/t_cloaked_95mcp_{ni}rpt_il_stats.csv', index=False)
t_cloaked_rpt_il_df.to_parquet(f'R:/AdvancedCloaking/stats/t_cloaked_95mcp_{ni}rpt_il.parquet', engine='pyarrow')

t_cloaked_rpt_changeL_stats_final.to_csv(f'R:/AdvancedCloaking/stats/t_cloaked_95mcp_{ni}rpt_changeL_stats.csv', index=False)
t_cloaked_rpt_changeL_df.to_parquet(f'R:/AdvancedCloaking/stats/t_cloaked_95mcp_{ni}rpt_changeL.parquet', engine='pyarrow')

cloaked_t_final.to_parquet('output/cloaked/strava_cloaked_95mcp.parquet', engine='pyarrow')  



#%% number of trajectories
print(f'number of trajectories before cloaking: {traj_collection_tc_pts_27700_length.tid.nunique()}')
print(f'number of trajectories after cloaking: {cloaked_t_final.tid.nunique()}')

#%% visualising metrics boxplot 
reload(clk)
clk.get_metrics_chart('boxplot', t_cloaked_rpt_changeL_df, traj_collection_tc_pts_27700_length, 'decrease_dist_u_per', 'decrease in in distance travelled', nit=ni, add_median = True)
#%%
clk.get_metrics_chart('violinplot', t_cloaked_rpt_changeL_df, traj_collection_tc_pts_27700_length, 'decrease_dist_u_per', 'decrease in distance travelled', nit=ni)
#%%
reload(clk)
clk.get_metrics_chart('boxplot', t_cloaked_rpt_il_df, traj_collection_tc_pts_27700_length, 'il_per_u', 'information loss', nit=ni, add_median = True)
#%%
clk.get_metrics_chart('violinplot', t_cloaked_rpt_il_df, traj_collection_tc_pts_27700_length, 'il_per_u', 'information loss', nit=ni)





#%% Kruskal Wallis and Smirnov Kolmonorow tests
# prep data
#cloaked_t_final['cloaking_method'] = cloaked_t_final['og_cloaking_range'].astype(str) + '_siglvl' + cloaked_t_final['siglvl'].astype(str) + '_mcp' + cloaked_t_final['mcp_per'].astype(str)
t_cloaked_rpt_il_df['cloaking_method'] = t_cloaked_rpt_il_df['og_cloaking_range'].astype(str) + '_siglvl' + t_cloaked_rpt_il_df['siglvl'].astype(str)
cloaked_groups_mthd = [t_cloaked_rpt_il_df[t_cloaked_rpt_il_df['cloaking_method'] == group]['il_per_u'].values for group in t_cloaked_rpt_il_df['cloaking_method'].unique()]

#%%
from scipy import stats
from statsmodels.sandbox.stats.multicomp import multipletests
# Krsukal Wallis
KW_statistic, KW_p_value = stats.kruskal(*cloaked_groups_mthd)

print("Kruskal-Wallis H-test statistic:", KW_statistic) # 1170
print("p-value:", KW_p_value) # 3.2453412918005705e-244

# useless for the whole data sample? significant differences between all cloaking methods
# Pairwise Kruskal-Wallis test between groups (manual Dunn's Test approach)
# List of unique groups
groups = t_cloaked_rpt_il_df['cloaking_method'].unique()

# Store results of pairwise tests
pairwise_results = []

# Perform pairwise comparisons between all groups
for i in range(len(groups)):
    for j in range(i+1, len(groups)):
        group_i = t_cloaked_rpt_il_df[t_cloaked_rpt_il_df['cloaking_method'] == groups[i]]['il_per_u'].values
        group_j = t_cloaked_rpt_il_df[t_cloaked_rpt_il_df['cloaking_method'] == groups[j]]['il_per_u'].values
        
        # Perform the Mann-Whitney U test (as part of Dunn's test)
        u_stat, p_val = stats.mannwhitneyu(group_i, group_j, alternative='two-sided')
        
        # Store the results
        pairwise_results.append((groups[i], groups[j], u_stat, p_val))

# Convert the results to a DataFrame
results_df = pd.DataFrame(pairwise_results, columns=['Group 1', 'Group 2', 'U-Statistic', 'P-Value'])

# Adjust p-values for multiple comparisons using the Bonferroni correction
results_df['Adj P-Value'] = multipletests(results_df['P-Value'], method='bonferroni')[1]

# Display the results
print("\nPairwise comparison results (with adjusted p-values):")
print(results_df)

results_df.to_csv('R:/AdvancedCloaking/stats/Pairwise_Mann-Whitney_Utest.csv', index=False)


# look at specific groups instead
# i.e. same cloaking range but different sig level

# or same sig level but different cloaking ranges

#%% Smirnov Kolmonorow 
