#%%
import pandas as pd
import geopandas as gpd
import folium
# set wd
os.chdir('H:/DataProcessing/MovementAnonymisation/')

#%%# load data
stop_segments_clustered = pd.read_csv('Output_291123/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg_stops_clustered.csv')

# add datetime
stop_segments_clustered['datetime_akl_tz_dt'] = pd.to_datetime(stop_segments_clustered['datetime_akl_tz']) 
print('currently no timezone assigned? ', stop_segments_clustered['datetime_akl_tz_dt'].dt.tz)
stop_segments_clustered['datetime_akl_tz_dt'] = stop_segments_clustered['datetime_akl_tz_dt'].dt.tz_convert('Pacific/Auckland')
print('currently no timezone assigned? ', stop_segments_clustered['datetime_akl_tz_dt'].dt.tz)
print(stop_segments_clustered.dtypes)

# create gdf of cluster points
stop_segments_clustered_gdf_4326 = gpd.GeoDataFrame(
    stop_segments_clustered, geometry=gpd.points_from_xy(stop_segments_clustered.lng, stop_segments_clustered.lat), crs='EPSG:4326'
)
print(stop_segments_clustered_gdf_4326.crs)
print(stop_segments_clustered_gdf_4326.geometry)
# setting crs to 2193
stop_segments_clustered_gdf_2193 = stop_segments_clustered_gdf_4326.to_crs(2193)
print(stop_segments_clustered_gdf_2193.crs)
print(stop_segments_clustered_gdf_2193.geometry)

stop_segments_clustered_gdf_2193.head()



#%% explore clusters
c_p_count = stop_segments_clustered_gdf_2193.groupby(['cluster_id'])['cluster_id'].count().to_frame()
c_p_count.rename(columns={'cluster_id': 'n'}, inplace=True)
c_p_count.reset_index(inplace=True)
# add noise label
c_p_count['cluster_id_str'] = c_p_count['cluster_id'].astype(str)
c_p_count['noise'] = c_p_count.cluster_id_str.str.startswith('-1')
c_p_count.drop(columns=['cluster_id_str'], inplace = True)
c_p_count
#%% remove noise
c_p_count_nn = c_p_count.loc[c_p_count['noise']==False] 
c_p_count_nn.sort_values(by='n', ascending=False)

#%% count clusters by user
# add uid
c_p_count_nn['uid'] = c_p_count_nn['cluster_id'].str.split('_').str[-1]

#
u_c_count_nn = c_p_count_nn.groupby(['uid'])['uid'].count().to_frame()
u_c_count_nn.rename(columns={'uid': 'n'}, inplace=True)
u_c_count_nn.reset_index(inplace=True)
print('min number of clusters by user: ', u_c_count_nn.min())
print('median number of clusters by user: ', u_c_count_nn.median())
print('max number of clusters by user: ', u_c_count_nn.max())
u_c_count_nn


#%% get stop id
#stop_segments = pd.read_csv('Output_291123/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg_stops.csv')
#stop_segments.head()
#%% only keep point_id and stop_id
#pt_id = stop_segments[['point_id', 'stop_id']]
#pt_id

#%% add stop_id to df
#stop_segments_clustered_gdf_2193_stid = stop_segments_clustered_gdf_2193.merge(pt_id, left_on='point_id', right_on='point_id',  how = 'outer')
#print('df of same length', len(stop_segments_clustered_gdf_2193) == len(stop_segments_clustered_gdf_2193_stid))
#print('not every point is a stop', stop_segments_clustered_gdf_2193_stid['stop_id'].isnull().values.any())
#stop_segments_clustered_gdf_2193_stid.head()
#%%
#stop_segments_clustered_gdf_2193 = stop_segments_clustered_gdf_2193_stid.copy()
#%% count different stop ids in clusters
# manually for biggest cluster
u_27d_00cluster = stop_segments_clustered_gdf_2193.loc[stop_segments_clustered_gdf_2193['cluster_id']=='0.0_43f3579bbbf5ebfcd7f76d14e7218a33724da27d']
print('cluster id: ', u_27d_00cluster.cluster_id.unique()[0])
print('frequency: number of distinct stops in cluster', u_27d_00cluster.stop_id.nunique()) # AttributeError: 'GeoDataFrame' object has no attribute 'stop_id'
print('number of staypoints in clutser: ', len(u_27d_00cluster))






#%% map clustered stay points, stay points, and raw trajectory 
# load raw trajectories 
t_df = pd.read_csv('Output_291123/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg.csv')
u_27d_t_df = t_df.loc[t_df['uid']=='43f3579bbbf5ebfcd7f76d14e7218a33724da27d'].copy()

u_27d_t_df_gdf_4326 = gpd.GeoDataFrame(
    u_27d_t_df, geometry=gpd.points_from_xy(u_27d_t_df.lng, u_27d_t_df.lat), crs='EPSG:4326'
)
print(u_27d_t_df_gdf_4326.crs)
print(u_27d_t_df_gdf_4326.geometry.head(1))
# setting crs to 2193
u_27d_t_df_gdf_2193 = u_27d_t_df_gdf_4326.to_crs(2193)
print(u_27d_t_df_gdf_2193.crs)
print(u_27d_t_df_gdf_2193.geometry.head(1))


# load stay points
stop_segments = pd.read_csv('Output_291123/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg_stops.csv')
u_27d_stop_segments = stop_segments.loc[stop_segments['uid']=='43f3579bbbf5ebfcd7f76d14e7218a33724da27d'].copy()

u_27d_stop_segments_gdf_4326 = gpd.GeoDataFrame(
    u_27d_stop_segments, geometry=gpd.points_from_xy(u_27d_stop_segments.lon, u_27d_stop_segments.lat), crs='EPSG:4326'
)
print(u_27d_stop_segments_gdf_4326.crs)
print(u_27d_stop_segments_gdf_4326.geometry.head(1))
# setting crs to 2193
u_27d_stop_segments_gdf_2193 = u_27d_stop_segments_gdf_4326.to_crs(2193)
print(u_27d_stop_segments_gdf_2193.crs)
print(u_27d_stop_segments_gdf_2193.geometry.head(1))

u_27d_stop_segments_gdf_2193.head()

# clusters:  focus on one user
u_27d_clusters = stop_segments_clustered_gdf_2193.loc[stop_segments_clustered_gdf_2193['uid']=='43f3579bbbf5ebfcd7f76d14e7218a33724da27d'].copy()
u_27d_clusters_nn = u_27d_clusters.loc[u_27d_clusters['cluster'] >= 0].copy() # remove noise (-1)
u_27d_clusters_nn.drop(columns=['datetime_akl_tz_dt'], inplace=True)
u_27d_clusters_nn['cluster_str'] = u_27d_clusters_nn['cluster'].astype(str)

# gdf for centroids - one centroid per cluster
u_27d_centroid = u_27d_clusters_nn.drop_duplicates(subset=['cluster'])
u_27d_centroid_gdf_4326 = gpd.GeoDataFrame(
    u_27d_centroid, geometry=gpd.points_from_xy(u_27d_centroid.centroid_lng, u_27d_centroid.centroid_lat), crs='EPSG:4326'
)
print(u_27d_centroid_gdf_4326.crs)
print(u_27d_centroid_gdf_4326.geometry.head(1))
# setting crs to 2193
u_27d_centroid_gdf_2193 = u_27d_centroid_gdf_4326.to_crs(2193)
print(u_27d_centroid_gdf_2193.crs)
print(u_27d_centroid_gdf_2193.geometry.head(1))




#%%
# map raw trajectory
m = u_27d_t_df_gdf_2193.explore() 

# add stay ponits to map
u_27d_stop_segments_gdf_2193.explore(m=m,
    color = 'purple')

# add clusters to map
u_27d_clusters_nn.explore('cluster_str',
    m=m,
    marker_kwds=dict(radius=5, fill=True)
    )

# add cluster centroid to map
u_27d_centroid_gdf_2193.explore(m=m,
    color = 'black')

# use folium to add alternative tiles
folium.LayerControl().add_to(m)  # use folium to add layer control

m  # show map
