#%%
import folium

import pandas as pd
import geopandas as gpd
import movingpandas as mpd
import shapely as shp
import hvplot.pandas 
import matplotlib.pyplot as plt

from geopandas import GeoDataFrame, read_file
from shapely.geometry import Point, LineString, Polygon
from datetime import datetime, timedelta
from holoviews import opts

import warnings
warnings.filterwarnings('ignore')

plot_defaults = {'linewidth':5, 'capstyle':'round', 'figsize':(9,3), 'legend':True}
opts.defaults(opts.Overlay(active_tools=['wheel_zoom'], frame_width=500, frame_height=400))

mpd.show_versions()


#%%
os.chdir('H:/DataProcessing/MovementAnonymisation/')
gdf = read_file('MovingPandas_StopDetection/data/geolife_small.gpkg')
tc = mpd.TrajectoryCollection(gdf, 'trajectory_id', t='t')

#%% Stop Detection for TrajectoryCollections
detector = mpd.TrajectoryStopDetector(tc)
stop_points = detector.get_stop_points(min_duration=timedelta(seconds=60), max_diameter=100)
len(stop_points)

#%%
print(stop_points.dtypes)
stop_points_ndt = stop_points.drop(columns=['start_time', 'end_time'])
print(stop_points_ndt.dtypes)
stop_points_ndt.explore()


#%%
stop_segments = detector.get_stop_segments(min_duration=timedelta(seconds=60), max_diameter=100)

ax = tc.plot(figsize=(7,7))
stop_segments.plot(ax=ax, color='red')

# %%
stop_segments_gdf = stop_segments.to_point_gdf()
print(len(stop_segments))
print(len(stop_segments_gdf))
stop_segments_gdf.head()

#%%
stop_segments_gdf.reset_index(inplace=True)
stop_segments_gdf_ndt = stop_segments_gdf.drop(columns=['t'])
stop_segments_gdf_ndt.dtypes

# %%
m = gdf.explore(
    #legend=True,  # show legend
    #tooltip=False,  # hide tooltip
    #popup=["POP2010", "POP2000"],  # show popup (on-click)
    #legend_kwds=dict(colorbar=False),  # do not use colorbar
    #name="chicago",  # name of the layer in the map
)

stop_segments_gdf_ndt.explore(
    m=m,  # pass the map object
    color="red",  # use red color on all points
    #marker_kwds=dict(radius=5, fill=True),  # make marker radius 10px with fill
    #tooltip="Address",  # show "name" column in the tooltip
    #tooltip_kwds=dict(labels=False),  # do not show column label in the tooltip
    #name="groceries",  # name of the layer in the map
)

stop_points_ndt.explore(
    m=m,  # pass the map object
    color="purple",  # use red color on all points
    #marker_kwds=dict(radius=5, fill=True),  # make marker radius 10px with fill
    #tooltip="Address",  # show "name" column in the tooltip
    #tooltip_kwds=dict(labels=False),  # do not show column label in the tooltip
    #name="groceries",  # name of the layer in the map
)


folium.TileLayer("Stamen Toner", show=False).add_to(
    m
)  # use folium to add alternative tiles
folium.LayerControl().add_to(m)  # use folium to add layer control

m  # show map




# %%
print(len(stop_points)) # 114
#stop_points.reset_index(inplace=True)
print(stop_points.dtypes)
stop_points.head() # stop_id = traj_id + start_time
#%%
print(len(stop_segments_gdf)) # 2760
print(stop_segments_gdf.dtypes)
stop_segments_gdf.head() # id, sequence, trajectory_id, tracker, geometry // t as  index
#%%
gdf.head() # id, sequence, trajectory_id, tracker, t, geometry



# %% adding stop_id to stop segments
# join based on common information - datetime
stop_segments_ids = pd.merge(stop_segments_gdf, stop_points, left_on = 't', right_on = 'start_time', how = 'outer')
stop_segments_ids.drop(columns=['index', 't_dt', 't_str', 'start_time_dt', 'start_time_str'], inplace=True)
print(len(stop_segments_ids)) # 2670, same as stop_segments

# geometry_y column identifies stops, None for stop segments

# fill NaN with prevoiois value for stop_id
stop_segments_ids['stop_id'].fillna(method='ffill', inplace=True)
stop_segments_ids.head()





# %% cluster stops
# based on 
# https://anitagraser.com/2020/01/12/movement-data-in-gis-27-extracting-trip-origin-clusters-from-movingpandas-trajectories/
# based on https://geoffboeing.com/2014/08/clustering-to-reduce-spatial-data-set-size/
# https://scikit-learn.org/stable/auto_examples/cluster/plot_dbscan.html#sphx-glr-auto-examples-cluster-plot-dbscan-py

import numpy as np
from sklearn.cluster import DBSCAN
from geopy.distance import great_circle
from shapely.geometry import MultiPoint

def get_cluster(gdf, radius, min_points):
    matrix = gdf[["lat", "lng"]].to_numpy()

    kms_per_radian = 6371.0088
    epsilon = radius / kms_per_radian

    db = DBSCAN(eps=epsilon, min_samples=min_points, algorithm='ball_tree', metric='haversine').fit(np.radians(matrix))
    cluster_labels = db.labels_
    num_clusters = len(set(cluster_labels))
    n_noise_ = list(cluster_labels).count(-1)
    clusters_DBSCAN = pd.Series([matrix[cluster_labels == n] for n in range(num_clusters)])
    print('Number of clusters: {}'.format(num_clusters))
    print("Estimated number of noise points: %d" % n_noise_)

    # adding cluster labels to gdf
    gdf['cluster'] = cluster_labels


#%%
stop_points.traj_id.unique() # 5 trajectories in geolife sample
#%% adding lat & lng columns to gdf
stop_points['lng'] = stop_points['geometry'].x
stop_points['lat'] = stop_points['geometry'].y
print(stop_points.crs)

stop_points_4326 = stop_points.set_crs('epsg:4326')
print(stop_points_4326.crs)
print(stop_points_4326.geometry)
# setting crs to 2193
stop_points_2193 = stop_points_4326.to_crs(2193)
print(stop_points_2193.crs)
print(stop_points_2193.geometry)

#%%
stop_points.drop(columns=['start_time_dt', 'start_time_str'], inplace=True)
stop_points.columns
#%%
# split df by trajectory id
stops_clustered = pd.DataFrame(columns = ['stop_id', 'geometry', 'start_time', 'end_time', 'traj_id',
       'duration_s', 'lng', 'lat']) # empty df

# clustering by trajectory
for i in stop_points.traj_id.unique():
    print('traj id:', i)
    stop_points_s = stop_points.loc[stop_points.traj_id == i] # subset dataframe for unique user id


    # get clusters
    get_cluster(stop_points_s, 0.1, 5) # sftdf_s now has column for cluster information
    stop_points_s['traj_id'] = stop_points_s['traj_id'].astype(str)
    stop_points_s['cluster'] = stop_points_s['cluster'].astype(str)
    print(stop_points_s.dtypes)
    #print(type(sftdf_s)) # <class 'skmob.core.trajectorydataframe.TrajDataFrame'>
    #print(sftdf_s)

    stops_clustered = pd.concat([stops_clustered, stop_points_s]) # append subdf to df

# cluster id will not be unique in full dataset: # create unique cluster id per uid
stops_clustered['cluster_id'] = stops_clustered['cluster'].astype(str) + '_' + stops_clustered['traj_id']

print(type(stops_clustered)) # outputs a df, has no crs
print(stops_clustered.shape[0]) # 6419
stops_clustered.head()

#%%
stops_clustered.cluster_id.unique()
#%%
type(stops_clustered) # df
# clusters as gdf
stops_clustered_4326_gdf = gpd.GeoDataFrame(
    stops_clustered, geometry=gpd.points_from_xy(stops_clustered.lng, stops_clustered.lat), crs='EPSG:4326'
)
print(stops_clustered_4326_gdf.crs)
print(stops_clustered_4326_gdf.geometry)
# setting crs to 2193
stops_clustered_2193_gdf = stops_clustered_4326_gdf.to_crs(2193)
print(stops_clustered_2193_gdf.crs)
print(stops_clustered_2193_gdf.geometry)

#%%
print(stops_clustered_2193_gdf.dtypes)
stops_clustered_2193_gdf_ndt = stops_clustered_2193_gdf.drop(columns=['start_time', 'end_time'])
stops_clustered_2193_gdf_ndt.dtypes
#%%
stops_clustered_2193_gdf_ndt.explore("cluster_id")


#%%
m = gdf.explore(
    #legend=True,  # show legend
    #tooltip=False,  # hide tooltip
    #popup=["POP2010", "POP2000"],  # show popup (on-click)
    #legend_kwds=dict(colorbar=False),  # do not use colorbar
    #name="chicago",  # name of the layer in the map
)

stop_segments_gdf_ndt.explore(
    m=m,  # pass the map object
    color="red",  # use red color on all points
    #marker_kwds=dict(radius=5, fill=True),  # make marker radius 10px with fill
    #tooltip="Address",  # show "name" column in the tooltip
    #tooltip_kwds=dict(labels=False),  # do not show column label in the tooltip
    #name="groceries",  # name of the layer in the map
)

stop_points_ndt.explore(
    m=m,  # pass the map object
    color="purple",  # use red color on all points
    #marker_kwds=dict(radius=5, fill=True),  # make marker radius 10px with fill
    #tooltip="Address",  # show "name" column in the tooltip
    #tooltip_kwds=dict(labels=False),  # do not show column label in the tooltip
    #name="groceries",  # name of the layer in the map
)


stops_clustered_2193_gdf_ndt.explore("cluster_id",
    m=m,  # pass the map object
    color="black",  # use red color on all points
    marker_kwds=dict(radius=5, fill=True),  # make marker radius 10px with fill
    #tooltip="Address",  # show "name" column in the tooltip
    #tooltip_kwds=dict(labels=False),  # do not show column label in the tooltip
    #name="groceries",  # name of the layer in the map
)

folium.TileLayer("Stamen Toner", show=False).add_to(
    m
)  # use folium to add alternative tiles
folium.LayerControl().add_to(m)  # use folium to add layer control

m  # show map