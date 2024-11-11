#%% import libraries and set working directory
import os 
os.chdir('R:/AdvancedCloaking/data/')

import geopandas as gpd
import pandas as pd
import numpy as np


from importlib import reload

import warnings
warnings.filterwarnings("ignore")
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

#%% plotting trajectories before noise filtering
import matplotlib.pyplot as plt
import contextily as ctx
from matplotlib_scalebar.scalebar import ScaleBar
from matplotlib.lines import Line2D

#strava_gdf_3857 = strava_gdf.to_crs(epsg=3857)

# trajectories before noise filtering
#fig, ax = plt.subplots(figsize=(10, 10))
#strava_gdf_3857.plot(ax=ax, color='gray', edgecolor='none', alpha=0.1, label = 'trajectories')
#ctx.add_basemap(ax, source=ctx.providers.CartoDB.PositronNoLabels) #, zoom=15) # zoom= 10 for city, 15 for neighbourhood, 20 for street level

# map settings
#ax.legend()
#ax.set_xticklabels([])  
#ax.set_yticklabels([]) 
#scalebar = ScaleBar(1, location='lower right') 
#ax.add_artist(scalebar)

#plt.show()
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


#%% FIGURE ONE: STOP POINTS AND SEGMENTS
from mpl_toolkits.axes_grid1.inset_locator import inset_axes
from matplotlib.patches import Rectangle

strava_stop_points_3857 = strava_stop_points_wd.to_crs(epsg=3857)
strava_stop_segments_3857 = strava_stop_segments_wd.to_crs(epsg=3857)
# trajectories as lines
traj_collection_tc_lines = traj_collection.to_traj_gdf()
traj_collection_tc_lines['is_weekend'] = traj_collection_tc_lines['start_t'].dt.weekday >= 5
traj_collection_tc_lines_wd = traj_collection_tc_lines[traj_collection_tc_lines['is_weekend'] == False]
traj_collection_tc_lines_3857 = traj_collection_tc_lines_wd.to_crs(epsg=3857)

#%% date for file name
from datetime import datetime
unix_timestamp = int(datetime.now().timestamp())
# create new outputfolder
directory = 'R:/AdvancedCloaking/Figures/'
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


#%% inset map
# get coordinates for inset map in qgis
#strava_stop_points_3857.to_file('R:/AdvancedCloaking/Figures/strava_stop_points_wd_3857.gpkg', driver='GPKG', layer='strava_stop_points_wd_3857')
#%% one stop to focus on in inset map
# stop_id 2796233325_mgat_2019-10-17 16:46:50
stop_id = strava_stop_points_3857[strava_stop_points_3857['stop_id']== '2796233325_mgat_2019-10-17 16:46:50']
print(stop_id.start_time.unique()[0])
print(stop_id.end_time.unique()[0])

# stop segment of this stop
strava_stop_segments_3857.head() # t_id is linked to start time
stop_segment = strava_stop_segments_3857[strava_stop_segments_3857['tid'] == '2796233325_mgat_2019-10-17 16:46:50' ]

# get trajectory
t = traj_collection_tc_lines_3857[traj_collection_tc_lines_3857['tid'] == stop_id.traj_id.unique()[0]]
t.explore()

#%% FIGURE ONE
import matplotlib.pyplot as plt
from mpl_toolkits.axes_grid1.inset_locator import inset_axes
from matplotlib_scalebar.scalebar import ScaleBar
import matplotlib.patheffects as path_effects
import contextily as ctx

fig, ax = plt.subplots(figsize=(10, 10))

# main map
traj_collection_tc_lines_3857.plot(ax=ax, color='black', edgecolor='none', alpha=0.15, label='Trajectory', zorder=1)
strava_stop_segments_3857.plot(ax=ax, color='blue', edgecolor='none', alpha=0.7, label='Stop Segment', zorder=2)
strava_stop_points_3857.plot(ax=ax, color='red', edgecolor='white', alpha=0.3, label='Stop Point', zorder=3)

ctx.add_basemap(ax, source=ctx.providers.CartoDB.PositronNoLabels)
# setting bounds to trajectories
bounds = traj_collection_tc_lines_3857.total_bounds  # [minx, miny, maxx, maxy]
offset=250
ax.set_xlim(bounds[0]-offset, bounds[2]+offset)  # minx, maxx
ax.set_ylim(bounds[1]-offset, bounds[3]+offset)  # miny, maxy

ax.grid(False)
ax.legend(loc='upper right', frameon=True)
scalebar = ScaleBar(1, location='lower right') 
ax.add_artist(scalebar)
ax.set_xticklabels([])  
ax.set_yticklabels([]) 

# inset map
inset_ax = inset_axes(ax, width='40%', height='50%', loc='lower left')
for spine in inset_ax.spines.values():
    spine.set_edgecolor('black')  

t.plot(ax=inset_ax, color='black', edgecolor='none', alpha=1, label='Trajectory', zorder = 1)
stop_segment.plot(ax=inset_ax, color='blue', edgecolor='none', label='Stop Segment', alpha=1, zorder = 2)
stop_id.plot(ax=inset_ax, color='red', edgecolor='white', alpha=1, label='Stop Point', zorder =3)

inset_ax.set_xlim(-15900, -15650) 
inset_ax.set_ylim(6716750, 6717000)
#title_text = inset_ax.set_title('Example stop', fontsize=12, loc='center')
#title_text.set_path_effects([
#    path_effects.withStroke(linewidth=3, foreground='white'),
#    path_effects.Normal()
#])
inset_ax.text(0.05, 0.95, 
    '(a) one stop segment',
    fontsize=12, weight='bold', transform=inset_ax.transAxes,
    path_effects=[path_effects.withStroke(linewidth=3, foreground='white')],
    ha='left', va='top'    
    )

inset_ax.legend(loc='lower left', frameon=False)#, title ='example stop')

ctx.add_basemap(inset_ax, source=ctx.providers.CartoDB.PositronNoLabels, attribution=False)
inset_ax.set_xticks([])
inset_ax.set_yticks([])

ax.indicate_inset_zoom(inset_ax, edgecolor='black', linewidth=1.5, alpha=1)

plt.savefig(f'R:/AdvancedCloaking/Figures/{output_folder_now}/{unix_timestamp}_stops_inset.png', dpi=300, bbox_inches='tight')  
plt.show()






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


#%% colour by  rank
rank_clustered_stppts_3857 = rank_clustered_stppts.to_crs(epsg=3857)
cluster_centroid_ranked_3857 = cluster_centroid_ranked.to_crs(epsg=3857)

#%% look into problem with centroids
c = clst.get_cluster_centroid(rank_clustered_stppts_3857)
c[['centroid_x', 'centroid_y']] # centroid caluclation is the same
#perhaps something went wrong when setting the centroid geometry and dropping duplicate 'centroids'
# set geometry to centroid
centroids = gpd.GeoDataFrame(rank_clustered_stppts_3857, geometry=gpd.points_from_xy(rank_clustered_stppts_3857['centroid_lng'], rank_clustered_stppts_3857['centroid_lat']))
print(centroids.crs)
centroids.set_crs(epsg=4326, inplace=True, allow_override=True)
print(centroids.crs)

# only keep one point per cluster
centroids.drop_duplicates(subset='cluster_id')
centroids.explore()

#%%
#m = rank_clustered_stppts_3857.explore(column='rank', cmap='Reds_r', tiles='CartoDB positron') # the more intense the colour the more significant the location
m = rank_clustered_stppts_3857.explore(column='rank', cmap='Set1', tiles='CartoDB positron') # distinct colours to distinguish between clusters more easily
#cluster_centroid_ranked_3857.explore(m=m, marker_kwds={'icon': 'star', 'color': 'black', 'size': 8})
# something wrong with centroid, centroid is just a cluster point, not the centroid
# not a big issue as further processing is not based on cluster centroid but rather MCP centroid
centroids.explore(m=m, marker_kwds={'icon': 'star', 'color': 'black', 'size': 8})

#%% centroid not useful on figure?
rank_clustered_stppts_3857.explore(column='rank', cmap='Set1', tiles='CartoDB positron') # distinct colours to distinguish between clusters more easily


#%% Convert rank to categorical if necessary
rank_clustered_stppts_3857['rank_c'] = rank_clustered_stppts_3857['rank'].astype('int').astype('category')
#rank_clustered_stppts_3857.explore(column='rank_c', cmap='Set1', tiles='CartoDB positron')
rank_clustered_stppts_3857.explore(column='rank_c', cmap='Reds_r', tiles='CartoDB positron')

#%%
centroids_3857 = centroids.to_crs(3857)
print(centroids_3857.crs)


#%% disgitinguish between stop clustered stop segments and noise stop segments
# link stop points to segments
#strava_stop_segments_3857.head()
#rank_clustered_stppts_3857.head() # stops that are not ranked have not been assigned a cluster, i.e., are noise
print(len(rank_clustered_stppts_3857))
print(rank_clustered_stppts_3857.stop_id.nunique())

print(len(strava_stop_segments_3857))
print(strava_stop_segments_3857.tid.nunique())

strava_stop_segments_3857['cluster'] = strava_stop_segments_3857['tid'].isin(rank_clustered_stppts_3857.stop_id.unique())
strava_stop_segments_3857.head()
#%%
strava_stop_segments_3857.groupby('cluster').size()
# colour stop segments by cluster column

#%% FIGURE 3: SIGNIFICANT LOCATIONS (CLUSTERING)
fig, ax = plt.subplots(figsize=(10, 10))

# main map
traj_collection_tc_lines_3857.plot(ax=ax, color='black', edgecolor='none', alpha=0.15, label='Trajectory', zorder=1)
strava_stop_segments_3857[strava_stop_segments_3857['cluster']==True].plot(ax=ax, color='green', edgecolor='none', alpha=0.7, label='significant stop segment', zorder=2)
strava_stop_segments_3857[strava_stop_segments_3857['cluster']!=True].plot(ax=ax, color='blue', edgecolor='none', alpha=0.7, label='noisey stop segment', zorder=2)
rank_clustered_stppts_3857.plot(ax=ax, color='Green', edgecolor='white', alpha=0.7, label='Cluster of stop points (ranked)', zorder=4)

# label clusters
for x, y, label in zip(centroids_3857.geometry.x, 
                       centroids_3857.geometry.y, 
                       centroids_3857['rank'].astype(int)):
    text = ax.text(x + 150, y +3, label, fontsize=12, ha='right', color='green', fontweight='bold', zorder=5)    
    text.set_path_effects([
        path_effects.withStroke(linewidth=3, foreground='white'),
        path_effects.Normal()
    ])


ctx.add_basemap(ax, source=ctx.providers.CartoDB.PositronNoLabels)
# legend not showing differences in green
ax.legend(loc='upper right', frameon=True)
scalebar = ScaleBar(1, location='lower right') 
ax.add_artist(scalebar)
ax.set_xticklabels([])  
ax.set_yticklabels([]) 

# inset map
inset_ax = inset_axes(ax, width='40%', height='50%', loc='lower left')

#traj_collection_tc_lines_3857.plot(ax=inset_ax, color='black', edgecolor='none', alpha=0.15, label='Trajectory', zorder=1)
rank_clustered_stppts_3857.plot(ax=inset_ax, color='Green', edgecolor='white', alpha=0.7, label='highest ranked cluster', zorder=4)
#strava_stop_segments_3857[strava_stop_segments_3857['cluster']==True].plot(ax=inset_ax, color='green', edgecolor='none', alpha=0.7, label='significant stop segment', zorder=2)

inset_ax.set_xlim(-15850, -15550) 
inset_ax.set_ylim(6716650, 6717050)

title_text = inset_ax.set_title('Example frequently visited location', fontsize=12, loc='center')
title_text.set_path_effects([
    path_effects.withStroke(linewidth=3, foreground='white'),
    path_effects.Normal()
])
inset_ax.text(0.05, 0.95, 
    '(a) stop points representing most significant location',#\n     polygon',
    fontsize=12, weight='bold', transform=inset_ax.transAxes,
    path_effects=[path_effects.withStroke(linewidth=3, foreground='white')],
    ha='left', va='top'    
    ) 

inset_ax.legend(loc='lower left', frameon=True)#, title ='example stop')


ctx.add_basemap(inset_ax, source=ctx.providers.CartoDB.PositronNoLabels)
inset_ax.set_xticks([])
inset_ax.set_yticks([])

ax.indicate_inset_zoom(inset_ax, edgecolor='black',linewidth=1.5, alpha=1)

#plt.savefig(f'R:/AdvancedCloaking/Figures/{output_folder_now}/{unix_timestamp}_Fig2_clusters_labels_inset.png', dpi=300, bbox_inches='tight')  
plt.show()

#%% distinct colours and inset
# ensure legends shows all colours
rank_classes = [1, 2, 3, 4, 5, 6, 7] 
rank_labels = ['Cluster 1', 'Cluster 2', 'Cluster 3', 'Cluster 4', 'Cluster 5', 'Cluster 6', 'Cluster 7']

# Create color mapping based on the colormap
colors = [plt.cm.Set1(i) for i in range(len(rank_classes))] 

fig, ax = plt.subplots(figsize=(10, 10))

# main map
traj_collection_tc_lines_3857.plot(ax=ax, color='black', edgecolor='none', alpha=0.15, label='Trajectory', zorder=1)
strava_stop_segments_3857.plot(ax=ax, color='blue', edgecolor='none', alpha=0.7, label='Stop Segment', zorder=2)
for i, color in enumerate(colors):
    rank_clustered_stppts_3857[rank_clustered_stppts_3857['rank_c'] == rank_classes[i]].plot(ax=ax, color=color, edgecolor='none', alpha=1, zorder=4)

# label clusters
for x, y, label in zip(centroids_3857.geometry.x, 
                       centroids_3857.geometry.y, 
                       centroids_3857['rank'].astype(int)):
    text = ax.text(x + 150, y +3, label, fontsize=12, ha='right', color='green', fontweight='bold', zorder=5)    
    text.set_path_effects([
        path_effects.withStroke(linewidth=3, foreground='white'),
        path_effects.Normal()
    ])


ctx.add_basemap(ax, source=ctx.providers.CartoDB.PositronNoLabels)

# legend not showing differences in green
legend_elements = [
    Line2D([0], [0], color='black', label='Trajectory', alpha=0.15),
    Line2D([0], [0], color='blue', label='Stop Segment', alpha=0.7),
]
for color, label in zip(colors, rank_labels):
    legend_elements.append(Line2D([0], [0], marker='o', color='w', markerfacecolor=color, markersize=10, label=label))
ax.legend(handles=legend_elements, loc='upper right', frameon=True) # colours do not seem to match perfectly

scalebar = ScaleBar(1, location='lower right') 
ax.add_artist(scalebar)
ax.set_xticklabels([])  
ax.set_yticklabels([]) 

# inset map
inset_ax = inset_axes(ax, width='40%', height='50%', loc='lower left')

#traj_collection_tc_lines_3857.plot(ax=inset_ax, color='black', edgecolor='none', alpha=0.15, label='Trajectory', zorder=1)
#strava_stop_segments_3857.plot(ax=inset_ax, color='blue', edgecolor='none', alpha=0.7, label='Stop Segment', zorder=2)
for i, color in enumerate(colors):
    rank_clustered_stppts_3857[rank_clustered_stppts_3857['rank_c'] == rank_classes[i]].plot(ax=inset_ax, color=color, edgecolor='none', alpha=1, label='highest ranked cluster', zorder=4)

inset_ax.set_xlim(-15850, -15550) 
inset_ax.set_ylim(6716650, 6717050)

title_text = inset_ax.set_title('Example frequently visited location', fontsize=12, loc='center')
title_text.set_path_effects([
    path_effects.withStroke(linewidth=3, foreground='white'),
    path_effects.Normal()
])
#inset_ax.legend(loc='lower left', frameon=True)#, title ='example stop')


ctx.add_basemap(inset_ax, source=ctx.providers.CartoDB.PositronNoLabels)
inset_ax.set_xticks([])
inset_ax.set_yticks([])

ax.indicate_inset_zoom(inset_ax, edgecolor='black')

plt.savefig(f'R:/AdvancedCloaking/Figures/{output_folder_now}/{unix_timestamp}_Fig2_clusters_disinct_inset.png', dpi=300, bbox_inches='tight')  
plt.show()

#%% FINAL FIGURE THREE inset for Greens
fig, ax = plt.subplots(figsize=(10, 10))

# main map
traj_collection_tc_lines_3857.plot(ax=ax, color='black', edgecolor='none', alpha=0.15, label='Trajectory', zorder=1)
#strava_stop_segments_3857.plot(ax=ax, color='blue', edgecolor='none', alpha=0.7, label='Stop Segment', zorder=2)
rank_clustered_stppts_3857.plot(ax=ax, column='rank_c', cmap='Greens_r', edgecolor='white', alpha=1, label='Cluster of stop points (ranked)', zorder=4)
strava_stop_segments_3857[strava_stop_segments_3857['cluster']==True].plot(ax=ax, color='green', edgecolor='none', alpha=0.7, label='Stop segment (significant)', zorder=2)
strava_stop_segments_3857[strava_stop_segments_3857['cluster']!=True].plot(ax=ax, color='blue', edgecolor='none', alpha=0.7, label='Stop segment (noise)', zorder=2)

# label clusters
for x, y, label in zip(centroids_3857.geometry.x, 
                       centroids_3857.geometry.y, 
                       centroids_3857['rank'].astype(int)):
    text = ax.text(x + 150, y +3, label, fontsize=12, ha='right', color='green', fontweight='bold', zorder=5)    
    text.set_path_effects([
        path_effects.withStroke(linewidth=3, foreground='white'),
        path_effects.Normal()
    ])


ctx.add_basemap(ax, source=ctx.providers.CartoDB.PositronNoLabels)
ax.grid(False)

# legend not showing differences in green
ax.legend(loc='upper right', frameon=True)
scalebar = ScaleBar(1, location='lower right') 
ax.add_artist(scalebar)
ax.set_xticklabels([])  
ax.set_yticklabels([]) 

# inset map
inset_ax = inset_axes(ax, width='40%', height='50%', loc='lower left')
for spine in inset_ax.spines.values():
    spine.set_edgecolor('black')  
#traj_collection_tc_lines_3857.plot(ax=inset_ax, color='black', edgecolor='none', alpha=0.15, label='Trajectory', zorder=1)
#strava_stop_segments_3857.plot(ax=inset_ax, color='blue', edgecolor='none', alpha=0.7, label='Stop Segment', zorder=2)
rank_clustered_stppts_3857.plot(ax=inset_ax, column='rank_c', cmap='Greens_r', edgecolor='white', alpha=1, label='Highest ranked cluster', zorder=4)

inset_ax.set_xlim(-15850, -15550) 
inset_ax.set_ylim(6716650, 6717050)

inset_ax.text(0.05, 0.95, 
    '(a) Stop points forming a \n      cluster at the most \n      frequently visited location',
    fontsize=12, weight='bold', transform=inset_ax.transAxes,
    path_effects=[path_effects.withStroke(linewidth=3, foreground='white')],
    ha='left', va='top', zorder=5    
    )
#inset_ax.legend(loc='lower left', frameon=True)#, title ='example stop')


ctx.add_basemap(inset_ax, source=ctx.providers.CartoDB.PositronNoLabels, attribution=False)
inset_ax.set_xticks([])
inset_ax.set_yticks([])

ax.indicate_inset_zoom(inset_ax, edgecolor='black', linewidth=1.5, alpha=1)


plt.savefig(f'R:/AdvancedCloaking/Figures/{output_folder_now}/{unix_timestamp}_Fig2_clusters_greens_inset.png', dpi=300, bbox_inches='tight')  

plt.show


#%% greens in legend
# ensure legends shows all greens
rank_classes = [1, 2, 3, 4, 5, 6, 7] 
rank_labels = ['Cluster 1', 'Cluster 2', 'Cluster 3', 'Cluster 4', 'Cluster 5', 'Cluster 6', 'Cluster 7']

# Create color mapping based on the colormap
colors = [plt.cm.Greens_r(i / len(rank_classes)) for i in range(len(rank_classes))]

fig, ax = plt.subplots(figsize=(10, 10))

# main map
traj_collection_tc_lines_3857.plot(ax=ax, color='black', edgecolor='none', alpha=0.15, label='Trajectory', zorder=1)
strava_stop_segments_3857.plot(ax=ax, color='blue', edgecolor='none', alpha=0.7, label='Stop Segment', zorder=2)
rank_clustered_stppts_3857.plot(ax=ax, column='rank_c', cmap='Greens_r', edgecolor='none', alpha=1, label='Cluster of stop points (ranked)', zorder=4)

# label clusters
for x, y, label in zip(centroids_3857.geometry.x, 
                       centroids_3857.geometry.y, 
                       centroids_3857['rank'].astype(int)):
    text = ax.text(x + 150, y +3, label, fontsize=12, ha='right', color='green', fontweight='bold', zorder=5)    
    text.set_path_effects([
        path_effects.withStroke(linewidth=3, foreground='white'),
        path_effects.Normal()
    ])


ctx.add_basemap(ax, source=ctx.providers.CartoDB.PositronNoLabels)

# legend not showing differences in green
legend_elements = [
    Line2D([0], [0], color='black', label='Trajectory', alpha=0.15),
    Line2D([0], [0], color='blue', label='Stop Segment', alpha=0.7),
]
for color, label in zip(colors, rank_labels):
    legend_elements.append(Line2D([0], [0], marker='o', color='w', markerfacecolor=color, markersize=10, label=label))
ax.legend(handles=legend_elements, loc='upper right', frameon=True) # colours do not seem to match perfectly

scalebar = ScaleBar(1, location='lower right') 
ax.add_artist(scalebar)
ax.set_xticklabels([])  
ax.set_yticklabels([]) 

# inset map
inset_ax = inset_axes(ax, width='40%', height='50%', loc='lower left')

#traj_collection_tc_lines_3857.plot(ax=inset_ax, color='black', edgecolor='none', alpha=0.15, label='Trajectory', zorder=1)
#strava_stop_segments_3857.plot(ax=inset_ax, color='blue', edgecolor='none', alpha=0.7, label='Stop Segment', zorder=2)
rank_clustered_stppts_3857.plot(ax=inset_ax, column='rank_c', cmap='Greens_r', alpha=1, label='Highest ranked cluster', zorder=4)

inset_ax.set_xlim(-15850, -15550) 
inset_ax.set_ylim(6716650, 6717050)

title_text = inset_ax.set_title('Example frequently visited location', fontsize=12, loc='center')
title_text.set_path_effects([
    path_effects.withStroke(linewidth=3, foreground='white'),
    path_effects.Normal()
])
#inset_ax.legend(loc='lower left', frameon=True)#, title ='example stop')


ctx.add_basemap(inset_ax, source=ctx.providers.CartoDB.PositronNoLabels)
inset_ax.set_xticks([])
inset_ax.set_yticks([])

ax.indicate_inset_zoom(inset_ax, edgecolor='black')


plt.savefig(f'R:/AdvancedCloaking/Figures/{output_folder_now}/{unix_timestamp}_Fig2_clusters_greens_inset_legend.png', dpi=300, bbox_inches='tight')  

plt.show








#%%#######################################################
#%% get health POI, match to building footprint, buffer footprint by 30m (or 50m)

#%% GET HEALTH POIs
%%time
import osmnx as ox
location = 'London, United Kingdom'
# healthcare-related POI tags
tags = {'amenity': ['baby_hatch', 'clinic', 'doctors', 'hospital', 'social_facility']}
# download healthcare POI
gdf_healthcare = ox.geometries_from_place(location, tags=tags)
print(len(gdf_healthcare)) # 1779 health POI for all of London
gdf_healthcare.head()

#%% osm building outlines downloaded from geofabrik
gdf_buildings = gpd.read_file('London_POI/25102024_greater-london-latest-free.shp/gis_osm_buildings_a_free_1.shp')
gdf_buildings.head().explore()

#%% link POIs to building footprints
# tidy up POI
gdf_healthcare.head()
gdf_healthcare.reset_index(inplace=True)
gdf_healthcare_poi = gdf_healthcare[['osmid', 'element_type', 'geometry', 'amenity', 'name', 'social_facility', 'healthcare' ]].copy()
del gdf_healthcare
#%% join point pois to building outlines
# look for point poi vs buidling poi
print(gdf_healthcare_poi.element_type.unique())
# node = point
# way = polygon
# relation = multipolygon
# look at relations
r = gdf_healthcare_poi[gdf_healthcare_poi['element_type']=='relation']
r.explore(color='red')


#%% split pois by relement type, keep ways and relation seperate from points
poi_polygon = gdf_healthcare_poi[(gdf_healthcare_poi['element_type'] == 'way') | (gdf_healthcare_poi['element_type'] == 'relation')]
poi_point = gdf_healthcare_poi[(gdf_healthcare_poi['element_type'] == 'node')]

if (len(poi_polygon) + len(poi_point)) == len(gdf_healthcare_poi):
    print('nothing lost')
else:
    print('lost some pois')
#%%
print(len(poi_polygon) == poi_polygon.osmid.nunique())
print(len(poi_point) == poi_point.osmid.nunique())
print(poi_point.osmid.nunique())

#%% join point poi to building footprint
%%time
pois_pb_sjoin = gpd.sjoin(gdf_buildings, poi_point, how='inner', predicate='intersects') # left to keep building footprint geometry
print(len(poi_point) == len(pois_pb_sjoin)) # false, i.e., some pois do not have a building footprint - investigate
print(len(poi_point) - len(pois_pb_sjoin))
print(len(pois_pb_sjoin))
print(pois_pb_sjoin.osmid.nunique())

pois_pb_sjoin.rename(columns={'name_right': 'name_poi'}, inplace=True)
m = pois_pb_sjoin.explore() # name right is name of poi
poi_point.explore(m=m, color='red')



#%%
if pois_pb_sjoin.osmid.nunique() != len(pois_pb_sjoin):
    print(len(pois_pb_sjoin))
    print(pois_pb_sjoin.osmid.nunique())
    duplicates_poi_pb_join = pois_pb_sjoin[pois_pb_sjoin.duplicated('osmid', keep=False)]
    print(len(duplicates_poi_pb_join)) #10 building geometries
    print(duplicates_poi_pb_join[duplicates_poi_pb_join['osmid'].isna()]) # every entry has an osmid
    print(duplicates_poi_pb_join.osmid.nunique())
    print(duplicates_poi_pb_join.groupby('osmid').size()) # 5 pois have been assigned 2 buildings each based on intersect
    
    # easy fix: disolve buildings with based on osmid
    duplicates_poi_pb_join_dis = duplicates_poi_pb_join.dissolve(by='osmid', aggfunc='sum') # aggfunc='sum' to prevent loss of osmid. osmid now in index
    # reset index to get osmid column back
    duplicates_poi_pb_join_dis.reset_index(inplace=True)
    print(len(duplicates_poi_pb_join)==len(duplicates_poi_pb_join_dis), 'expected False')
    print('number of duplicates dropped: ', len(duplicates_poi_pb_join) - len(duplicates_poi_pb_join_dis))
    print(len(duplicates_poi_pb_join_dis)==duplicates_poi_pb_join_dis.osmid.nunique(), 'expected True - after dissolving geometries based on poi osmid')
    print('number of pois where geometry had to be dissolved: ', duplicates_poi_pb_join_dis.osmid.nunique())

    # join back to df
    pois_pb_sjoin_ndp = pois_pb_sjoin.drop_duplicates(subset='osmid', keep=False) # removing all duplicate pois
    print(len(pois_pb_sjoin_ndp) == pois_pb_sjoin_ndp.osmid.nunique(), 'expected True - after removing duplicate pois')
    print('number of pois only assigned to one geometry: ', pois_pb_sjoin_ndp.osmid.nunique())

    pois_pb_sjoin_ndp_geom = pd.concat([pois_pb_sjoin_ndp, duplicates_poi_pb_join_dis]) # adding duplicated pois back to df
    print('expected true', len(pois_pb_sjoin_ndp_geom) == pois_pb_sjoin_ndp_geom.osmid.nunique())
    print(len(pois_pb_sjoin_ndp_geom))
    print(pois_pb_sjoin_ndp_geom.osmid.nunique())
    pois_pb_sjoin_ndp_geom.explore() # point pois assigned to building footprints


#########
#%% look for missing osm id
missing_rows = poi_point[~poi_point['osmid'].isin(pois_pb_sjoin_ndp_geom['osmid'])]

print(len(poi_point)==poi_point.osmid.nunique())
print(f'total number of point pois: {len(poi_point)}')
print(len(pois_pb_sjoin_ndp_geom)==pois_pb_sjoin_ndp_geom.osmid.nunique())
print(f'number of these assigned to buildings based on intersect: {len(pois_pb_sjoin_ndp_geom)}')
print(f'expected remaining numbers to be represented by polygons: {len(poi_point)-len(pois_pb_sjoin_ndp_geom)}')



print(len(missing_rows) == missing_rows.osmid.nunique())
print(missing_rows.osmid.nunique()) # 128
print(len(missing_rows))

print(f'number of missing rows identified: {len(missing_rows) == len(poi_point)-len(pois_pb_sjoin_ndp_geom)}, expected True')

missing_rows.explore(color='red') # building and point database might not be up to date - e.g., South camden center for health is permanentely closed plus there is no building footrpint

#%% increase buffer size up to 30m until poin poi is assigned to one building
# crs must be in m for buffering
missing_rows_27700 = missing_rows.to_crs(epsg=27700)
gdf_buildings_27700 = gdf_buildings.to_crs(epsg=27700)

poi_buffered = [] # list to store assigned pois

for i in np.arange(1, 5.5, 0.25): # increase buffer size in 0.25m steps to avoid assigning two buildings to the same poi
    print(f'buffer distance: {i}m')

    # (1) buffer - always buffer the original geometry OR always add 1m to buffer
    missing_rows_27700 = missing_rows_27700.set_geometry('geometry') # keeping original geometry
    
    missing_rows_27700['buffered'] = missing_rows_27700.geometry.buffer(i) # buffering
    missing_rows_27700['buffer_dist_m'] = i
    missing_rows_27700 = missing_rows_27700.set_geometry('buffered') # setting geometry to buffer
    
    # (2) spatial join
    pois_b_bldngftprnt = gpd.sjoin(gdf_buildings_27700, missing_rows_27700, how='inner', predicate='intersects') # left to keep building footprint geometry
    poi_buffered.append(pois_b_bldngftprnt) # store assigned pois

    # (3) update sample 
    missing_rows_27700 = missing_rows_27700[~missing_rows_27700['osmid'].isin(pois_b_bldngftprnt['osmid'])] # dropping assigned osmids from sample
    print(f'number of unassigned POIs remaining: {len(missing_rows_27700)}')
    print(f'number of points assigned: {len(pois_b_bldngftprnt)}')

#%%
poi_buffered_df = pd.concat(poi_buffered, ignore_index=True)
print(len(poi_buffered_df)==poi_buffered_df.osmid.nunique()==poi_buffered_df.osm_id.nunique())
print('number of records:', len(poi_buffered_df))
print('number of unique Pois', poi_buffered_df.osmid.nunique()) 
print('number of unique building ids: ', poi_buffered_df.osm_id.nunique())
print('number of pois still unassigned a polygon after buffering up to 5m: ', len(missing_rows_27700)) # should be 105, not 128

print(f'total number of pois expected: {len(missing_rows)}')
print(f'number of points processed: {len(poi_buffered_df)+len(missing_rows_27700)}')
print(f'number of pois as expected: {len(missing_rows) == len(poi_buffered_df)+len(missing_rows_27700)}')
poi_buffered_df.head()

#%% look at poi which has two buildings assigned - none when increasing buffer distance by 0.25m
#duplicates_poi = poi_buffered_df[poi_buffered_df.duplicated('osmid', keep=False)]
#duplicates_poi # osmid 8592077468

#%%
print(poi_buffered_df.groupby('buffer_dist_m').size())

import seaborn as sns
import matplotlib.pyplot as plt
sns.set_style('whitegrid')
sns.set_context('notebook')

sns.histplot(poi_buffered_df['buffer_dist_m'], bins=5, kde=False)

plt.xlabel('POI buffer distance in m')
plt.ylabel('Frequency')
plt.title('buffer distance required to intersect with a building footprint')

plt.show()


#%% BUFFER remaining pois to intesect with stop segments
missing_rows_27700['buffered'] = missing_rows_27700.geometry.buffer(20) 
missing_rows_27700.geometry = missing_rows_27700['buffered']

m = missing_rows_27700.explore()
missing_rows.explore(m=m, color='red')

#%% get percentage of points assigned to buildings in different distances
# total poi
nt_poi = poi_point.osmid.nunique()
print(f'total number of POINT health related pois: {nt_poi}')
# % of poi assigned to building footprint because they intersect with footprint
print(f'number of POINT health related pois matched to building footprint: {round((pois_pb_sjoin_ndp_geom.osmid.nunique()/nt_poi)*100,1)}%')

# % of poi assigned based on different buffer distances
poi_grouped = poi_buffered_df.groupby('buffer_dist_m').size().reset_index()
# Calculate the percentage based on the different total
poi_grouped['percentage'] = (poi_grouped[0] / nt_poi) * 100
print(f'total percentage of point pois assigned to building footpint based on up to 5m buffer {round((poi_buffered_df.osmid.nunique()/nt_poi)*100,1)}%')

#% poi not assigned 
print(f'percentage of point pois NOT assigned to building footpint {round((missing_rows_27700.osmid.nunique()/nt_poi)*100,1)}%')
print('these will be buffered 20m')



#%% fix geometry issue: rename geoemtry columns so that the geometry column for all four df is the same
for i in [poi_polygon, pois_pb_sjoin_ndp_geom, poi_buffered_df, missing_rows_27700]:
    print(i.crs)
    if i.geometry.name != 'geometry':
        print('must change name of geometry column')
        i.rename(columns={'geometry': 'geometry_raw', i.geometry.name:'geometry'}, inplace=True)
        # must set geometry column again
        #i.set_geometry('geometry')
        i.geometry = i['geometry']

        print(f'changed geometry column name to: {i.geometry.name}')
#%% merge polygon pois and point pois represented by polygons back together
print(len(poi_polygon) + len(poi_point) == poi_polygon.osmid.nunique() + poi_point.osmid.nunique(), 'no duplicate poi geometries')
n_poi = poi_polygon.osmid.nunique() + poi_point.osmid.nunique()

print('expected length', len(poi_polygon) + len(poi_point))
print('expected number of total poi', n_poi)

# polygon pois: poi_polygon

# node pois
print('expected number of point pois: ', poi_point.osmid.nunique())

# pois intersecting with  building footprints: pois_pb_sjoin_ndp_geom
# pois within 5m to a building: poi_buffered_df
# pois buffered: missing_rows_27700



print(len(poi_polygon)+ len(pois_pb_sjoin_ndp_geom)+ len(poi_buffered_df)+ len(missing_rows_27700), f'expected {n_poi}')
print('points only: ', len(pois_pb_sjoin_ndp_geom)+ len(poi_buffered_df)+ len(missing_rows_27700), f'expected {poi_point.osmid.nunique()}')
# pois_pb_sjoin_ndp_geom must be correct
print(len(pois_pb_sjoin_ndp_geom))
# poi_buffered_df +  missing_rows_27700 = 128
print(len(poi_buffered_df))
print(len(missing_rows_27700)) # 128, should be 105!

print(f'number of points processed: {len(poi_buffered_df)+len(missing_rows_27700)}')

for i in [poi_polygon, pois_pb_sjoin_ndp_geom, poi_buffered_df, missing_rows_27700]:
    print(i.crs)
    if i.crs != 27700:
        i.to_crs(27700, inplace=True)
        print(f'crs changed to {i.crs}')

poi_polygons = pd.concat([poi_polygon, pois_pb_sjoin_ndp_geom, poi_buffered_df, missing_rows_27700])
print(len(poi_polygons) == (len(poi_polygon) + len(poi_point)))

print(poi_polygons.osmid.nunique() == len(poi_polygons))
print(poi_polygons.osmid.nunique())
print(len(poi_polygons))
print(poi_polygon.osmid.nunique())
#%%
print('final df', poi_polygons.geometry.geom_type.unique())

print(len(poi_polygons))
print(len(poi_polygon)+len(poi_point))


#%% poi on map before and after adding building footprint
import folium
m = poi_polygons.explore(color='red') # pois with building outline
gdf_healthcare_poi.explore(m=m) # raw poi
folium.LayerControl().add_to(m)
m

#%% must buffer poi polygons (30m)
print(poi_polygons.crs)# should be 27700 to be in m

buffer_dist_m = 30
poi_polygons['buffered'] = poi_polygons.geometry.buffer(buffer_dist_m)
poi_polygons['geom_buffer_dist_m'] = buffer_dist_m
poi_polygons_buffered = poi_polygons.set_geometry('buffered') # setting geometry to buffer
m = poi_polygons_buffered.explore() 
poi_polygons.explore(m=m, color='red')


#%% health POI at any stop
print(poi_polygons.crs)
print(poi_polygons_buffered.crs)

poi_polygons_3857 = poi_polygons.to_crs(3857)
poi_polygons_buffered_3857 = poi_polygons_buffered.to_crs(3857)

print(poi_polygons_3857.crs)
print(poi_polygons_buffered_3857.crs)


#%%
#%% get bounds of inset 1
i1 = poi_polygons_buffered_3857[poi_polygons_buffered_3857['name']=='Brunswick Medical Centre']
bounds_i1 = i1.total_bounds  # [minx, miny, maxx, maxy]
t1 = traj_collection_tc_lines_3857[traj_collection_tc_lines_3857['tid']=='3174228945_mgat']

m = poi_polygons_buffered_3857.explore()
poi_polygons_3857.explore(m=m)
traj_collection_tc_lines_3857.explore(m=m, color='black')
strava_stop_segments_3857.explore(m=m, color='red')
# Brunswick Medical centre
# stop segment 1: tid 3174228945_mgat_2020-03-11 13:42:58
# stop segment 2: tid 3174228945_mgat_2020-03-11 13:32:41
# trajectory: 3174228945_mgat

#%% get bounds for inset 2
# Regents Park Practice
i2_poi_nd = poi_point[poi_point['name']=='Regents Park Practice']
i2_poi_plygn = poi_polygons_3857[poi_polygons_3857['name_poi']=='Regents Park Practice']
i2_poi_plygn_b = poi_polygons_buffered_3857[poi_polygons_buffered_3857['name_poi']=='Regents Park Practice']
for i in [i2_poi_nd, i2_poi_plygn, i2_poi_plygn_b]:
    print(i.crs)
    if i.crs != 3857:
        i.to_crs(3857, inplace=True)
        print(f'changed crs to {i.crs}')

i2_bounds = i2_poi_plygn_b.total_bounds

m= poi_polygons_3857.explore()
poi_point.explore(m=m, color='red')


#%% FIGURE 5 SENSITIVE POIs
# polygons are causing legend issues --> manually create legend entry for polygons
import matplotlib.pyplot as plt
import geopandas as gpd
from matplotlib.lines import Line2D
from matplotlib_scalebar.scalebar import ScaleBar
import contextily as ctx

fig, ax = plt.subplots(figsize=(10, 10))

# main map: sensitive pois
poi_polygons_buffered_3857.plot(ax=ax, color='#4B0082', edgecolor='none', alpha=0.7, zorder=1)
poi_polygons_3857.plot(ax=ax, color='purple', edgecolor='white', alpha=1, zorder=2)

# main map: trajectories and stop segments
traj_collection_tc_lines_3857.plot(ax=ax, color='black', edgecolor='none', alpha=0.15, zorder=3)
strava_stop_segments_3857.plot(ax=ax, color='blue', edgecolor='none', alpha=0.7, zorder=4)

# setting bounds to trajectories
bounds = traj_collection_tc_lines_3857.total_bounds  # [minx, miny, maxx, maxy]
ax.set_xlim(bounds[0]-offset, bounds[2]+offset)  # minx, maxx
ax.set_ylim(bounds[1]-offset, bounds[3]+offset)  # miny, maxy

# adding basemap
ctx.add_basemap(ax, source=ctx.providers.CartoDB.PositronNoLabels)
ax.grid(False)

# custom legend handles
handles = [
    Line2D([0], [0], color='purple', alpha=1, lw=10, label='Sensitive POI'),
    Line2D([0], [0], color='#4B0082', alpha=0.7, lw=10, label='Buffer zone of sensitive POI'),
    Line2D([0], [0], color='black', alpha=0.15, lw=2, label='Trajectory'),
    Line2D([0], [0], color='blue', alpha=0.7, lw=2, label='Stop Segment'),
]

ax.legend(handles=handles, loc='upper right', frameon=True, framealpha=1)

# adding scalebar
scalebar = ScaleBar(1, location='lower right') 
ax.add_artist(scalebar)

# hiding tick labels for privacy
ax.set_xticklabels([])  
ax.set_yticklabels([])


# inset 1: stop segment crossing sensitive POI
# only show that poi and one trajectory?
inset_ax = inset_axes(ax, width='30%', height='40%', loc='lower left')
for spine in inset_ax.spines.values():
    spine.set_edgecolor('black')  

poi_polygons_buffered_3857.plot(ax=inset_ax, color='#4B0082', edgecolor='none', alpha=0.7, zorder=1)
poi_polygons_3857.plot(ax=inset_ax, color='purple', edgecolor='white', alpha=1, zorder=2)
t1.plot(ax=inset_ax, color='black', edgecolor='none', alpha=0.15, zorder=3)
strava_stop_segments_3857.plot(ax=inset_ax, color='blue', edgecolor='none', alpha=0.7, zorder=4)

i1_offset=100
inset_ax.set_xlim(bounds_i1[0]-i1_offset, bounds_i1[2]+i1_offset)  # minx, maxx
inset_ax.set_ylim(bounds_i1[1]-i1_offset, bounds_i1[3]+i1_offset)  # miny, maxy

#title_text = inset_ax.set_title('Stop in proximity to a sensitive POI', fontsize=12, loc='center')
#title_text.set_path_effects([path_effects.withStroke(linewidth=3, foreground='white'), path_effects.Normal()])
inset_ax.text(0.05, 0.95, 
    #'(b) Stop in proximity\n\t\tto a sensitive POI', #tabs showing as squares
    '(b) Stop in proximity\n      to a sensitive POI',
    fontsize=12, weight='bold', transform=inset_ax.transAxes,
    path_effects=[path_effects.withStroke(linewidth=3, foreground='white')],
    ha='left', va='top'    
    )

#inset_ax.legend(loc='lower left', frameon=False)#, title ='example stop')

ctx.add_basemap(inset_ax, source=ctx.providers.CartoDB.PositronNoLabels, attribution=False)
inset_ax.set_xticks([])
inset_ax.set_yticks([])

ax.indicate_inset_zoom(inset_ax, edgecolor='black', linewidth=1.5, alpha=1)



# inset 2: point POI represented by buffered building footprint
i2_ax = inset_axes(ax, width='30%', height='40%', loc='upper left')

for spine in i2_ax.spines.values():
    spine.set_edgecolor('black')  

i2_poi_plygn_b.plot(ax=i2_ax, color='#4B0082', edgecolor='none', alpha=0.7, zorder=1, label='buffer of POI')
i2_poi_plygn.plot(ax=i2_ax, color='purple', edgecolor='white', alpha=1, zorder=2, label='building footprint for POI')
i2_poi_nd.plot(ax=i2_ax, color='black', edgecolor='white', alpha=1, zorder=3, label ='POI as node')

# add line to visualise buffer distance
# get parameters for line
polygon = i2_poi_plygn_b.geometry.iloc[0]
centroid = polygon.centroid
rightmost_x = max(polygon.exterior.xy[0])
x, y = polygon.exterior.xy
# draw line and add text
i2_ax.plot([centroid.x, rightmost_x], [centroid.y, centroid.y], color='black', linewidth=2, linestyle= '--', zorder=1, label='buffer distance')
i2_ax.text((centroid.x + rightmost_x) / 2, centroid.y + 5, f'{buffer_dist_m}m', fontsize=12, ha='left', color='white')


i2_offset=50
i2_ax.set_xlim(i2_bounds[0]-i2_offset, i2_bounds[2]+i2_offset)  # minx, maxx
i2_ax.set_ylim(i2_bounds[1]-i2_offset, i2_bounds[3]+i2_offset)  # miny, maxy

i2_ax.text(0.05, 0.95, 
    '(a) Node represented by\n     polygon',
    fontsize=12, weight='bold', transform=i2_ax.transAxes,
    path_effects=[path_effects.withStroke(linewidth=3, foreground='white')],
    ha='left', va='top'    
    )

i2_ax.legend(loc='lower left', frameon=False)#, title ='Legend')

ctx.add_basemap(i2_ax, source=ctx.providers.CartoDB.PositronNoLabels, attribution=False)
i2_ax.set_xticks([])
i2_ax.set_yticks([])

ax.indicate_inset_zoom(i2_ax, edgecolor='black', linewidth=1.5, alpha=1)


plt.savefig(f'R:/AdvancedCloaking/Figures/{output_folder_now}/{unix_timestamp}_stops_sensitivePOI.svg', dpi=300, bbox_inches='tight')  
plt.show()





#%% trajectory segmentation
print(type(traj_collection))
print(traj_collection)
print(traj_collection.trajectories[0])
#%% 17:33
%%time
# (1) splitting at observation gaps: 1 hour
trips = mpd.ObservationGapSplitter(traj_collection).split(gap=timedelta(minutes=60))
print('number of segments added based on an 1 hour observation gap:', len(trips)-len(traj_collection))
trips # 1 more
#%% look at split trajectory (for figure)
trips_lines = trips.to_traj_gdf()
# to_point_gdf

#%% look at full trajectory of the split segment
split_segment_id = trips_lines[~trips_lines['tid'].str.endswith('0')].tid.unique()[0][:-2]
split_segment = trips_lines[trips_lines['tid'].str.startswith(split_segment_id)]
split_segment.explore(column='tid', cmap='Set1', legend=True, tiles='CartoDB positron')
#%% set crs for mapping
split_segment_3857 = split_segment.to_crs(3857)
split_segment_3857['segment'] = ['segment A', 'segment B']
split_segment_3857
#%% look at same trajectory before splitting
day_segments = traj_collection_tc_lines_3857[traj_collection_tc_lines_3857['tid']==split_segment_id]
day_segments_3857 = day_segments.to_crs(3857)
day_segments_3857.explore()

#%% (2) splitting at stops: 90 seconds in 50m
%%time
trips_stops = mpd.StopSplitter(trips).split(max_diameter=50, min_duration=timedelta(minutes=1.5)) #, min_length=0)
print('number of segments added based on segmentation at stops:', len(trips_stops)-len(trips)) # 431
print(trips_stops) # 557 trajectories vs 126
trips_stops_lines = trips_stops.to_traj_gdf()
trips_stops_lines_3857 = trips_stops_lines.to_crs(3857)
#%% only look at specific trajectory
trips_stops_lines_3857_id = trips_stops_lines_3857[trips_stops_lines_3857['tid'].str.startswith(split_segment_id)]
#%%
trips_stops_lines_3857_id['segment'] = ['movement A1', 'movement B1', 'movement B2', 'movement B3', 'movement B4', 'movement B5', 'movement B6']
trips_stops_lines_3857_id.explore(tooltip='segment', column='segment', cmap='Set1', legend=True, tiles='CartoDB positron')


#%%
m=day_segments_3857.explore(color='black', style_kwds={'weight': 15, 'opacity': 0.5 }, tiles='CartoDB positron')
trips_stops_lines_3857_id.explore(m=m, column='tid', cmap='Set1', style_kwds={'weight': 5}, legend=True, tiles='CartoDB positron')
#%%
#%% find missing trajectory points (i.e. stop segments)
%%time
# specific trajectory
my_traj = traj_collection.get_trajectory('2772834906_mgat')
detector = mpd.TrajectoryStopDetector(my_traj)
missing_stop_segments = detector.get_stop_segments(
    min_duration=timedelta(seconds=90), max_diameter=50)

missing_stop_segments_lines = missing_stop_segments.to_traj_gdf()
missing_stop_segments_lines_3857 = missing_stop_segments_lines.to_crs(3857)
#%%
missing_stop_segments_lines_3857['segment']=['stop B1', 'stop B2', 'stop B3', 'stop B4', 'stop B5', 'stop B6']

#%%
m = trips_stops_lines_3857_id.explore(color='blue', alpha=0.3, name='movement')
missing_stop_segments_lines_3857.explore(m=m, color='red', alpha=0.3, name='stops')

folium.LayerControl().add_to(m)
m

#%% select missing stops in the south
stops_south = missing_stop_segments_lines_3857[missing_stop_segments_lines_3857['tid'].isin(['2772834906_mgat_2019-10-08 12:54:43', '2772834906_mgat_2019-10-08 12:57:41', '2772834906_mgat_2019-10-08 13:01:23', '2772834906_mgat_2019-10-08 15:15:03' ])]
stops_south.explore()
#%%
stops_north = missing_stop_segments_lines_3857[~missing_stop_segments_lines_3857['tid'].isin(['2772834906_mgat_2019-10-08 12:54:43', '2772834906_mgat_2019-10-08 12:57:41', '2772834906_mgat_2019-10-08 13:01:23', '2772834906_mgat_2019-10-08 15:15:03' ])]
stops_north.explore()
#%% final figure for segmentation
import matplotlib.cm as cm
#%%
fig, axs = plt.subplots(1, 3, figsize=(11, 8)) 

# (a) "raw" trajectory
# lines
day_segments_3857.plot(ax=axs[0], color='black', alpha=.3, zorder=1)
ctx.add_basemap(axs[0], source=ctx.providers.CartoDB.PositronNoLabels)#, attribution=False)
axs[0].set_xticks([])
axs[0].set_yticks([])
axs[0].set_title('(a) daily trajectory')#, fontsize=16)
#axs[0].text(-1, -0.02, '1 trajectory', ha='center', va='top', transform=axs[1].transAxes)

# points

# (b) segmented at gaps
# lines
split_segment_3857.plot(column='segment', ax=axs[1], cmap='seismic', alpha=1, zorder=1, legend=False)

ctx.add_basemap(axs[1], source=ctx.providers.CartoDB.PositronNoLabels, attribution=False)
axs[1].set_xticks([])
axs[1].set_yticks([])
axs[1].set_title('(b) split at observation gap')#, fontsize=16)
#axs[1].text(0.5, -0.02, '2 sub-trajectories', ha='center', va='top', transform=axs[1].transAxes)

# labels insted of legend
x_adjustments = [-450, -10]  
y_adjustments = [0, 0]     
# label color matching cmap
seismic = cm.get_cmap('seismic', 2)  
# labeling
for i, (x, y, label) in enumerate(zip(split_segment_3857.geometry.centroid.x,  
                                       split_segment_3857.geometry.centroid.y,
                                       split_segment_3857['segment'])): 
    color = seismic(i) 
    text = axs[1].annotate(
        label,
        xy=(x + x_adjustments[i], y + y_adjustments[i]), 
        fontsize=10,
        ha='left',
        color=color,
        path_effects=[path_effects.withStroke(linewidth=4, foreground='white')])
    text.set_alpha(0.7) 

# points

# (c) split at stops
#trips_stops_lines_3857_id.plot(column='segment', ax=axs[2], cmap='viridis', alpha=1, zorder=1, legend=True)
trips_stops_lines_3857_id.plot(ax=axs[2], color='black', alpha=.3, label='movement segment',legend=True)
missing_stop_segments_lines_3857.plot(ax=axs[2], color='blue', label='stop segment', legend=True)
ctx.add_basemap(axs[2], source=ctx.providers.CartoDB.PositronNoLabels, attribution=False)
axs[2].set_xticks([])
axs[2].set_yticks([])
axs[2].set_title('(c) split at stops')#, fontsize=16)
axs[2].legend(loc='lower left', frameon=True)#, title ='Legend')
#axs[2].text(2, -0.02, '7 sub-trajectories', ha='center', va='top', transform=axs[1].transAxes)

# inset for (c)
inset_ax = inset_axes(axs[2], width='250%', height='250%', loc='lower left', bbox_to_anchor=(1.05, 0.05, 0.3, 0.4), bbox_transform=axs[2].transAxes)

for spine in inset_ax.spines.values():
    spine.set_edgecolor('black')  

#trips_stops_lines_3857_id.plot(column='segment', ax=inset_ax, cmap='viridis', alpha=1, zorder=1, legend=False)
trips_stops_lines_3857_id.plot(ax=inset_ax, color='black', alpha=.3, label='movement segment',legend=True)
stops_north.plot(ax=inset_ax, color='blue', label='stop segment', legend=True)

# Set inset limits
south_offset = 50
# setting bounds to trajectories
bounds_south = stops_north.total_bounds  # [minx, miny, maxx, maxy]
inset_ax.set_xlim(bounds_south[0]-south_offset, bounds_south[2]+south_offset)  # minx, maxx
inset_ax.set_ylim(bounds_south[1]-south_offset, bounds_south[3]+south_offset)  # miny, maxy

# Title for inset
#inset_ax.text(0.05, 0.95, 'movement and stop segments',
#              fontsize=12, weight='bold', transform=inset_ax.transAxes,
#              path_effects=[path_effects.withStroke(linewidth=3, foreground='white')],
#              ha='left', va='top')
for x, y, label in zip(trips_stops_lines_3857_id.geometry.centroid.x, 
                        trips_stops_lines_3857_id.geometry.centroid.y, 
                        trips_stops_lines_3857_id['segment']):
    text = inset_ax.annotate(label, xy=(x +10, y + 0.01), fontsize=10, ha='left', color='black',
    path_effects=[path_effects.withStroke(linewidth=4, foreground='white')])
    text.set_alpha(0.7)
# get missing movement segments
for x, y, label in zip(trips_stops_lines_3857_id.geometry.centroid.x, 
                        trips_stops_lines_3857_id.geometry.centroid.y, 
                        trips_stops_lines_3857_id['segment']):
    text = inset_ax.annotate(label, xy=(x +10, y -180), fontsize=10, ha='left', color='black',path_effects=[path_effects.withStroke(linewidth=4, foreground='white')])
    text.set_alpha(0.7)

for line, label in zip(trips_stops_lines_3857_id.geometry, 
                        trips_stops_lines_3857_id['segment']):
    end_point = line.coords[-1]  
    x, y = end_point
    text = inset_ax.annotate(
        label,
        xy=(x -80, y -70),  
        fontsize=10,
        ha='left',
        color='black',
        path_effects=[path_effects.withStroke(linewidth=4, foreground='white')])
    text.set_alpha(0.7)

# label stop segments
for x, y, label in zip(stops_north.geometry.centroid.x, 
                        stops_north.geometry.centroid.y, 
                        stops_north['segment']):
    inset_ax.annotate(label, xy=(x -10, y + 0.01), fontsize=10, ha='right', color='blue', path_effects=[path_effects.withStroke(linewidth=4, foreground='white')])

# Adding basemap to inset
ctx.add_basemap(inset_ax, source=ctx.providers.CartoDB.PositronNoLabels, attribution=False)
inset_ax.set_xticks([])
inset_ax.set_yticks([])

# Indicate zoom area
axs[2].indicate_inset_zoom(inset_ax, edgecolor='black', linewidth=1.5, alpha=1)


#plt.tight_layout()
plt.subplots_adjust(wspace=0.02) 
plt.savefig(f'R:/AdvancedCloaking/Figures/{output_folder_now}/{unix_timestamp}_segmentation.svg', dpi=300, bbox_inches='tight')  

plt.show()

#%% get length and number of trajectories

print(f'length of total: {day_segments_3857.length.unique()}')
print(f'length of splits: {split_segment_3857.length.unique()}')
print(f'number of movement segments {trips_stops_lines_3857_id.tid.nunique()}')
print(f'number of stop segments {missing_stop_segments_lines_3857.tid.nunique()}')

print(f'median length of movement segments {trips_stops_lines_3857_id.length.median()}')
print(f'median length of stop segments {missing_stop_segments_lines_3857.length.median()}')




#%% combine movement and stop segments to link to sensitive pois
%%time
# find missing trajectory points (i.e. stop segments) for all trajectories
print(traj_collection)
detector = mpd.TrajectoryStopDetector(traj_collection)
all_missing_stop_segments = detector.get_stop_segments(min_duration=timedelta(seconds=90), max_diameter=50)
print(all_missing_stop_segments) # should be more trajectories than before
all_missing_stop_segments_lines = all_missing_stop_segments.to_traj_gdf()
print(len(all_missing_stop_segments_lines))
all_missing_stop_segments_pts = all_missing_stop_segments.to_point_gdf()
#%%
all_missing_stop_segments_pts.reset_index(inplace=True)
# points of stop segments can be grouped by tid to identify stops --> tid= segment id
#%% combine stops and movement
all_missing_stop_segments_pts['segment_type'] ='stop'
all_missing_stop_segments_lines['segment_type'] ='stop'

print(trips_stops)
trips_stops_points = trips_stops.to_point_gdf()
trips_stops_points.reset_index(inplace=True)
trips_stops_points['segment_type'] ='movement'
trips_stops_lines['segment_type'] ='movement'
trips_stops_points.head()
#%% combine stops and movement
t_segments = pd.concat([trips_stops_points, all_missing_stop_segments_pts])
#t_segments.head()
t_segments.sample(n=20000).explore(column='segment_type', cmap='Set1')
#%% segment id is the same for points and lines. Work with lines to identify segments to be removed, then remove points based on segment id
#trips_stops_lines.head()
#all_missing_stop_segments_lines.head()
t_segments_lines = pd.concat([trips_stops_lines, all_missing_stop_segments_lines])
t_segments_lines.explore(column='segment_type', cmap='Set1')
# order segments by time - so that stops and movement segments are in correct order
# datetime , then tid
#%% find longer stops intersecting with sensitive POIs
# buffer of POI
poi_polygons_buffered
# longer stops
strava_stop_segments_27700 = strava_stop_segments.to_crs(27700)
# identify stop segments intersecting with buffered pois
strava_stop_segments_27700['intersects_poi'] = strava_stop_segments_27700.apply(
    lambda line: poi_polygons_buffered.geometry.intersects(line.geometry).any(),
    axis=1)
print(strava_stop_segments_27700.intersects_poi.unique())
#%%
m = poi_polygons_buffered.explore(tiles='CartoDB positron')
strava_stop_segments_27700.explore(m=m, column='intersects_poi', cmap='Set1')

#%% only interested in stop segments where intersect is true
strava_stop_segments_27700_poi = strava_stop_segments_27700[strava_stop_segments_27700['intersects_poi'] ==True]
print(len(strava_stop_segments_27700_poi))
strava_stop_segments_27700_poi.head()
#%% find matching segments (spatial and temporal, and user for other data samples)
# sensitive trajectories: strava_stop_segments_27700_poi
# segments: t_segments_lines

# temporal only approach: start time could be the same
merged_df = pd.merge(strava_stop_segments_27700_poi, t_segments_lines, on='tid', how='inner')
print(len(strava_stop_segments_27700_poi))
print(len(merged_df)) # only two have the same start time

#%% spatial approach
# get both gdf in same crs
t_segments_lines_27700 = t_segments_lines.to_crs(27700)
# lines must partiall overlap
m = t_segments_lines_27700.explore(color='yellow', tiles='CartoDB positron')
m
#%% total alignment, but could be for multiple entries in one df
strava_stop_segments_27700_poi.explore(m=m, color='red')
#%%spatial join?
sjoined_gdf = gpd.sjoin(strava_stop_segments_27700_poi, t_segments_lines_27700, how='inner', predicate='intersects')
print(len(sjoined_gdf))
#%% spatial join 
#m = t_segments_lines_27700.explore(color='yellow', tiles='CartoDB positron')
m = t_segments_lines_27700.explore(column='tid', cmap='Set1', legend=False, 
                tiles='CartoDB.Positron')
strava_stop_segments_27700_poi.explore(m=m, color='black', alpha=.5, linewidth=50)
sjoined_gdf.explore(m=m, color='blue', alpha=.5)
folium.LayerControl().add_to(m)
m # perfect alignment of stop segments and spatial join
#%% spatial join works, look at segment ids
sjoined_gdf.head() #_left and _right?
#%%
print(sjoined_gdf['tid_left'].equals(sjoined_gdf['tid_right'])) # does not have to be the same
# only interested in the from the segmented trajectory
# which is t_segments_lines_27700, aka tid_right
#%%
print(len(strava_stop_segments_27700_poi))
print(strava_stop_segments_27700_poi.tid.nunique())
print(sjoined_gdf['tid_left'].nunique())
print(sjoined_gdf['tid_right'].nunique())
sjoined_gdf.groupby('tid_left')['tid_right'].nunique() # each stop segment at a poi (tid_left) has multiple trajectory segments assigned
# too many trajectory segments assigned per poi?
#%%
print(len(sjoined_gdf))
print(sjoined_gdf.geometry.nunique())
print(strava_stop_segments_27700_poi.length.median())

#%% lengths of trajectory segments 
print(t_segments_lines_27700.length.min()) # 0.06m is not useful
print(t_segments_lines_27700.length.median())
len(t_segments_lines_27700[t_segments_lines_27700['length']<50]) # 108 segments under 50m

#%% better to do it by stop id, so that segments directly before and after can be identified
# trajectory segments: t_segments_lines_27700
# stop segments at sensitive poi: strava_stop_segments_27700_poi

# get more generic id to match stop segments to main trajectory segments
t_segments_lines_27700['id'] = t_segments_lines_27700['tid'].str.extract(r'(^[^_]*_mgat)')
strava_stop_segments_27700_poi['id'] = strava_stop_segments_27700_poi['tid'].str.extract(r'(^[^_]*_mgat)')


# make a copy of geometry_right to keep after join
strava_stop_segments_27700_poi['geometry_stop'] = strava_stop_segments_27700_poi['geometry']

# intersect lines of stops at sensitive points with lines of trajectory segments
# group by id, only lines with the same "main" id should be intersected
grouped = strava_stop_segments_27700_poi.groupby('tid')
poi_segments_l = []

for stopseg, group in grouped:
    print(f'tid of stop segment: {stopseg}')
    # get matching trajectory segments
    stopseg_id = group.id.unique()[0]
    t_segments_id = t_segments_lines_27700[t_segments_lines_27700['id']== stopseg_id]
    # sort by start time, reset index
    t_segments_id.sort_values(by='start_t', ascending=True, inplace=True)
    t_segments_id.reset_index(drop=True, inplace=True)
    t_segments_id.reset_index(drop=False, inplace=True)

   
    # join stop segment(s) to trajectory
    segments_joined = gpd.sjoin(t_segments_id, group, how='inner', predicate='intersects')
    # get length of intersecting lines
    segments_joined['intersection'] = segments_joined.apply(lambda row: row['geometry'].intersection(row['geometry_stop']), axis=1)
    segments_joined['intersection_length'] = segments_joined['intersection'].length

    # only keep intersections of at least 0.5 meter
    final_segments_joined = segments_joined[segments_joined['intersection_length'] >= 0.5]
    print('number of segments not matching stop segment', len(segments_joined) - len(final_segments_joined))

    # if segment length is under 500m: identify previous/next subtrajectory
    # to get previous segment: index.min() - 1
    # to get next segment: index.max() + 1
    final_segments_joined['segment_poi']='direct'

    last_segment = final_segments_joined['index'].max()
    first_segment = final_segments_joined['index'].min().min()
    final_segments_joined['segment_poi_order'] = final_segments_joined['index'].apply(lambda x: 'last' if x == last_segment 
                                else 'first' if x == first_segment 
                                else 'inbetween')

    i_p_segment = first_segment - 1
    i_n_segment = last_segment + 1
    print(f'index of previous segment: {i_p_segment}')
    print(f'index of next segment: {i_n_segment}')

    # getting previous/next segment if length of segment is under 500m
    seg_first = final_segments_joined[(final_segments_joined['segment_poi_order'] == 'first') & (final_segments_joined['length_left'] < 500)]
    seg_last = final_segments_joined[(final_segments_joined['segment_poi_order'] == 'last') & (final_segments_joined['length_left'] < 500)]
    # rename columns for concat
    final_segments_joined.rename(columns={'tid_left': 'tid', 'start_t_left': 'start_t', 'end_t_left':'end_t', 'length_left':'length', 'direction_left':'direction', 'id_left':'id'}, inplace=True)


    if not seg_first.empty:
        previous_seg = t_segments_id[t_segments_id['index']==i_p_segment]
        previous_seg['segment_poi']='before'
        previous_seg['segment_poi_order']='before'
        print('found previous segment')
        if (previous_seg['length']<10).any():
            print('previous segment is too short')
            # get previous segment
            previous_seg_2 = t_segments_id[t_segments_id['index']==i_p_segment-1]
            previous_seg_2['segment_poi']='before 2'
            previous_seg_2['segment_poi_order']='before 2'
            previous_seg = pd.concat([previous_seg, previous_seg_2],axis=0, ignore_index=True)
        print('joining previous segment to gdf')
        final_segments_joined = pd.concat([final_segments_joined, previous_seg], axis=0, ignore_index=True)

    if not seg_last.empty:
        next_seg = t_segments_id[t_segments_id['index']==i_n_segment]
        next_seg['segment_poi']='after'
        next_seg['segment_poi_order']='after'
        if (next_seg['length']<10).any():
            # get previous segment
            next_seg_2 = t_segments_id[t_segments_id['index']==i_n_segment+1]
            next_seg_2['segment_poi']='after 2'
            next_seg_2['segment_poi_order']='after 2'
            next_seg = pd.concat([next_seg, next_seg_2],axis=0, ignore_index=True)
        final_segments_joined = pd.concat([final_segments_joined, next_seg], axis=0, ignore_index=True)

    poi_segments_l.append(final_segments_joined)
    print()
poi_segments = pd.concat(poi_segments_l)
poi_segments # tids to remove from data sample as linked to sensitive pois
#%% 
poi_segments.explore(column='tid', cmap='Set1', tiles='CartoDB positron') # too many segments forach to have a different colour



#%% update Figure 5: sensitive poi
# get segmented t1
t1_tid = t1.tid.unique()[0]
t1_poi_segments = poi_segments[poi_segments['id']==t1_tid]
t1_poi_segments_3857 = t1_poi_segments.to_crs(3857)
t1_poi_segments.explore(column='tid', cmap='Set1', tiles='CartoDB positron')
#%% plotting fig 5
fig, ax = plt.subplots(figsize=(10, 10))

# main map: sensitive pois
poi_polygons_buffered_3857.plot(ax=ax, color='#4B0082', edgecolor='none', alpha=0.7, zorder=1)
poi_polygons_3857.plot(ax=ax, color='purple', edgecolor='white', alpha=1, zorder=2)

# main map: trajectories and stop segments
traj_collection_tc_lines_3857.plot(ax=ax, color='black', edgecolor='none', alpha=0.15, zorder=3)
strava_stop_segments_3857.plot(ax=ax, color='blue', edgecolor='none', alpha=0.7, zorder=4)

# setting bounds to trajectories
bounds = traj_collection_tc_lines_3857.total_bounds  # [minx, miny, maxx, maxy]
ax.set_xlim(bounds[0]-offset, bounds[2]+offset)  # minx, maxx
ax.set_ylim(bounds[1]-offset, bounds[3]+offset)  # miny, maxy

# adding basemap
ctx.add_basemap(ax, source=ctx.providers.CartoDB.PositronNoLabels)
ax.grid(False)

# custom legend handles
handles = [
    Line2D([0], [0], color='purple', alpha=1, lw=10, label='Sensitive POI'),
    Line2D([0], [0], color='#4B0082', alpha=0.7, lw=10, label='Buffer zone of sensitive POI'),
    Line2D([0], [0], color='black', alpha=0.15, lw=2, label='Trajectory'),
    Line2D([0], [0], color='blue', alpha=0.7, lw=2, label='Stop Segment'),
]

ax.legend(handles=handles, loc='upper right', frameon=True, framealpha=1)

# adding scalebar
scalebar = ScaleBar(1, location='lower right') 
ax.add_artist(scalebar)

# hiding tick labels for privacy
ax.set_xticklabels([])  
ax.set_yticklabels([])


# inset 1: stop segment crossing sensitive POI
# only show that poi and one trajectory?
inset_ax = inset_axes(ax, width='30%', height='40%', loc='lower left')
for spine in inset_ax.spines.values():
    spine.set_edgecolor('black')  

poi_polygons_buffered_3857.plot(ax=inset_ax, color='#4B0082', edgecolor='none', alpha=0.7, zorder=1)
poi_polygons_3857.plot(ax=inset_ax, color='purple', edgecolor='white', alpha=1, zorder=2)
t1.plot(ax=inset_ax, color='black', edgecolor='none', alpha=0.15, zorder=3)
# segmented t1
#t1_poi_segments_3857.plot(ax=inset_ax, color='black', edgecolor='none', alpha=0.15, zorder=3)
seismic_2 = cm.get_cmap('seismic', 8)  

t1_poi_segments_3857.plot(
    ax=inset_ax,
    column='tid',  
    cmap=seismic_2, #'seismic',        
    alpha=1,            
    legend=False,           
    zorder=4,
    linewidth=10               
)

strava_stop_segments_3857.plot(ax=inset_ax, color='blue', edgecolor='none', alpha=1, zorder=5, linewidth=4)

i1_offset=100
inset_ax.set_xlim(bounds_i1[0]-i1_offset, bounds_i1[2]+i1_offset)  # minx, maxx
inset_ax.set_ylim(bounds_i1[1]-i1_offset, bounds_i1[3]+i1_offset)  # miny, maxy
#bounds_i1t = t1_poi_segments_3857.total_bounds
#inset_ax.set_xlim(bounds_i1t[0]-i1_offset, bounds_i1t[2]+i1_offset)  # minx, maxx
#inset_ax.set_ylim(bounds_i1t[1]-i1_offset, bounds_i1t[3]+i1_offset)  # miny, maxy


#title_text = inset_ax.set_title('Stop in proximity to a sensitive POI', fontsize=12, loc='center')
#title_text.set_path_effects([path_effects.withStroke(linewidth=3, foreground='white'), path_effects.Normal()])
inset_ax.text(0.05, 0.95, 
    #'(b) Stop in proximity\n\t\tto a sensitive POI', #tabs showing as squares
    '(b) Stop in proximity\n      to a sensitive POI',
    fontsize=12, weight='bold', transform=inset_ax.transAxes,
    path_effects=[path_effects.withStroke(linewidth=3, foreground='white')],
    ha='left', va='top', zorder=6    
    ) # herehere

#inset_ax.legend(loc='lower left', frameon=False)#, title ='example stop')

ctx.add_basemap(inset_ax, source=ctx.providers.CartoDB.PositronNoLabels, attribution=False)
inset_ax.set_xticks([])
inset_ax.set_yticks([])

ax.indicate_inset_zoom(inset_ax, edgecolor='black', linewidth=1.5, alpha=1)


# inset 2: point POI represented by buffered building footprint
i2_ax = inset_axes(ax, width='30%', height='40%', loc='upper left')

for spine in i2_ax.spines.values():
    spine.set_edgecolor('black')  

i2_poi_plygn_b.plot(ax=i2_ax, color='#4B0082', edgecolor='none', alpha=0.7, zorder=1, label='buffer of POI')
i2_poi_plygn.plot(ax=i2_ax, color='purple', edgecolor='white', alpha=1, zorder=2, label='building footprint for POI')
i2_poi_nd.plot(ax=i2_ax, color='black', edgecolor='white', alpha=1, zorder=3, label ='POI as node')

# add line to visualise buffer distance
# get parameters for line
polygon = i2_poi_plygn_b.geometry.iloc[0]
centroid = polygon.centroid
rightmost_x = max(polygon.exterior.xy[0])
x, y = polygon.exterior.xy
# draw line and add text
i2_ax.plot([centroid.x, rightmost_x], [centroid.y, centroid.y], color='black', linewidth=2, linestyle= '--', zorder=1, label='buffer distance')
i2_ax.text((centroid.x + rightmost_x) / 2, centroid.y + 5, f'{buffer_dist_m}m', fontsize=12, ha='left', color='white')


i2_offset=50
i2_ax.set_xlim(i2_bounds[0]-i2_offset, i2_bounds[2]+i2_offset)  # minx, maxx
i2_ax.set_ylim(i2_bounds[1]-i2_offset, i2_bounds[3]+i2_offset)  # miny, maxy

i2_ax.text(0.05, 0.95, 
    '(a) Node represented by\n     polygon',
    fontsize=12, weight='bold', transform=i2_ax.transAxes,
    path_effects=[path_effects.withStroke(linewidth=3, foreground='white')],
    ha='left', va='top'    
    )

i2_ax.legend(loc='lower left', frameon=False)#, title ='Legend')

ctx.add_basemap(i2_ax, source=ctx.providers.CartoDB.PositronNoLabels, attribution=False)
i2_ax.set_xticks([])
i2_ax.set_yticks([])

ax.indicate_inset_zoom(i2_ax, edgecolor='black', linewidth=1.5, alpha=1)


plt.savefig(f'R:/AdvancedCloaking/Figures/{output_folder_now}/{unix_timestamp}_stops_sensitivePOI.svg', dpi=300, bbox_inches='tight')  
plt.show()


#%% additional Figure to figure 5
fig, axs = plt.subplots(1, 2, figsize=(11, 8)) 

axs[0].set_title('(a) before')#, fontsize=16)

# map one before protecting sensitive location
poi_polygons_buffered_3857.plot(ax=axs[0], color='#4B0082', edgecolor='none', alpha=0.7, zorder=1, label = 'Buffer zone of sensitive POI')
poi_polygons_3857.plot(ax=axs[0], color='purple', edgecolor='white', alpha=1, zorder=2, label= 'Sensitive POI')


#t1.plot(ax=axs[0], color='black', edgecolor='none', alpha=1, zorder=3, label = 'Trajectory')
t1_segmented_3857 = t1_segmented.to_crs(3857)
t1_segmented_3857.plot(ax=axs[0], column='tid', cmap='viridis', alpha=1, zorder=4, label = 'Sub-trajectories linked to POI')
t1_poi_segments_3857.plot(ax=axs[0], color='black', alpha=0.15, linewidth=5, zorder=3, label = 'Sub-trajectories linked to POI')


# get stop segment of this trajectory only
#strava_stop_segments_3857.plot(ax=ax, color='blue', edgecolor='none', alpha=1, zorder=5, label='Stop Segment')
subset_strava_stop_segments_3857 = strava_stop_segments_3857[strava_stop_segments_3857['tid'].str.startswith(t1.tid.unique()[0])]
subset_strava_stop_segments_3857.plot(ax=axs[0], color='blue', edgecolor='none', alpha=1, zorder=5, label='Stop Segment')

i1_offset=100
bounds_i1t = t1.total_bounds
axs[0].set_xlim(bounds_i1t[0]-i1_offset, bounds_i1t[2]+i1_offset)  # minx, maxx
axs[0].set_ylim(bounds_i1t[1]-i1_offset, bounds_i1t[3]+i1_offset)  # miny, maxy

# custom legend 
handles = [
    Line2D([0], [0], color='purple', alpha=1, lw=10, label='Sensitive POI'),
    Line2D([0], [0], color='#4B0082', alpha=0.7, lw=10, label='Buffer zone of sensitive POI'),
    Line2D([0], [0], color='black', alpha=1, lw=2, label='Trajectory'),
    Line2D([0], [0], color='blue', alpha=0.7, lw=2, label='Stop Segment'),
    Line2D([0], [0], color='black', alpha=0.15, lw=5, label='sub-trajectories linked to sensitive POI'),
]
axs[0].legend(handles=handles, loc='upper right', frameon=True, framealpha=1)

scalebar = ScaleBar(1, location='lower right') 
axs[0].add_artist(scalebar)

ctx.add_basemap(axs[0], source=ctx.providers.CartoDB.PositronNoLabels)
axs[0].set_xticks([])
axs[0].set_yticks([])



# map 2 after protecting sensitive location
axs[1].set_title('(b) after')#, fontsize=16)

poi_polygons_buffered_3857.plot(ax=axs[1], color='#4B0082', edgecolor='none', alpha=0.7, zorder=1, label = 'Buffer zone of sensitive POI')
poi_polygons_3857.plot(ax=axs[1], color='purple', edgecolor='white', alpha=1, zorder=2, label= 'Sensitive POI')


# workaround: cut by buffering 'sensitive' sub-trajectories
#t1_poi_segments_3857_buffered = t1_poi_segments_3857.buffer(distance=0.1) 
#t1_poi_segments_3857_buffered = gpd.GeoDataFrame(t1_poi_segments_3857_buffered, columns=['geometry'])
#line_with_intersection = t1.geometry.intersection(t1_poi_segments_3857_buffered.geometry.unary_union)
#line_without_intersection = t1.geometry.difference(t1_poi_segments_3857_buffered.geometry.unary_union)
#t1_erased = gpd.GeoDataFrame(geometry=line_without_intersection)
#t1_erased.plot(ax=axs[1], color='black', edgecolor='none', alpha=1, zorder=3, label = 'Trajectory')

# select id's not in list
seg_poi = t1_poi_segments_3857.tid.unique()
seg_erased = t1_segmented_3857[~t1_segmented_3857['tid'].isin(seg_poi)]
seg_erased.plot(ax=axs[1], column='tid', cmap='viridis', alpha=1, zorder=3, label = 'Trajectory')

#axs[1].legend(loc='upper right', frameon=True)#, title ='example stop')

axs[1].set_xlim(bounds_i1t[0]-i1_offset, bounds_i1t[2]+i1_offset)  # minx, maxx
axs[1].set_ylim(bounds_i1t[1]-i1_offset, bounds_i1t[3]+i1_offset)  # miny, maxy

ctx.add_basemap(axs[1], source=ctx.providers.CartoDB.PositronNoLabels)
axs[1].set_xticks([])
axs[1].set_yticks([])


#plt.tight_layout()
plt.subplots_adjust(wspace=0.02) 
plt.savefig(f'R:/AdvancedCloaking/Figures/{output_folder_now}/{unix_timestamp}_sensitivePOIafter.svg', dpi=300, bbox_inches='tight')  


#%%
print('length before protecting POI', t1.length.unique()[0]/1000, 'km')
print('length after protecting POI', t1_erased.length.unique()[0]/1000, 'km')
#%% number of subtrajectories removed
# total number of subtrajectories
t1_segmented = t_segments_lines_27700[t_segments_lines_27700['id']==t1_tid]
print(t1_segmented.tid.nunique())
# number of subtrajectories removed
print(t1_poi_segments_3857.tid.nunique())
print(t1_segmented.tid.nunique()- t1_poi_segments_3857.tid.nunique())



#%% REMOVE TID OF SENSITIVE POIS FROM POINT TRAJECTORY SAMPLE 
# poi_segments # tids to remove from data sample as linked to sensitive pois
tid_poi_sen = poi_segments.tid.unique()

# want to remove points from sample, not lines
# prep: combine movement segments and stop segments

# stop segments: all_missing_stop_segments_pts
# movement segments: trips_stops_points
# combined: t_segments

print(len(t_segments))
print(t_segments.tid.nunique()) # multiple points build one trajectory segment

# remove trajectory points of sensitive pois
t_segments_poi_removed = t_segments[~t_segments['tid'].isin(tid_poi_sen)] # dropping assigned osmids from sample
print('number of trajectory points left', len(t_segments_poi_removed)) # number of trajectory points left
print('number of trajectories left', t_segments_poi_removed.tid.nunique()) # number of trajectory segments left

# get percentage of points linked to sensitive POI - aka those removed
print(len(t_segments) - len(t_segments_poi_removed)) # 9486
print('propotion of points linked to sensitive poi', ((len(t_segments) - len(t_segments_poi_removed))/ len(t_segments) )*100)


#%% look at one id to make sure everything worked as expected
t_segments_poi_removed['id_day'] = t_segments_poi_removed['tid'].str.extract(r'(^[^_]*_mgat)')
t_segments_poi_removed[t_segments_poi_removed['id_day'] == t1_tid].explore() # worked

#%% data to cloak
# trajectories to be cloaked: t_segments_poi_removed
# significant locations (clustered stop points): rank_clustered_stppts_3857 


#%%
#here













#######################################################

#%% CALCULATE MCP
import mcp as mcp
reload(mcp)

#%%
mcp_level = 95
mgat_mcp = mcp.get_mcp_u(rank_clustered_stppts_red, mcp_level, 27700)
m = mgat_mcp.explore(tiles='CartoDB Positron')
rank_clustered_stppts_red.explore(m=m, color='red')
m 

#%% figures of mcp
# looking at one significant location
mgat_mcp_3 = mgat_mcp[mgat_mcp['cluster_id'] == 'mgat_3'].copy()
rank_clustered_stppts_red_3 = rank_clustered_stppts_red[rank_clustered_stppts_red['cluster_id']=='mgat_3'].copy()

mgat_mcp_3.to_crs(3857, inplace = True)
rank_clustered_stppts_red_3.to_crs(3857, inplace = True)
print(mgat_mcp_3.crs)
print(rank_clustered_stppts_red_3.crs)

m = mgat_mcp_3.explore(tiles='CartoDB Positron')
rank_clustered_stppts_red_3.explore(m=m, color='red')
m 



#%% 4 subplots FIGURE EXPLAINING CLOAKING
import warnings
warnings.filterwarnings("ignore")

fig, axs = plt.subplots(1, 6, figsize=(12, 4)) 

# (a) trajectories at significant location
t_segments_lines['id_day']= t_segments_lines['tid'].str.extract(r'(^[^_]*_mgat)')
traj_3 = t_segments_lines[t_segments_lines['id_day'].isin(rank_clustered_stppts_red_3.traj_id.unique())]
traj_3.to_crs(3857, inplace=True)
traj_3.plot(ax=axs[0], color='black', alpha=.3, zorder=1, label='trajectory')

# setting bounds to trajectories
bounds = rank_clustered_stppts_red_3.total_bounds  # [minx, miny, maxx, maxy]
offset=50
offset_x = 300
offset_y = 375
axs[0].set_xlim(bounds[0]-offset_x, bounds[2]+offset_x)  # minx, maxx
axs[0].set_ylim(bounds[1]-offset_y, bounds[3]+offset_y)  # miny, maxy

ctx.add_basemap(axs[0], source=ctx.providers.CartoDB.PositronNoLabels, attribution=False)

axs[0].set_xticks([])
axs[0].set_yticks([])
axs[0].set_title('(a) trajectories\n before cloaking')#, fontsize=16)

scalebar = ScaleBar(1, location='lower left') 
axs[0].add_artist(scalebar)

# (b) cluster points and centroid
# clustered stop points
rank_clustered_stppts_red_3.plot(ax=axs[1], color='green', alpha=.3, zorder=2, label='stop point')
# get centroid
rank_clustered_stppts_red_3_centroid =  rank_clustered_stppts_red_3.dissolve().centroid
rank_clustered_stppts_red_3_centroid.plot(ax=axs[1], color='green', edgecolor='white', markersize=100, alpha=1, zorder=3, label='cluster centroid', marker='*')

axs[1].set_xticks([])
axs[1].set_yticks([])
axs[1].set_title('(b) stop points')#, fontsize=16)


# setting bounds to trajectories
axs[1].set_xlim(bounds[0]-offset, bounds[2]+offset)  # minx, maxx
axs[1].set_ylim(bounds[1]-offset, bounds[3]+offset)  # miny, maxy

# label for centroid
centroid_x = rank_clustered_stppts_red_3_centroid.x
centroid_y = rank_clustered_stppts_red_3_centroid.y
text = axs[1].text(centroid_x + 5, centroid_y + 5, 'Centroid', fontsize=10, color='green', ha='left', va='bottom')
text.set_path_effects([
    path_effects.withStroke(linewidth=3, foreground='white')])


ctx.add_basemap(axs[1], source=ctx.providers.CartoDB.PositronNoLabels, attribution=False)

scalebar = ScaleBar(1, location='lower left') 
axs[1].add_artist(scalebar)


# (c) MCP and MCP centroid
# clustered stop points
rank_clustered_stppts_red_3.plot(ax=axs[2], color='green', alpha=.3, zorder=2, label='stop point')
# add centroid
rank_clustered_stppts_red_3_centroid.plot(ax=axs[2], color='green', edgecolor='white', markersize=100, alpha=1, zorder=3, label='cluster centroid', marker='*')

# add full convex hull?
#convex_hull = rank_clustered_stppts_red_3.geometry.union_all().convex_hull
#gpd.GeoDataFrame(geometry=[convex_hull], crs=rank_clustered_stppts_red_3.crs).plot(ax=axs[2], color='red', alpha=0.3, edgecolor='black', linestyle='--', label='Full Convex Hull')

# add MCP
mgat_mcp_3.plot(ax=axs[2], color='red',  alpha=0.75, zorder=3, label='95% MCP')
# get MCP centroid
mgat_mcp_3_centroid =  mgat_mcp_3.dissolve().centroid
mgat_mcp_3_centroid.plot(ax=axs[2], color='black', edgecolor='white', markersize=100, alpha=1, zorder=4, label='MCP centroid', marker='*')
# label for MCP centroid
mgat_mcp_3_centroid_x = mgat_mcp_3_centroid.x
mgat_mcp_3_centroid_y = mgat_mcp_3_centroid.y
text = axs[2].text(centroid_x + 5, centroid_y + 5, 'MCP centroid', fontsize=10, color='red', ha='left', va='bottom')
text.set_path_effects([
    path_effects.withStroke(linewidth=3, foreground='white')])

axs[2].set_xticks([])
axs[2].set_yticks([])
axs[2].set_title(f'(c) {mcp_level}% MCP')#, fontsize=16)

# setting bounds to trajectories
axs[2].set_xlim(bounds[0]-offset, bounds[2]+offset)  # minx, maxx
axs[2].set_ylim(bounds[1]-offset, bounds[3]+offset)  # miny, maxy

ctx.add_basemap(axs[2], source=ctx.providers.CartoDB.PositronNoLabels, attribution=False)

scalebar = ScaleBar(1, location='lower left') 
axs[2].add_artist(scalebar)


# (c) displacing MCP centroid randomly
# B displace centroid of clustered stop points
import c_cloaking_functions_vis as clk_area
reload(clk_area)

mgat_mcp_3_info = clk_area.get_mcp_info_f(mgat_mcp_3) # centroid as geometry, length
# repeatedly displace centroid randomly 
#displcd_cntrid_l = []
#for i in range(10):
#    mgat_mcp_3_info['randPoint_MCP'] = mgat_mcp_3_info.apply(clk_area.randPoint, axis=1) # axis=1 to apply function row-wise
#    mgat_mcp_3_cntrid_rndm = mgat_mcp_3_info.set_geometry('randPoint_MCP', crs=mgat_mcp_3_info.crs)
#    displcd_cntrid_l.append(mgat_mcp_3_cntrid_rndm)
#mgat_mcp_3_displcd_cntrid_l = pd.concat(displcd_cntrid_l)
#mgat_mcp_3_displcd_cntrid_l.reset_index(inplace=True, drop=True)
#mgat_mcp_3_displcd_cntrid_l.reset_index(inplace=True)

mgat_mcp_3.plot(ax=axs[3], color='red',  alpha=0.75, zorder=3, label='95% MCP') 
mgat_mcp_3_displcd_cntrid_l.plot(ax=axs[3], color='red', edgecolor='white', markersize=100, alpha=0.3, zorder=4, label='displaced MCP centroid', marker='*') # # displacement not within MCP - only cloaking area must cover MCP fully
# add label for random centroid
#rndm_cntrid = mgat_mcp_3_displcd_cntrid_l.iloc[9]  
rndm_cntrid = mgat_mcp_3_displcd_cntrid_l[mgat_mcp_3_displcd_cntrid_l['index']==9].copy()
rndm_cntrid_x = rndm_cntrid['randPoint_MCP'].x
rndm_cntrid_y = rndm_cntrid['randPoint_MCP'].y
text = axs[3].text(rndm_cntrid_x +50, rndm_cntrid_y - 90, 'random\n centroid', fontsize=10, color='red', ha='left', va='bottom')
text.set_path_effects([path_effects.withStroke(linewidth=3, foreground='white')])
axs[3].annotate('', 
                xy=(rndm_cntrid_x, rndm_cntrid_y),  # Point to the random centroid
                xytext=(rndm_cntrid_x+50, rndm_cntrid_y - 50),  # Position of the text
                arrowprops=dict(facecolor='red', edgecolor='red', arrowstyle='->', lw=1, alpha=0.7))

# add original centroid
mgat_mcp_3_centroid.plot(ax=axs[3], color='black', edgecolor='white', markersize=100, alpha=1, zorder=5, label='MCP centroid', marker='*')
#text = axs[3].text(centroid_x + 5, centroid_y + 5, 'MCP centroid', fontsize=10, color='red', ha='left', va='bottom')
#text.set_path_effects([path_effects.withStroke(linewidth=3, foreground='white')])

axs[3].set_xticks([])
axs[3].set_yticks([])
axs[3].set_title('(d) random\n MCP centroids')#, fontsize=16)

# setting bounds to trajectories
axs[3].set_xlim(bounds[0]-offset, bounds[2]+offset)  # minx, maxx
axs[3].set_ylim(bounds[1]-offset, bounds[3]+offset)  # miny, maxy

ctx.add_basemap(axs[3], source=ctx.providers.CartoDB.PositronNoLabels, attribution=False)

scalebar = ScaleBar(1, location='lower left') 
axs[3].add_artist(scalebar)


# (d) random cloaking radius
# get cloaking geometries
#import random
#cloaking_dist = range(200,300)
#mgat_mcp_3_displcd_cntrid_l['cloaking_geometry'] = mgat_mcp_3_displcd_cntrid_l['randPoint_MCP'].apply(lambda geom: geom.buffer(random.choice(cloaking_dist)))
#mgat_mcp_3_clkng_area = mgat_mcp_3_displcd_cntrid_l.set_geometry('cloaking_geometry', crs=mgat_mcp_3_displcd_cntrid_l.crs)
#mgat_mcp_3_clkng_area['cloaking_distance_m'] = (mgat_mcp_3_clkng_area['cloaking_geometry'].apply(clk_area.get_polygon_width))/2
# ensure cloaking area covers MCP fully
#mgat_mcp_3_clkng_area['mcp_covered'] = mgat_mcp_3_clkng_area.apply(clk_area.check_mcp_fullycloaked, axis=1)
#mgat_mcp_3_clkng_area_covered = mgat_mcp_3_clkng_area[mgat_mcp_3_clkng_area['mcp_covered'] == True]
#print(len(mgat_mcp_3_clkng_area_covered))

# more centroids than  cloaking regions, repeat buffering for these centroids
#if len(mgat_mcp_3_clkng_area_covered) != len(mgat_mcp_3_clkng_area):
    # identify centroids that must be cloaked again
#    gdf_cloakingarea_refresh = mgat_mcp_3_clkng_area[mgat_mcp_3_clkng_area['mcp_covered'] != True]
#    print(len(gdf_cloakingarea_refresh))
    # buffer again
#    gdf_cloakingarea_refresh['cloaking_geometry'] = gdf_cloakingarea_refresh['randPoint_MCP'].apply(lambda geom: geom.buffer(random.choice(range(max(cloaking_dist)-50,max(cloaking_dist)))))
#    gdf_cloakingarea_refresh_clkng_area = gdf_cloakingarea_refresh.set_geometry('cloaking_geometry', crs=gdf_cloakingarea_refresh.crs)
#    gdf_cloakingarea_refresh_clkng_area['cloaking_distance_m'] = (gdf_cloakingarea_refresh_clkng_area['cloaking_geometry'].apply(clk_area.get_polygon_width))/2
    # ensure cloaking area covers MCP fully
#    gdf_cloakingarea_refresh_clkng_area['mcp_covered'] = gdf_cloakingarea_refresh_clkng_area.apply(clk_area.check_mcp_fullycloaked, axis=1)
#    gdf_cloakingarea_refresh_clkng_area_covered = gdf_cloakingarea_refresh_clkng_area[gdf_cloakingarea_refresh_clkng_area['mcp_covered'] == True]
#    print(len(gdf_cloakingarea_refresh_clkng_area_covered))

#mgat_mcp_3_clkng_area_covered = pd.concat([mgat_mcp_3_clkng_area_covered, gdf_cloakingarea_refresh_clkng_area_covered])
#print(len(mgat_mcp_3_clkng_area_covered))

# one more time for remaining 2 displaced centroids
#if len(mgat_mcp_3_clkng_area_covered) != len(mgat_mcp_3_clkng_area):
#    print(len(mgat_mcp_3_clkng_area) - len(mgat_mcp_3_clkng_area_covered))
    # identify centroids that must be cloaked again
    #gdf_cloakingarea_refresh = mgat_mcp_3_clkng_area[mgat_mcp_3_clkng_area['mcp_covered'] != True]
#    gdf_cloakingarea_refresh = mgat_mcp_3_clkng_area[~mgat_mcp_3_clkng_area['index'].isin(mgat_mcp_3_clkng_area_covered['index'].unique())]
#    print(len(gdf_cloakingarea_refresh))
    # buffer again
#    gdf_cloakingarea_refresh['cloaking_geometry'] = gdf_cloakingarea_refresh['randPoint_MCP'].apply(lambda geom: geom.buffer(random.choice(range(max(cloaking_dist),max(cloaking_dist)+10))))
#    gdf_cloakingarea_refresh_clkng_area = gdf_cloakingarea_refresh.set_geometry('cloaking_geometry', crs=gdf_cloakingarea_refresh.crs)
#    gdf_cloakingarea_refresh_clkng_area['cloaking_distance_m'] = (gdf_cloakingarea_refresh_clkng_area['cloaking_geometry'].apply(clk_area.get_polygon_width))/2
    # ensure cloaking area covers MCP fully
#    gdf_cloakingarea_refresh_clkng_area['mcp_covered'] = gdf_cloakingarea_refresh_clkng_area.apply(clk_area.check_mcp_fullycloaked, axis=1)
#    gdf_cloakingarea_refresh_clkng_area_covered_2 = gdf_cloakingarea_refresh_clkng_area[gdf_cloakingarea_refresh_clkng_area['mcp_covered'] == True]
#    print(len(gdf_cloakingarea_refresh_clkng_area_covered_2))

#mgat_mcp_3_clkng_area_covered = pd.concat([mgat_mcp_3_clkng_area_covered, gdf_cloakingarea_refresh_clkng_area_covered_2])
#print(len(mgat_mcp_3_clkng_area_covered)) # one still missing, not visible on figure.

# plot cloaking geometries 
mgat_mcp_3_clkng_area_covered.plot(ax=axs[4], color='black',  alpha=0.15, zorder=2, label='random cloaking region') 
# add mcp to show that it is covered
mgat_mcp_3.plot(ax=axs[4], color='red',  alpha=1, zorder=1, label='95% MCP') 
# add random centroids which serve as basis for cloaking region
mgat_mcp_3_displcd_cntrid_l.plot(ax=axs[4], color='red', edgecolor='white', markersize=100, alpha=0.3, zorder=4, label='displaced MCP centroid', marker='*') # # displacement not within MCP - only cloaking area must cover MCP fully

axs[4].set_xticks([])
axs[4].set_yticks([])
axs[4].set_title('(e) random\ncloaking regions')#, fontsize=16)

# setting bounds to trajectories
axs[4].set_xlim(bounds[0]-offset_x, bounds[2]+offset_x)  # minx, maxx
axs[4].set_ylim(bounds[1]-offset_y, bounds[3]+offset_y)  # miny, maxy

ctx.add_basemap(axs[4], source=ctx.providers.CartoDB.PositronNoLabels, attribution=False)

scalebar = ScaleBar(1, location='lower left') 
axs[4].add_artist(scalebar)


# (e) cloaked trajectory
# select one cloaking geometry
rndm_clkg_region = mgat_mcp_3_clkng_area_covered.sample(n=1)
# erase parts of trajectory that fall within cloaking region
traj_3_backup = traj_3.copy()
traj_3_backup['geometry'] = traj_3.geometry.apply(lambda x: x.difference(rndm_clkg_region.geometry.iloc[0]))
t_cloaked = traj_3_backup[traj_3.geometry.is_valid].reset_index(drop=True)

t_cloaked.plot(ax=axs[5], color='black',  alpha=0.15, zorder=2, label='cloaked_trajectory') 

axs[5].set_xticks([])
axs[5].set_yticks([])
axs[5].set_title('(f) trajectories\n after cloaking')#, fontsize=16)

# setting bounds to trajectories
axs[5].set_xlim(bounds[0]-offset_x, bounds[2]+offset_x)  # minx, maxx
axs[5].set_ylim(bounds[1]-offset_y, bounds[3]+offset_y)  # miny, maxy

ctx.add_basemap(axs[5], source=ctx.providers.CartoDB.PositronNoLabels, attribution=False)

scalebar = ScaleBar(1, location='lower left') 
axs[5].add_artist(scalebar)

#plt.tight_layout()
plt.subplots_adjust(wspace=0.02) 
plt.savefig(f'R:/AdvancedCloaking/Figures/{output_folder_now}/{unix_timestamp}_cloaking.svg', dpi=300, bbox_inches='tight')  

plt.show()






#######################################################



#%% CLOAKING
# nf active trajectories
traj_collection_tc_pts = traj_collection.to_point_gdf()
traj_collection_tc_pts.head()
#%% cloak one user multiple times to show how cloaking area changes
import c_cloaking_functions_vis as clk_area

#%%
print(traj_collection_tc_pts.crs)
print(rank_clustered_stppts.crs)
print(mcp.crs)
mcp_4326 = mcp.to_crs(4326)
print(mcp_4326.crs)

#%% CLOAKING MANUALLY
# (1) use local crs, so units are m
traj_collection_tc_pts_27700 = traj_collection_tc_pts.to_crs(27700)
rank_clustered_stppts_27700 = rank_clustered_stppts.to_crs(27700)
mcp_27700 = mcp.to_crs(27700)
#%%
# (2) get centroid of MCP and displace
mcp_27700['MCP_type'] = '95% MCP'
mcp_27700_centroid = clk_area.get_mcp_info_f(mcp_27700)
mcp_27700_centroid.explore()
#%% show clustered stop points, mcp and original centroid
fig, ax = plt.subplots(figsize=(10, 10))

traj_collection_tc_lines_3857.plot(ax=ax, color='gray', edgecolor='none', alpha=0.7, label = 'trajectories', zorder=1)
strava_stop_segments_tc_lines_3857.plot(ax=ax, color='black', edgecolor='none', alpha=0.7, label='stop segments', zorder=2)
rank_clustered_stppts_3857.plot(ax=ax, column='rank', cmap='viridis', edgecolor='none', alpha=0.7, zorder=3)
for x, y, label in zip(cluster_centroid_ranked_3857.geometry.x, 
                       cluster_centroid_ranked_3857.geometry.y, 
                       cluster_centroid_ranked_3857['rank'].astype(int)):
    text = ax.text(x +2.5, y +2.5, label, fontsize=12, ha='right', color='red', fontweight='bold')    
    text.set_path_effects([
        path_effects.withStroke(linewidth=3, foreground='white'),
        path_effects.Normal()
    ])

#mcp_3857 = mcp.to_crs(3857)
mcp_3857_centroid = mcp_27700_centroid.to_crs(3857)
mcp_3857.plot(ax=ax, color='red', edgecolor='none', alpha=0.7, label='95% MCP', zorder=4)
mcp_3857_centroid.plot(ax=ax, color='red', edgecolor='white', alpha=1, label='MCP original centroid', zorder=5)



ctx.add_basemap(ax, source=ctx.providers.CartoDB.PositronNoLabels)# zoom=10) # zoom= 10 for city, 15 for neighbourhood, 20 for street level


# inset map
# area for the inset
inset_area = [-15900, -15500, 6.71650*1e6, 6.71715*1e6]  # [xmin, xmax, ymin, ymax]
ax_inset = inset_axes(ax, width='35%', height='35%', loc='upper left')


# plotting inset area
traj_collection_tc_lines_3857.plot(ax=ax_inset, color='gray', edgecolor='none', alpha=0.1, zorder=1)#, label = 'trajectories')
strava_stop_segments_tc_lines_3857.plot(ax=ax_inset, color='black', edgecolor='none', alpha=0.7, zorder=2)#, label='stop segments')
rank_clustered_stppts_3857.plot(ax=ax_inset, column='rank', cmap='viridis', edgecolor='none', alpha=0.7, zorder=3, legend=False)
mcp_3857.plot(ax=ax_inset, color='red', edgecolor='none', alpha=0.7,  zorder=4)
mcp_3857_centroid.plot(ax=ax_inset, color='red', edgecolor='white', alpha=1, zorder=5)

ax_inset.set_xlim(inset_area[0], inset_area[1])
ax_inset.set_ylim(inset_area[2], inset_area[3])
ax_inset.set_xticks([])
ax_inset.set_yticks([])

ax_inset.text(x=inset_area[0] + 150, 
               y= inset_area[3]- 0.00005*1e6, 
               s='Cluster #1', 
               fontsize=12, 
               color='black', 
               bbox=dict(facecolor='white', alpha=0.5, boxstyle='round,pad=0.3'),
               ha='center',  
               va='center')  

ax.indicate_inset_zoom(ax_inset, edgecolor='black')

# map settings
ax.legend(loc='upper right')
ax.set_xticklabels([])  
ax.set_yticklabels([]) 
scalebar = ScaleBar(1, location='lower right') 
ax.add_artist(scalebar)

plt.show()


#%% focus vis on clutser 1
fig, ax_inset = plt.subplots(figsize=(10, 10))


# inset map
# area for the inset
inset_area = [-15900, -15500, 6.71650*1e6, 6.71715*1e6]  # [xmin, xmax, ymin, ymax]

# plotting inset area
traj_collection_tc_lines_3857.plot(ax=ax_inset, color='gray', edgecolor='none', alpha=0.1, zorder=1)#, label = 'trajectories')
strava_stop_segments_tc_lines_3857.plot(ax=ax_inset, color='black', edgecolor='none', alpha=0.7, zorder=2)#, label='stop segments')
rank_clustered_stppts_3857.plot(ax=ax_inset, column='rank', cmap='viridis', edgecolor='none', alpha=0.7, zorder=4, legend=False)
mcp_3857.plot(ax=ax_inset, color='red', edgecolor='none', alpha=0.7,  zorder=3)
mcp_3857_centroid.plot(ax=ax_inset, color='red', edgecolor='white', alpha=1, zorder=5)

mcp_cntrid_clk_3857 = mcp_cntrid_clk.to_crs(3857)
mcp_cntrid_clk_3857.plot(ax=ax_inset, color='blue', edgecolor='gray', alpha=0.3, zorder=0)

ax_inset.set_xlim(inset_area[0], inset_area[1])
ax_inset.set_ylim(inset_area[2], inset_area[3])
ax_inset.set_xticks([])
ax_inset.set_yticks([])

ax_inset.text(x=inset_area[0] + 150, 
               y= inset_area[3]- 0.00005*1e6, 
               s='Cluster #1', 
               fontsize=12, 
               color='black', 
               bbox=dict(facecolor='white', alpha=0.5, boxstyle='round,pad=0.3'),
               ha='center',  
               va='center')  

ax.indicate_inset_zoom(ax_inset, edgecolor='black')

# map settings
ax_inset.legend(loc='upper right')
ax_inset.set_xticklabels([])  
ax_inset.set_yticklabels([]) 
scalebar = ScaleBar(1, location='lower right') 
ax_inset.add_artist(scalebar)

# basemap seems to be off when zoomed in
#ctx.add_basemap(ax_inset, source=ctx.providers.CartoDB.PositronNoLabels)# zoom=10) # zoom= 10 for city, 15 for neighbourhood, 20 for street level

plt.show()


#%%  (3) randomly displace centroid and buffer
reload(clk_area)
mcp_cntrid_clk = clk_area.get_cloakingbuffer_range(mcp_27700_centroid, range(100,151), 27700)
mcp_cntrid_clk.explore()
# randPoint_2193 is randomly displaced centroid



#%% (3a) repeat process multiple times to showcase extreme displacements






#%%
#%% cloaking the same significant locations multiple times to visualise randomness effect
# ensure mcp geometry is set to polygon
mcp_gdf_poly = cp_gdf.copy() #.set_geometry('mcp_geometry')
mcp_gdf_poly.geometry
#%%
traj_u = traj_gdf_nf_a_2193[traj_gdf_nf_a_2193['uid'] == '05001957978e7d64c4c542c191feb5e9d5365a13']
mcp_gdf_poly_u_1 = mcp_gdf_poly[mcp_gdf_poly['cluster_id'] == traj_u.uid.unique()[0] + '_1']
c_dist_stp_r10_u_1 = c_dist_stp_r10[c_dist_stp_r10['cluster_id'] == traj_u.uid.unique()[0] + '_1'] 
c_dist_stp_r10_u_1
#%% trajectory sample clipped to 2km around the cluster centroid
traj_u_r = gpd.read_file('output/UberNear/oneuser/user_clipped.geojson')


#%%
print(c_dist_stp_r10_u_1.geometry_centroid.nunique())
c = c_dist_stp_r10_u_1.drop_duplicates(subset='geometry_centroid')
c_gdf = gpd.GeoDataFrame(c, geometry = gpd.points_from_xy(c.centroid_lng_2193, c.centroid_lat_2193), crs='EPSG:2193') 
c_gdf
#c.set_geometry('geometry_centroid')
#c.geometry


#%% repeat cloaking 100 times
cp_gdf = gpd.read_file('output/UberNear/displacement/mcp/sfdf_cp_2.gpkg')
cp_gdf['centroid_type']='95mcp_centroid'
mcp_gdf_poly = cp_gdf.copy()

t_cloaked_95mcp_100_1_l = []
t_cloakingarea_95mcp_100_1_l = []

for i in range(50):
    t_cloaked_95mcp_100_1,  t_cloakingarea_95mcp_100_1= clk_area.get_cloaked_traj(traj_u, c_dist_stp_r10, mcp_gdf_poly, 100, 1)
    t_cloaked_95mcp_100_1['iteration'] = i
    t_cloakingarea_95mcp_100_1['iteration'] = i

    t_cloaked_95mcp_100_1_l.append(t_cloaked_95mcp_100_1)
    t_cloakingarea_95mcp_100_1_l.append(t_cloakingarea_95mcp_100_1)
    # geometry problem 
    # setting geometry does not work
    # mcp_gdf_poly = mcp_gdf_poly.set_geometry('mcp_geometry')
    # reload mcp with raw geometry
    mcp_gdf_poly = cp_gdf.copy()

t_cloaked_95mcp_100_1_l_gdf = pd.concat(t_cloaked_95mcp_100_1_l, ignore_index=True)
t_cloakingarea_95mcp_100_1_l_gdf = pd.concat(t_cloakingarea_95mcp_100_1_l, ignore_index=True)
t_cloakingarea_95mcp_100_1_l_gdf.head()


####
#%% map cloaking area and mcp
m = t_cloakingarea_95mcp_100_1_l_gdf.head().explore(legend = False, style_kwds={"fillOpacity": 0.1})
traj_u.explore(m=m, column='tid', cmap='viridis', legend=False, style_kwds={"fillOpacity": 0.5})
mcp_gdf_poly_u_1.explore(m=m, color='red')


#%% plot cloaking area
#%% runs forever
%%time
mcp_gdf_poly_u_1.set_geometry('mcp_geometry', inplace=True)
mcp_gdf_poly_u_1.to_file('output/UberNear/oneuser/mcp_u.geojson', driver="GeoJSON")

#%%
#mcp_gdf_poly_u_1.set_geometry('mcp_geometry', inplace=True)

# Plot trajectory points with transparency
ax = traj_u_r.plot(color='black', alpha=0.1, markersize=25, label='trajectory')

# Plot polygons with transparency
t_cloakingarea_95mcp_100_1_l_gdf.head(15).plot(ax=ax, color='blue', alpha=0.1, edgecolor='black', figsize=(10, 6), label='random 100 cloaking area')
mcp_gdf_poly_u_1.plot(ax=ax, color='red', alpha=0.5, label='95% MCP')

# Set axis limits etc
ax.set_xlim(1.7685*1e6, 1.7689*1e6)
ax.set_ylim(-100+5.88e6, 200+5.88e6)
ax.set_xticks([])
ax.set_yticks([])
#ax.legend(['trajectory', '95% MCP', 'randomly placed 100m cloaking area '])

# add custom legend
from matplotlib.lines import Line2D
legend_elements = [
    Line2D([0], [0], color='blue', lw=8, alpha=0.1, label='possible cloaking areas'),
    Line2D([0], [0], color='red', lw=8, alpha=0.5, label='95% MCP'),
    Line2D([0], [0], marker='o', color='w', alpha=0.1, label='trajectory', markerfacecolor='black', markersize=5),
]
ax.legend(handles=legend_elements, loc='upper right')



# show plot
plt.show()





































#%% GET SUBTRAJETORIES TO REMOVE
#%% SPLIT TRAJECTORYIES AT GAPS
# 1 observation gap spillter
# split the trajectory where then are no observations for at least two minutes
from datetime import datetime, timedelta
split = mpd.ObservationGapSplitter(traj_collection_bc).split(gap=timedelta(minutes=2))
split # 183 trajectories

#%% 2 Stop splitter
# split the trajectory where observations stay within 30 meters for at least 1 minute
# could discard created trajectories that are shorter than 500 meters long
split_stops = mpd.StopSplitter(split).split(max_diameter=65, min_duration=timedelta(minutes=3))#, min_length=500)
split_stops
#%%
split_stops_lines = split_stops.to_traj_gdf()
#%%
split_stops_lines.explore()
#%% align stop segments with subtrajectories
#%%
m = split_stops_lines.explore(color='black')
strava_stop_segments_tc_lines.explore(m=m, alpha=.5)

#%% stop segnents and trajectories should perfectly align -> spatial join to get sub trajectory id?
# problem: temporal (and multiple users) - spatial join based on each original tid?
joined_lines = gpd.sjoin(split_stops_lines, strava_stop_segments_tc_lines, how='inner', predicate='intersects', lsuffix='_split', rsuffix='_stopsegment')
print(len(split_stops_lines))
print(len(strava_stop_segments_tc_lines))
print(len(joined_lines))
print(joined_lines.duplicated(subset=['tid__split']))
#joined_lines.explore()
joined_lines.head()

#%% #look at one trajectory
strava_stop_segments_tc_lines.head()

#%% look at points instead of lines












#%% remove trajectory segments if they fall within buffered outline of POI building
