#%%
clusters_bsed_stoppoints.explore()

#%% reduce df for testing, only look at top 2 ranks
clusters_bsed_stoppoints
#%%
print(len(clusters_bsed_stoppoints))
print(clusters_bsed_stoppoints.cluster_id.nunique())
print('each point represents one cluter', len(clusters_bsed_stoppoints) == clusters_bsed_stoppoints.cluster_id.nunique())
#%%
sig2 = clusters_bsed_stoppoints.loc[clusters_bsed_stoppoints['rank'] <= 2].reset_index()
print(len(sig2))
sig2.explore()

#%% GrantMcKenzie Geomasking: accessed 21 05 2024 / uploaded Sep 2 2023 https://github.com/ptal-io/locationprivacy/blob/main/notebooks/Geomasking.ipynb
# This function expects a Shapely Point geometry and Buffer radius as input.
def randPoint_min(pt, buff, minbuff):
    
    # Determine radius as the buffer multiplied by a random decimal value between 0 and 1
    r = (buff-minbuff) * random.random() + minbuff
    
    # Generate a random angle (in radians)
    theta = math.degrees(random.random() * 2 * math.pi)
    
    # The random longitude and latitude can then be calculated
    long_rand = pt.x + r * math.cos(theta)
    lat_rand = pt.y + r * math.sin(theta)
    
    # Return the random Point geometry
    return Point(long_rand, lat_rand)

#%%
import geopandas as gpd
from shapely import Point
import folium

# These are important for a few small tasks
import pandas as pd
from datetime import datetime
import math
import random
#%%
# set up the basemap with a Latitude, Longitude, Zoom, and Tile type.
map = folium.Map(location=[-36.85, 174.76],
           zoom_start=13,
           tiles='CartoDB positron')
map

#%% add cluster centroids
trip_geom_list = [[point.xy[1][0], point.xy[0][0]] for point in sig2.geometry]

# Iterate through list and add a marker for each trip origin
i = 0

for coordinates in trip_geom_list:
    # Place the markers with popup labels
    map.add_child(
        folium.Marker(
            location=coordinates,
            popup="<b>user</b>: "
            + str(sig2.uid[i])  # Get the uid column
            + "<br>"
            + "<b>cluster id:</b><br/>"
            + str(sig2.cluster_id[i])   
            + "<br>"
            + "<b>rank</b><br/>"
            + str(sig2['rank'][i])   
            + "<br>"
            + "<b>Time at cluster (h):</b><br/>"
            + str(round(sig2.sum_time_cluster_sec[i]/3600,2))   
            + "<br>"
            + "<b>vists to cluster:</b><br/>"
            + str(sig2.n_visits_total_cluster[i]),
            icon=folium.Icon(color="green")   # Make the Icon green
        )
    )
    i = i + 1

map
#%%
buffer = 200
# Make a copy of our original data and reproject to Spherical Mercator (units: meters)
sig2_m = sig2.copy()
sig2_m.geometry = sig2_m.geometry.to_crs(epsg=3857)

# Loop through all points (rows in our GeoDataFrame)
for i, row in sig2_m.iterrows():

    # Generate a random point
    randgeom_p = randPoint_min(gpd.GeoSeries(row.geometry), buffer, 60)
    #print('random point',randgeom)
    
    # Generate a GeoDataFrame with that random point geometry
    randgpd_p = gpd.GeoDataFrame(geometry=[randgeom_p], crs="EPSG:3857")
    #print('gdf of random point', randgpd)
    
    #reproject back to WGS84 (units: degrees)
    randgpd_p_4326 = randgpd_p.to_crs(epsg=4326)

    # Get the geometry as JSON
    p_geo_j = randgpd_p_4326.geometry.to_json()
    # Massage our json object into a GeoJSON object that folium needs
    p_folium_j = folium.GeoJson(data=p_geo_j)
    # Add the object to the map
    p_folium_j.add_to(map)

    # Buffer the random point by the buffer radius and assign to geometry property.
    randgpd_p.geometry = randgpd_p.geometry.buffer(buffer)
    
    # Reproject back to WGS84 (units: degrees)
    randgpd_p = randgpd_p.to_crs(epsg=4326)
    
    # to JSON
    b_geo_j = randgpd_p.geometry.to_json()
    
    # to Folium GeoJSON
    b_foliumgeom = folium.GeoJson(data=b_geo_j, style_function=lambda x: {"fillColor": "red"})
    
    # Add to map
    b_foliumgeom.add_to(map)

# View Map
map

#%% get buffer geometry
sig2_fb = sig2.copy()
print(sig2_fb.crs)
print(sig2_fb.crs.axis_info[0].unit_name)
sig2_fb.head()

#%% to get meters: to_crs(epsg=3857)
sig2_fb_3857 = sig2_fb.to_crs(epsg=3857)
print(sig2_fb_3857.crs)
print(sig2_fb_3857.crs.axis_info[0].unit_name)
sig2_fb_3857.head()
#%%  Determine radius as the buffer multiplied by a random decimal value between 0 and 1
radius_b = (500-60)*random.random() + 60
print('random radius:', radius_b)
# Generate a random angle (in radians)
theta_b = math.degrees(random.random() * 2 * math.pi)
print('random angle:', theta_b)


#%% The random longitude and latitude can then be calculated
sig2_fb_3857['long_rand'] = sig2_fb_3857.centroid.x + radius_b * math.cos(theta_b)
sig2_fb_3857['lat_rand'] = sig2_fb_3857.centroid.y + radius_b * math.sin(theta_b)
print(sig2_fb_3857.crs)
print(sig2_fb_3857.crs.axis_info[0].unit_name)
sig2_fb_3857.head()


#%% replace geometry column of gdf
%%time
sig2_fb_3857['centroid_rand'] = sig2_fb_3857.apply(lambda row: Point(row['long_rand'], row['lat_rand']), axis=1)

sig2_fb_3857_randc = sig2_fb_3857.set_geometry('centroid_rand')
sig2_fb_3857_randc.set_crs('epsg:3857', inplace=True)
print(sig2_fb_3857_randc.crs) 
print(sig2_fb_3857_randc.crs.axis_info[0].unit_name)
sig2_fb_3857_randc.head() 

#%%
sig2_fb_3857_randc.explore() # random points in Auckland

#%% buffer based on random point
sig2_fb_3857_randc['buffered'] = sig2_fb_3857_randc.buffer(500)
sig2_fb_3857_randc_buffered = sig2_fb_3857_randc.set_geometry('buffered')
print(sig2_fb_3857_randc_buffered.crs) 
print(sig2_fb_3857_randc_buffered.crs.axis_info[0].unit_name)
sig2_fb_3857_randc_buffered.head()
#%%
sig2_fb_3857_randc_buffered.explore() # in Auckland, buffer distance makes sense
#%% reproject
sig2_fb_4326_randc_buffered = sig2_fb_3857_randc_buffered.to_crs(epsg=4326)
print(sig2_fb_4326_randc_buffered.crs) 
print(sig2_fb_4326_randc_buffered.crs.axis_info[0].unit_name)
#%%
sig2_fb_4326_randc_buffered.explore()

#%% map original cluster centroid, displaced centroid and buffer on one map
# set up the basemap with a Latitude, Longitude, Zoom, and Tile type.
map = folium.Map(location=[-36.85, 174.76],
           zoom_start=13,
           tiles='CartoDB positron')
map
#%%
sig2_trip_geom_list = [[point.xy[1][0], point.xy[0][0]] for point in sig2.geometry]

# Iterate through list and add a marker for each trip origin
i = 0

for coordinates in sig2_trip_geom_list:
    # Place the markers with popup labels
    map.add_child(
        folium.Marker(
            location=coordinates,
            popup="<b>ID</b>: "
            + str(sig2.cluster_id[i]),
            icon=folium.Icon(color="green")   # Make the Icon green
        )
    )
    i = i + 1

map
#%%
sig2_fb_4326_randc = sig2_fb_3857_randc.to_crs(epsg=4326)
sig2_fb_4326_randc_fjson = sig2_fb_4326_randc.drop(columns=['geometry', 'buffered'])
sig2_fb_4326_randc_gjson = folium.features.GeoJson(sig2_fb_4326_randc_fjson, 
                            name="displaced centroid")
# Check the GeoJSON features

#sig2_fb_4326_randc_gjson.data.get('features')
sig2_fb_4326_randc_gjson.add_to(map)
map
#%% add buffer
sig2_fb_4326_randc_buffered_fjson = sig2_fb_4326_randc_buffered.drop(columns=['geometry', 'centroid_rand'])
sig2_fb_4326_randc_buffered_fjson_gjson = folium.features.GeoJson(sig2_fb_4326_randc_buffered_fjson, 
                            name="buffer of displaced centroid", style_function=lambda x: {"fillColor": "red"})


# Add to map
sig2_fb_4326_randc_buffered_fjson_gjson.add_to(map)

map




#%%
#%% GrantMcKenzie Geomasking: accessed 21 05 2024 / uploaded Sep 2 2023 https://github.com/ptal-io/locationprivacy/blob/main/notebooks/Geomasking.ipynb
# This function expects a Shapely Point geometry and Buffer radius as input.
def randPoint_min(pt, buff, minbuff):
    
    # Determine radius as the buffer multiplied by a random decimal value between 0 and 1
    r = (buff-minbuff) * random.random() + minbuff
    
    # Generate a random angle (in radians)
    theta = math.degrees(random.random() * 2 * math.pi)
    
    # The random longitude and latitude can then be calculated
    long_rand = pt.centroid.x + r * math.cos(theta)
    lat_rand = pt.centroid.y + r * math.sin(theta)
    
    # Return the random Point geometry
    return Point(long_rand, lat_rand)