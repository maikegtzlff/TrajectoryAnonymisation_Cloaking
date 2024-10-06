
#%% 
import geopandas as gpd
import pandas as pd
import os 
os.chdir('H:/DataProcessing/MovementAnonymisation/SyntheticTrajectories_Writing/')
from importlib import reload


#%%
strava_gdf = gpd.read_file('C:/Users/mgat650/OneDrive - The University of Auckland/Data/Data/StravaRawTrajectories/Maike_export_240223_London_BritishNationalGrid.gpkg')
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

#%% plotting trajectories before noise filtering
import matplotlib.pyplot as plt
import contextily as ctx
from matplotlib_scalebar.scalebar import ScaleBar

strava_gdf_3857 = strava_gdf.to_crs(epsg=3857)

#%% trajectories before noise filtering
fig, ax = plt.subplots(figsize=(10, 10))
strava_gdf_3857.plot(ax=ax, color='gray', edgecolor='none', alpha=0.1, label = 'trajectories')
ctx.add_basemap(ax, source=ctx.providers.CartoDB.PositronNoLabels) #, zoom=15) # zoom= 10 for city, 15 for neighbourhood, 20 for street level

# map settings
ax.legend()
ax.set_xticklabels([])  
ax.set_yticklabels([]) 
scalebar = ScaleBar(1, location='lower right') 
ax.add_artist(scalebar)

plt.show()
#%%
strava_gdf.tid.nunique() # 125 trips

#%% try in wgs84
strava_gdf_4326 = strava_gdf.to_crs(4326)
strava_gdf_4326['lng_4326'] = strava_gdf_4326.geometry.x
strava_gdf_4326['lat_4326'] = strava_gdf_4326.geometry.y
#%% noise filtering data, not making sure users are active on at least 14 days as this is for visualisation purposes only
# noise filtering in skmob MUST BE IN 4326
import skmob
from skmob.preprocessing import filtering

# create trajectories (TrajDaTaFrame in skmob)
tdf = skmob.TrajDataFrame(strava_gdf_4326, latitude='lat_4326', longitude = 'lng_4326', datetime='capture_time', user_id='uid', trajectory_id='tid', crs={'init':'epsg:4326'}) 
print(tdf.crs)
print(tdf.geometry)
tdf.head()
#%%
# filter out all points with a speed (in km/h) from the previous point higher than 150 km/h - double the speed limit
ftdf = filtering.filter(tdf, max_speed_kmh=150)
print(ftdf.parameters)
print('points deleted:', len(tdf) - len(ftdf)) # points deleted: 50
print('points after noise filtering (max speed = 150 km/h) sample:', len(ftdf)) # points after noise filtering (max speed = 150 km/h) sample: 239649
print('final crs', ftdf.crs) 
#%% transform skmob trajdataframe to geopandas
strava_nf_gdf_4326 = gpd.GeoDataFrame(ftdf, geometry=gpd.points_from_xy(ftdf.lng, ftdf.lat), crs='EPSG:4326')

#%%
print(strava_nf_gdf_4326.datetime.min())
print(strava_nf_gdf_4326.datetime.max())
print(strava_nf_gdf_4326.tid.nunique())
print(len(strava_nf_gdf_4326))
strava_nf_gdf_4326.date.nunique()
#%%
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
traj_collection_bc = mpd.TrajectoryCollection(strava_nf_gdf_4326, 'tid', t='datetime', x='lng', y='lat')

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
#%%
strava_stop_points.head()
#%%
strava_stop_points.stop_id.nunique() # 148
#%% stop points
strava_stop_points.explore() 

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
strava_stop_segments = strava_stop_segments_tc.to_point_gdf()
print(strava_stop_segments.crs)
strava_stop_segments.explore()


#%% FIGURE ONE: STOP POINTS AND SEGMENTS
from mpl_toolkits.axes_grid1.inset_locator import inset_axes
from matplotlib.patches import Rectangle

strava_stop_points_3857 = strava_stop_points.to_crs(epsg=3857)
strava_stop_segments_3857 = strava_stop_segments.to_crs(epsg=3857)
strava_3857 = strava_gdf_4326.to_crs(epsg=3857)

#%%
fig, ax = plt.subplots(figsize=(10, 10))
strava_3857.plot(ax=ax, color='gray', edgecolor='none', alpha=0.1, label = 'trajectories')
strava_stop_segments_3857.plot(ax=ax, color='black', edgecolor='none', alpha=0.7, label='stop segments')
strava_stop_points_3857.plot(ax=ax, color='red', edgecolor='white', alpha=0.7, label = 'stop points')

ctx.add_basemap(ax, source=ctx.providers.CartoDB.PositronNoLabels)# zoom=10) # zoom= 10 for city, 15 for neighbourhood, 20 for street level

# inset map
# area for the inset
inset_area = [-16250, -15250, 6.716*1e6, 6.718*1e6]  # [xmin, xmax, ymin, ymax]
ax_inset = inset_axes(ax, width='30%', height='30%', loc='upper left')

# rectangle representing the inset area
rect = Rectangle((inset_area[0], inset_area[2]), 
                 inset_area[1] - inset_area[0], 
                 inset_area[3] - inset_area[2], 
                 linewidth=1.5, edgecolor='red', facecolor='none', linestyle='-')
ax.add_patch(rect)

# plotting inset area
strava_3857.plot(ax=ax_inset, color='gray', edgecolor='none', alpha=0.1, label = 'trajectories')
strava_stop_segments_3857.plot(ax=ax_inset, color='black', edgecolor='none', alpha=0.7, label='stop segments')
strava_stop_points_3857.plot(ax=ax_inset, color='red', edgecolor='white', alpha=0.7, label = 'stop points')
ax_inset.set_xlim(inset_area[0], inset_area[1])
ax_inset.set_ylim(inset_area[2], inset_area[3])
ax_inset.set_xticks([])
ax_inset.set_yticks([])
#ctx.add_basemap(ax_inset, source=ctx.providers.CartoDB.PositronNoLabels)#, zoom=20)


# map settings
ax.legend()
ax.set_xticklabels([])  
ax.set_yticklabels([]) 
scalebar = ScaleBar(1, location='lower right') 
ax.add_artist(scalebar)

plt.show()

#%% stop segments as lines
#%%
strava_stop_segments_tc_lines = strava_stop_segments_tc.to_traj_gdf()
traj_collection_tc_lines = traj_collection.to_traj_gdf()

strava_stop_segments_tc_lines_3857 = strava_stop_segments_tc_lines.to_crs(epsg=3857)
traj_collection_tc_lines_3857 = traj_collection_tc_lines.to_crs(epsg=3857)

#%% visual representation stop segments - no map
fig, ax = plt.subplots(figsize=(10, 10))
#strava_stop_points_3857['day_of_week'] = strava_stop_points_3857['start_time'].dt.day_name()
#strava_stop_segments_tc_lines_3857['day_of_week'] = strava_stop_segments_tc_lines_3857['start_t'].dt.day_name()


traj_collection_tc_lines_3857.plot(ax=ax, color='gray', edgecolor='none', alpha=0.7, label = 'trajectories', zorder=1)
strava_stop_segments_tc_lines_3857.plot(ax=ax, color='red', edgecolor='none', alpha=1, label='stop segments', zorder=2)
strava_stop_points_3857.plot(ax=ax, color='black', edgecolor='none', alpha=1, label='stop point', zorder=3)

#inset_area = [-16250, -15250, 6.716*1e6, 6.718*1e6]  # [xmin, xmax, ymin, ymax]
#plt.xlim([-15800, -15710])
#plt.ylim([6.71680*1e6, 6.71700*1e6])
plt.xlim([-15900, -15500])
plt.ylim([6.71650*1e6, 6.71715*1e6])
ctx.add_basemap(ax, source=ctx.providers.CartoDB.PositronNoLabels)#, zoom=20)
ax.set_xticks([])  
ax.set_yticks([]) 
ax.legend()
scalebar = ScaleBar(1, location='lower right') 
ax.add_artist(scalebar)
plt.show()



#%% CLUSTERING - cluster stop points, and ranking clusters for cloaking
%%time 
import s_clustering as clst
reload(clst)
rank_clustered_stppts, cluster_centroid_ranked = clst.get_ranked_clusters(strava_stop_points, 0.06, 4)

#%%
rank_clustered_stppts.head()

#%%
strava_stop_segments.head()

#%% colour by  rank
rank_clustered_stppts_3857 = rank_clustered_stppts.to_crs(epsg=3857)
cluster_centroid_ranked_3857 =cluster_centroid_ranked.to_crs(epsg=3857)
#%% Convert rank to categorical if necessary
rank_clustered_stppts_3857_inset = rank_clustered_stppts_3857[rank_clustered_stppts_3857['rank'].isin([2,6,1])]
rank_clustered_stppts_3857_inset['rank'] = rank_clustered_stppts_3857_inset['rank'].astype('int').astype('category')
rank_clustered_stppts_3857_inset.plot(column='rank', cmap='viridis', edgecolor='none', alpha=0.7, zorder=3, legend=True)

#%%
import matplotlib.patheffects as path_effects
#%%
fig, ax = plt.subplots(figsize=(10, 10))
strava_3857.plot(ax=ax, color='gray', edgecolor='none', alpha=0.1, label = 'trajectories', zorder=1)
strava_stop_segments_3857.plot(ax=ax, color='black', edgecolor='none', alpha=0.7, label='stop segments', zorder=2)
#rank_clustered_stppts_3857.plot(ax=ax, column='rank', cmap='viridis', edgecolor='none', alpha=0.7, zorder=3, legend=True)
rank_clustered_stppts_3857.plot(ax=ax, color='red', edgecolor='none', alpha=0.7, zorder=3, label='clustered stop points')

for x, y, label in zip(cluster_centroid_ranked_3857.geometry.x, 
                       cluster_centroid_ranked_3857.geometry.y, 
                       cluster_centroid_ranked_3857['rank'].astype(int)):
    text = ax.text(x +2.5, y +2.5, label, fontsize=12, ha='right', color='red', fontweight='bold')    
    text.set_path_effects([
        path_effects.withStroke(linewidth=3, foreground='white'),
        path_effects.Normal()
    ])

ctx.add_basemap(ax, source=ctx.providers.CartoDB.PositronNoLabels)# zoom=10) # zoom= 10 for city, 15 for neighbourhood, 20 for street level

# inset map
# area for the inset
inset_area = [-16265, -15240, 6.7155*1e6, 6.718*1e6]  # [xmin, xmax, ymin, ymax]
ax_inset = inset_axes(ax, width='35%', height='35%', loc='upper left')


# plotting inset area
strava_3857.plot(ax=ax_inset, color='gray', edgecolor='none', alpha=0.1)#, label = 'trajectories')
strava_stop_segments_3857.plot(ax=ax_inset, color='black', edgecolor='none', alpha=0.7)#, label='stop segments')
rank_clustered_stppts_3857_inset.plot(ax=ax_inset, column='rank', cmap='viridis', edgecolor='none', alpha=0.7, legend=True)#, label='cluster')

ax_inset.set_xlim(inset_area[0], inset_area[1])
ax_inset.set_ylim(inset_area[2], inset_area[3])
ax_inset.set_xticks([])
ax_inset.set_yticks([])
#ax_inset.legend(loc='lower left')
legend = ax_inset.get_legend()
legend.set_title('clusters') 
for handle in legend.legend_handles:
    handle.set_markersize(5)
for text in legend.get_texts():
    text.set_fontsize('small') 
legend.get_title().set_fontsize('small') 
#ctx.add_basemap(ax_inset, source=ctx.providers.CartoDB.PositronNoLabels)#, zoom=20)

#rectangle representing the inset area
#rect = Rectangle((inset_area[0], inset_area[2]), 
#                 inset_area[1] - inset_area[0], 
#                 inset_area[3] - inset_area[2], 
#                 linewidth=1.5, edgecolor='black', facecolor='none', linestyle='-')
#ax.add_patch(rect)
ax.indicate_inset_zoom(ax_inset, edgecolor='black')

# map settings
ax.legend(loc='upper right')
ax.set_xticklabels([])  
ax.set_yticklabels([]) 
scalebar = ScaleBar(1, location='lower right') 
ax.add_artist(scalebar)

plt.show()
#%%



#%% GET HEALTH POIs
import osmnx as ox
#%%
%%time
location = 'London, United Kingdom'
# healthcare-related POI tags
tags = {'amenity': ['baby_hatch', 'clinic', 'doctors', 'hospital', 'social_facility']}
# download healthcare POI
gdf_healthcare = ox.geometries_from_place(location, tags=tags)
gdf_healthcare.head()

#%% get buildings outlines - timeout error
#buildings = ox.geometries_from_place(location, tags={'building': True})
#print(len(buildings))
#buildings.head().explore()

#%% osm building outlines downloaded from geofabrik
gdf_buildings = gpd.read_file('Strava/London_POI/greater-london-latest-free.shp/gis_osm_buildings_a_free_1.shp')
gdf_buildings.head().explore()


#%% GET SUBTRAJETORIES TO REMOVE
#%% SPLIT TRAJECTORYIES AT GAPS
# 1 observation gap spillter
# split the trajectory where then are no observations for at least two minutes
from datetime import datetime, timedelta
split = mpd.ObservationGapSplitter(traj_collection_bc).split(gap=timedelta(minutes=2))
split # 183 trajectories
#%%
split.to_traj_gdf()
#%% 2 Stop splitter
# split the trajectory where observations stay within 30 meters for at least 1 minute
# could discard created trajectories that are shorter than 500 meters long
split_stops = mpd.StopSplitter(split).split(max_diameter=30, min_duration=timedelta(minutes=1))#, min_length=500)
split_stops
#%%
split_stops.to_point_gdf().head()










#%% remove stop segments if they fall within buffered outline of POI building
#%% link POIs to building footprints
# tidy up POI
gdf_healthcare.head()
gdf_healthcare.reset_index(inplace=True)
gdf_healthcare_poi = gdf_healthcare[['osmid', 'element_type', 'geometry', 'amenity', 'name', 'social_facility', 'healthcare' ]].copy()
#%% join point pois to building outlines
%%time
pois_pb_sjoin = gpd.sjoin(gdf_buildings, gdf_healthcare_poi, how='inner', predicate='intersects') # left to keep building footprint geometry
print(len(gdf_healthcare) == len(pois_pb_sjoin)) # false, i.e., some pois do not have a building footprint - investigate

#%%
print(len(gdf_buildings)) # 1,008,828
print(len(gdf_healthcare)) # 1,779
# len(pois_pb_sjoin): when intersect3,485 - more buildings than healthcare poi? multiple buildings assigned to same healthcare poi? i.e., hospitals?
print(len(pois_pb_sjoin)) # 1,453 when predicate = contains
# contains: problematic when poi polygon is bigger than building footprint!
# intersects vs contains

#%% keep polygon geometry of POI if available, but replace points with building footprint?
#%% poi on map before and after adding building footprint
m = pois_pb_sjoin.explore(color='red')
gdf_healthcare_poi.explore(m=m)
#%% pois without a building footprint?


