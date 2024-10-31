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
#%%
fig, ax = plt.subplots(figsize=(10, 10))

traj_collection_tc_lines_3857.plot(ax=ax, color='black', edgecolor='none', alpha=0.15, label = 'trajectory', zorder=1)
strava_stop_segments_3857.plot(ax=ax, color='blue', edgecolor='none', alpha=0.7, label='stop segment', zorder=2)
strava_stop_points_3857.plot(ax=ax, color='red', edgecolor='white', alpha=0.3, label = 'stop point', zorder=3)

ctx.add_basemap(ax, source=ctx.providers.CartoDB.PositronNoLabels)#, zoom=10) # zoom= 10 for city, 15 for neighbourhood, 20 for street level
ax.legend()
ax.set_xticklabels([])  
ax.set_yticklabels([]) 
scalebar = ScaleBar(1, location='lower right') 
ax.add_artist(scalebar)

plt.savefig(f'R:/AdvancedCloaking/Figures/{output_folder_now}/{unix_timestamp}_stops.png', dpi=300, bbox_inches='tight')  
plt.show()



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

#%%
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
ax.legend(loc='upper right', frameon=True)
scalebar = ScaleBar(1, location='lower right') 
ax.add_artist(scalebar)
ax.set_xticklabels([])  
ax.set_yticklabels([]) 

# inset map
inset_ax = inset_axes(ax, width='40%', height='50%', loc='lower left')

t.plot(ax=inset_ax, color='black', edgecolor='none', alpha=1, label='Trajectory', zorder = 1)
stop_segment.plot(ax=inset_ax, color='blue', edgecolor='none', label='Stop Segment', alpha=1, zorder = 2)
stop_id.plot(ax=inset_ax, color='red', edgecolor='white', alpha=1, label='Stop Point', zorder =3)

inset_ax.set_xlim(-15900, -15650) 
inset_ax.set_ylim(6716750, 6717000)
#inset_ax.set_title('Example stop', fontsize=12, loc='center')
title_text = inset_ax.set_title('Example stop', fontsize=12, loc='center')
title_text.set_path_effects([
    path_effects.withStroke(linewidth=3, foreground='white'),
    path_effects.Normal()
])
inset_ax.legend(loc='lower left', frameon=False)#, title ='example stop')


#inset_ax.set_xlim(-15900, -15500) 
#inset_ax.set_ylim(6716500.0, 6717150.0)

ctx.add_basemap(inset_ax, source=ctx.providers.CartoDB.PositronNoLabels)
inset_ax.set_xticks([])
inset_ax.set_yticks([])

ax.indicate_inset_zoom(inset_ax, edgecolor='black')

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
cluster_centroid_ranked_3857 =cluster_centroid_ranked.to_crs(epsg=3857)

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
#%% CLUSTERING - FIGURE 1
fig, ax = plt.subplots(figsize=(10, 10))

# main map
traj_collection_tc_lines_3857.plot(ax=ax, color='black', edgecolor='none', alpha=0.15, label='Trajectory', zorder=1)
strava_stop_segments_3857.plot(ax=ax, color='blue', edgecolor='none', alpha=0.7, label='Stop Segment', zorder=2)
rank_clustered_stppts_3857.plot(ax=ax, column='rank_c', cmap='Greens_r', alpha=1, label='Cluster of stop points (ranked)', zorder=4)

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


plt.savefig(f'R:/AdvancedCloaking/Figures/{output_folder_now}/{unix_timestamp}_Fig2_clusters.png', dpi=300, bbox_inches='tight')  

plt.show


#%% #%% CLUSTERING - FIGURE 1a: different greens in legend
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


plt.savefig(f'R:/AdvancedCloaking/Figures/{output_folder_now}/{unix_timestamp}_Fig2_clusters_legend.png', dpi=300, bbox_inches='tight')  

plt.show

#%% #%% CLUSTERING - FIGURE 1b: distinct colours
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


plt.savefig(f'R:/AdvancedCloaking/Figures/{output_folder_now}/{unix_timestamp}_Fig2_clusters_legend_A.png', dpi=300, bbox_inches='tight')  

plt.show

 #%% CLUSTERING - FIGURE 1c: one colour, lables only
fig, ax = plt.subplots(figsize=(10, 10))

# main map
traj_collection_tc_lines_3857.plot(ax=ax, color='black', edgecolor='none', alpha=0.15, label='Trajectory', zorder=1)
strava_stop_segments_3857.plot(ax=ax, color='blue', edgecolor='none', alpha=0.7, label='Stop Segment', zorder=2)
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


plt.savefig(f'R:/AdvancedCloaking/Figures/{output_folder_now}/{unix_timestamp}_Fig2_clusters_labels.png', dpi=300, bbox_inches='tight')  

plt.show



#%% figures including inset for one cluster
fig, ax = plt.subplots(figsize=(10, 10))

# main map
traj_collection_tc_lines_3857.plot(ax=ax, color='black', edgecolor='none', alpha=0.15, label='Trajectory', zorder=1)
strava_stop_segments_3857.plot(ax=ax, color='blue', edgecolor='none', alpha=0.7, label='Stop Segment', zorder=2)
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
#strava_stop_segments_3857.plot(ax=inset_ax, color='blue', edgecolor='none', alpha=0.7, label='Stop Segment', zorder=2)
rank_clustered_stppts_3857.plot(ax=inset_ax, color='Green', edgecolor='white', alpha=0.7, label='highest ranked cluster', zorder=4)

inset_ax.set_xlim(-15850, -15550) 
inset_ax.set_ylim(6716650, 6717050)

title_text = inset_ax.set_title('Example frequently visited location', fontsize=12, loc='center')
title_text.set_path_effects([
    path_effects.withStroke(linewidth=3, foreground='white'),
    path_effects.Normal()
])
inset_ax.legend(loc='lower left', frameon=True)#, title ='example stop')


ctx.add_basemap(inset_ax, source=ctx.providers.CartoDB.PositronNoLabels)
inset_ax.set_xticks([])
inset_ax.set_yticks([])

ax.indicate_inset_zoom(inset_ax, edgecolor='black')

plt.savefig(f'R:/AdvancedCloaking/Figures/{output_folder_now}/{unix_timestamp}_Fig2_clusters_labels_inset.png', dpi=300, bbox_inches='tight')  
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

#%% inset for Greens
fig, ax = plt.subplots(figsize=(10, 10))

# main map
traj_collection_tc_lines_3857.plot(ax=ax, color='black', edgecolor='none', alpha=0.15, label='Trajectory', zorder=1)
strava_stop_segments_3857.plot(ax=ax, color='blue', edgecolor='none', alpha=0.7, label='Stop Segment', zorder=2)
rank_clustered_stppts_3857.plot(ax=ax, column='rank_c', cmap='Greens_r', alpha=1, label='Cluster of stop points (ranked)', zorder=4)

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

#%% chatgtp: find center point on right edge of polygon
import geopandas as gpd
from shapely.geometry import Point

def find_right_edge_center_coordinates(polygon):
    # Extract coordinates from the polygon
    coords = list(polygon.geometry.values[0].exterior.coords)
    
    # Find the rightmost edge
    max_x = float('-inf')
    right_edge = None
    
    # Loop through the polygon vertices
    for i in range(len(coords)):
        current = coords[i]
        next_vertex = coords[(i + 1) % len(coords)]
        
        if (current[0] > max_x) or (next_vertex[0] > max_x):
            max_x = max(current[0], next_vertex[0])
            right_edge = (current, next_vertex)

    # Calculate the midpoint of the right edge
    if right_edge:
        x1, y1 = right_edge[0]
        x2, y2 = right_edge[1]
        midpoint = ((x1 + x2) / 2, (y1 + y2) / 2)
        
        # Return the coordinates as a tuple
        return midpoint  # (x, y)
    else:
        return None

# Example usage:
polygon = i2_poi_plygn  # Replace with your actual GeoDataFrame
center_coordinates = find_right_edge_center_coordinates(polygon)

if center_coordinates:
    x, y = center_coordinates
    print("X coordinate:", x)
    print("Y coordinate:", y)
else:
    print("No right edge found.")

print(center_coordinates)

#%% polygons are causing legend issues --> manually create legend entry for polygons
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
ax.set_xlim(bounds[0], bounds[2])  # minx, maxx
ax.set_ylim(bounds[1], bounds[3])  # miny, maxy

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

#plt.show()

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

ax.indicate_inset_zoom(inset_ax, edgecolor='black', linewidth=3, alpha=1)





# inset 2: point POI represented by buffered building footprint
i2_ax = inset_axes(ax, width='30%', height='40%', loc='upper left')
#i2_ax.set_facecolor('black') 
for spine in i2_ax.spines.values():
    spine.set_edgecolor('black')  

i2_poi_plygn_b.plot(ax=i2_ax, color='#4B0082', edgecolor='none', alpha=0.7, zorder=1, label='buffer of POI')
i2_poi_plygn.plot(ax=i2_ax, color='purple', edgecolor='white', alpha=1, zorder=2, label='building footprint for POI')
i2_poi_nd.plot(ax=i2_ax, color='black', edgecolor='white', alpha=1, zorder=3, label ='POI as node')

# add line to visualise buffer distance
l_angle = 45
rad_angle= np.deg2rad(l_angle)

end_x=center_coordinates[0] + buffer_dist_m * np.cos(rad_angle)
end_y=center_coordinates[1] + buffer_dist_m * np.cos(rad_angle)

i2_ax.plot([center_coordinates[0], end_x], [center_coordinates[1], end_y], color='black', linestyle='--', zorder=4, label='buffer distance')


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

ax.indicate_inset_zoom(i2_ax, edgecolor='black', linewidth=3, alpha=1)


#plt.savefig(f'R:/AdvancedCloaking/Figures/{output_folder_now}/{unix_timestamp}_stops_health.svg', dpi=300, bbox_inches='tight')  
plt.show()







#######################################################


#%%
fig, ax = plt.subplots(figsize=(10, 10))
#strava_3857.plot(ax=ax, color='gray', edgecolor='none', alpha=0.1, label = 'trajectories', zorder=1)
#strava_stop_segments_3857.plot(ax=ax, color='black', edgecolor='none', alpha=0.7, label='stop segments', zorder=2)
traj_collection_tc_lines_3857.plot(ax=ax, color='gray', edgecolor='none', alpha=0.7, label = 'trajectories', zorder=1)
strava_stop_segments_tc_lines_3857.plot(ax=ax, color='black', edgecolor='none', alpha=0.7, label='stop segments', zorder=2)
rank_clustered_stppts_3857.plot(ax=ax, column='rank', cmap='viridis', edgecolor='none', alpha=0.7, zorder=3, legend=True)
#rank_clustered_stppts_3857.plot(ax=ax, color='red', edgecolor='white', alpha=0.7, zorder=3, label='clustered stop points')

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
inset_area = [-15900, -15500, 6.71650*1e6, 6.71715*1e6]  # [xmin, xmax, ymin, ymax]
ax_inset = inset_axes(ax, width='35%', height='35%', loc='upper left')


# plotting inset area
#strava_3857.plot(ax=ax_inset, color='gray', edgecolor='none', alpha=0.1)#, label = 'trajectories')
#strava_stop_segments_3857.plot(ax=ax_inset, color='black', edgecolor='none', alpha=0.7)#, label='stop segments')
traj_collection_tc_lines_3857.plot(ax=ax_inset, color='gray', edgecolor='none', alpha=0.1, zorder=1)#, label = 'trajectories')
strava_stop_segments_tc_lines_3857.plot(ax=ax_inset, color='black', edgecolor='none', alpha=0.7, zorder=2)#, label='stop segments')
#rank_clustered_stppts_3857.plot(ax=ax_inset, color='red', edgecolor='white', alpha=0.7, legend=True, zorder=3)#, label='cluster')
rank_clustered_stppts_3857.plot(ax=ax_inset, column='rank', cmap='viridis', edgecolor='none', alpha=0.7, zorder=3, legend=False)

ax_inset.set_xlim(inset_area[0], inset_area[1])
ax_inset.set_ylim(inset_area[2], inset_area[3])
ax_inset.set_xticks([])
ax_inset.set_yticks([])
#ax_inset.legend(loc='lower left')
#legend = ax_inset.get_legend()
#legend.set_title('clusters') 
#for handle in legend.legend_handles:
#    handle.set_markersize(5)
#for text in legend.get_texts():
#    text.set_fontsize('small') 
#legend.get_title().set_fontsize('small') 
#ctx.add_basemap(ax_inset, source=ctx.providers.CartoDB.PositronNoLabels)#, zoom=20)
ax_inset.text(x=inset_area[0] + 150, 
               y= inset_area[3]- 0.00005*1e6, 
               s='Cluster #1', 
               fontsize=12, 
               color='black', 
               bbox=dict(facecolor='white', alpha=0.5, boxstyle='round,pad=0.3'),
               ha='center',  
               va='center')  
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
#%% load mcp
import pyarrow
print(pyarrow.__version__)
mcp = gpd.read_parquet('output/mcp_95_u_km2_strava_stpts_60m_min5.parquet')
mcp.explore()

#%%
mcp = gpd.read_file('output/mcp_strava_stpts_60m_min5.gpkg', layer='mcp_strava_stpts_60m_min5')
mcp.rename(columns={'id':'cluster_id', 'area':'area_km2'})
print(mcp.crs)
mcp
#%%

mcp.explore()
#%%
mcp_3857 = mcp.to_crs(3857)
m = mcp.explore()
rank_clustered_stppts_3857.explore(m=m, color='red')
m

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
