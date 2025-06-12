#%%
import osmnx as ox
import geopandas as gpd

# Define the location for Auckland, NZ
location = 'Auckland, New Zealand'

# Define healthcare-related POI tags
tags = {'amenity': ['baby_hatch', 'clinic', 'doctors', 'hospital', 'social_facility']}

# Download healthcare POI data for Auckland using osmnx
gdf_healthcare = ox.geometries_from_place(location, tags=tags)

# Print the first few rows to check the data
gdf_healthcare.head()

#%%
gdf_healthcare_i = gdf_healthcare.reset_index()
print(gdf_healthcare_i['element_type'].unique())
print(gdf_healthcare_i.geom_type.unique()) # point, polyon, multipolygon
print(gdf_healthcare_i['amenity'].unique())

#%%
gdf_healthcare_i.explore(tooltip='amenity') # some are points, some are polygons

#%% find duplicate pois
#gdf_healthcare_i.sort_values(by='osmid').head(250)
#osmid_d = gdf_healthcare_i[gdf_healthcare_i.duplicated(subset=['osmid'], keep=False)]
#osmid_d = gdf_healthcare_i['osmid'][gdf_healthcare_i['osmid'].duplicated(keep=False)].unique()
#osmid_d
# point and polygon representing the same poi do not have the same osmid...
# --> point in polygon, only interested in category, i.e., hospital (which should be matching)
# OR
# link point POIs to building footprint, ignore polygon POI 
# but, polygon covers larger senstive area, should not be ignored 
# AND not every polygon has a point poi attaced to it
# match smaller building footprints with larger polygon POI?

#%% link POIs to building footprints
# load building footrpint
b = gpd.read_file('D:/AdditionalData/Linz_buildingFootprints/kx-nz-building-outlines-SHP/nz-building-outlines.shp')
b.head()


#%% check crs
print(b.crs)
print(gdf_healthcare_i.crs)

b_2193 = b.to_crs(epsg=2193)
gdf_healthcare_i_2193 = gdf_healthcare_i.to_crs(epsg=2193)

print(b_2193.crs)
print(gdf_healthcare_i_2193.crs)


#%%
b_2193.head(500).explore()
#%%
b_2193_r = b_2193[['building_i', 'name', 'use', 'geometry']].copy()
#%% join point pois to building outlines
# tidy up columns
print(list(gdf_healthcare_i_2193.columns))
print(gdf_healthcare_i_2193['healthcare:speciality'].unique())
print(gdf_healthcare_i_2193['ref:linz:building_id'].unique()) # only two building id's - data set for Auckland
# b[b['building_i'].isin(['4059397', '4061275'])] # not the same id

gdf_healthcare_i_2193_rc = gdf_healthcare_i_2193[['osmid', 'geometry', 'amenity', 'name', 'healthcare']].copy()

gdf_healthcare_i_2193_rc.head()
 
#%%
# seperate poi by point vs polygon geometry type
print(gdf_healthcare_i_2193_rc.geom_type.value_counts())

poi_pt_2193 = gdf_healthcare_i_2193_rc[gdf_healthcare_i_2193_rc.geom_type == 'Point']
poi_poly_2193 = gdf_healthcare_i_2193_rc[gdf_healthcare_i_2193_rc.geom_type.isin(['Polygon', 'MultiPolygon'])]

print(len(gdf_healthcare_i_2193_rc) == (len(poi_pt_2193) + len(poi_poly_2193)))

poi_pt_2193.head()

#%% 
%%time
# join points pois to building footprint

pois_pb_sjoin_2193 = gpd.sjoin(b_2193_r, poi_pt_2193, how='inner', predicate='intersects') # left to keep building footprint geometry
print(len(poi_pt_2193) == len(pois_pb_sjoin_2193)) # false, i.e., some pois do not have a builfing footprint - investigate

pois_pb_sjoin_2193.explore()
#%% identifyi pois without a building footprint
poi_pt_nb_2193 = poi_pt_2193[~poi_pt_2193['osmid'].isin(pois_pb_sjoin_2193['osmid'])]
print(len(poi_pt_nb_2193) == (len(poi_pt_2193) - len(pois_pb_sjoin_2193)))

m = pois_pb_sjoin_2193.explore()
poi_pt_2193.explore(color = 'red', m=m)
poi_pt_nb_2193.explore(color = 'black', m=m)

#%%
poi_pt_nb_2193.to_file('D:/AdditionalData/poi_pt_n_b_2193.geojson', driver='GeoJSON')
#%% combined point pois (now whith building footprint) with polygon pois
print(len(poi_poly_2193))
m = poi_poly_2193.explore()
pois_pb_sjoin_2193.explore(color='red', m=m)
#%%
# rename name_right to name
pois_pb_spatial_join.rename(columns={'name_right': 'name', 'name_left':'name_LINZ'}, inplace=True)

# add column for data source
pois_pb_sjoin_2193['data_source'] = 'OSM point represented by LINZ building footprint'
poi_poly_2193['data_source'] = 'OSM polygon'
# append dfs
poi_poly_b_2193 = pd.concat([poi_poly_2193, pois_pb_sjoin_2193], ignore_index=True)
print(type(poi_poly_b_2193))
poi_poly_b_2193
#%%
poi_poly_b_2193.explore()


#%%
%%time
poi_pt_nb_2193_nearestpoly = gpd.sjoin_nearest(poi_pt_nb_2193, b_2193_r, how='right', distance_col="distances")
poi_pt_nb_2193_nearestpoly
#%% only keep nearest polygon
# sort by distances
poi_pt_nb_2193_nearestpoly.sort_values(by='distances', inplace=True)
poi_pt_nb_2193_nearestpoly_unique_osmid = poi_pt_nb_2193_nearestpoly.drop_duplicates(subset='osmid', keep='first')
print('median distance between point poi and linz building footrpint: ', poi_pt_nb_2193_nearestpoly_unique_osmid.distances.median())
print('min distance: ', poi_pt_nb_2193_nearestpoly_unique_osmid.distances.min())
print('max distance: ', poi_pt_nb_2193_nearestpoly_unique_osmid.distances.max())

poi_pt_nb_2193_nearestpoly_unique_osmid
#%% accept distances under 10m
# 18m is too far, osmid assigned to building next door
poi_pt_nb_2193_nearestpoly_u10 = poi_pt_nb_2193_nearestpoly_unique_osmid[poi_pt_nb_2193_nearestpoly_unique_osmid['distances'] <= 10]
poi_pt_nb_2193_nearestpoly_u10
#%% visual inspection
# one is off - Community Pantry
u10_cp = poi_pt_nb_2193_nearestpoly_u10[poi_pt_nb_2193_nearestpoly_u10['name_left'] == 'Community Pantry']
m = u10_cp.explore()
poi_pt_nb_2193.explore(color = 'red', m=m)
#%% remove this one from sample
poi_pt_nb_2193_nearestpoly_u10_dropped = poi_pt_nb_2193_nearestpoly_u10[poi_pt_nb_2193_nearestpoly_u10['osmid'] != u10_cp.osmid.unique()[0]]
print(len(poi_pt_nb_2193_nearestpoly_u10_dropped))
#%% under 10m ok, apart from 
# community pantry - might be off [[1]]
t = poi_pt_nb_2193_nearestpoly[poi_pt_nb_2193_nearestpoly['osmid'] == u10_cp.osmid.unique()[0]]
t.iloc[[1]].explore() # the building that should be assigned to the community pantry
#%% poi points manuallly assigned to building footprints
poi_b_manually = pd.concat([poi_pt_nb_2193_nearestpoly_u10_dropped,  t.iloc[[1]]], ignore_index=True)
poi_b_manually

#%% look at poi points still not assigned to a building
poi_pt_nb_2193_am = poi_pt_nb_2193[~poi_pt_nb_2193['osmid'].isin(poi_b_manually.osmid.unique())]

poi_pt_nb_2193_am.explore()
#%%
poi_pt_nb_2193_am.to_file('D:/AdditionalData/poi_pt_nb_2193_am.geojson', driver='GeoJSON') # the four pois that do not have a LINZ buidling footprint associated with them

#%% join all POI
# pois as points: poi_pt_nb_2193_am
poi_pt_nb_2193_am['data_source'] = 'OSM point'

# pois as polygons
# manually: poi_b_manually
poi_b_manually['data_source'] = 'OSM point represented by closest LINZ building footprint (u10m)'
poi_b_manually.rename(columns={'name_left': 'name', 'name_right':'name_LINZ'}, inplace=True)

# intersect and originally as polygon: poi_poly_b_2193
poi_final_2193 = pd.concat([poi_poly_b_2193, poi_b_manually, poi_pt_nb_2193_am], ignore_index=True)
print(len(gdf_healthcare_i_2193) == len(poi_final_2193))
poi_final_2193.explore()

#%%
poi_final_2193_r = poi_final_2193[['osmid', 'geometry', 'amenity', 'name', 'healthcare', 'data_source']].copy()
poi_final_2193_r


#%% buffer each POI, as significant locations might be nearby - extra layer of protection
# GPS error: 15m
print(poi_final_2193_r.crs)
poi_final_2193_r_b30 = poi_final_2193_r.copy()
poi_final_2193_r_b30['geometry'] = poi_final_2193_r_b30.buffer(30)
poi_final_2193_r_b30.explore()


#%% link unanonymised trajectory points to health care (info on ome work? after clustering)
# spatial join / point in polygon
# polygon: poi_final_2193_r_b30
# 'raw' trajectories: noise filtered trajectories = traj_gdf_nf_a_2193
#%%time
traj_df_nf_a = pd.read_csv('output/UberNear/preprocessing/230524_150524_maike_test_all_noisefiltered.csv')

traj_gdf_nf_a = gpd.GeoDataFrame(traj_df_nf_a, geometry = gpd.points_from_xy(traj_df_nf_a.lng, traj_df_nf_a.lat), crs='EPSG:4326') 
traj_gdf_nf_a_2193 = traj_gdf_nf_a.to_crs(2193)
print(traj_gdf_nf_a_2193.crs)
#%%
%%time
# POIs are sensetive to any user, not trajectory id specific
traj_gdf_nf_a_2193_poi = gpd.sjoin(traj_gdf_nf_a_2193, poi_final_2193_r_b30, how='inner', predicate='intersects') 
len(traj_gdf_nf_a_2193_poi)
#%%
m = poi_final_2193_r_b30.explore(color='red')
poi_final_2193_r.explore(color='black', m=m)
gdf_healthcare_i.explore(color='black', m=m)
traj_gdf_nf_a_2193_poi.head(500).explore(m=m)
#%%
traj_gdf_nf_a_2193['proxy_poi'] = np.where(traj_gdf_nf_a_2193['point_id'].isin(traj_gdf_nf_a_2193_poi.point_id.unique()), 'POI health', 999)
print(traj_gdf_nf_a_2193['proxy_poi'].unique())
traj_gdf_nf_a_2193.head()

#%%
traj_gdf_nf_a_2193.head(1000).explore(color='proxi_poi', cmap='viridis') # duplicate location?
#%%
print(traj_gdf_nf_a_2193.head(1000).lng.nunique()) # 3
print(traj_gdf_nf_a_2193.head(1000).lat.nunique()) # 1
print(traj_gdf_nf_a_2193.head(1000).uid.nunique())
print(traj_gdf_nf_a_2193.head(1000).uid.unique()) # '05001957978e7d64c4c542c191feb5e9d5365a13'
print(traj_gdf_nf_a_2193.head(1000).tid.nunique())
print(traj_gdf_nf_a_2193.head(1000).unix_timestamp.nunique())
