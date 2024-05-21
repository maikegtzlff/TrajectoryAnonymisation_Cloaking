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
buffer = 500
# Make a copy of our original data and reproject to Spherical Mercator (units: meters)
sig2_m = sig2.copy()
sig2_m.geometry = sig2_m.geometry.to_crs(epsg=3857)

# Loop through all points (rows in our GeoDataFrame)
for i, row in sig2_m.iterrows():

    # Generate a random point
    randgeom = randPoint_min(gpd.GeoSeries(row.geometry), buffer, 10)
    #print('random point',randgeom)
    
    # Generate a GeoDataFrame with that random point geometry
    randgpd = gpd.GeoDataFrame(geometry=[randgeom], crs="EPSG:3857")
    #print('gdf of random point', randgpd)
    
    #reproject back to WGS84 (units: degrees)
    randgpd4326 = randgpd.to_crs(epsg=4326)

    # Get the geometry as JSON
    geo_j = randgpd4326.geometry.to_json()
    # Massage our json object into a GeoJSON object that folium needs
    folium_j = folium.GeoJson(data=geo_j)
    # Add the object to the map
    folium_j.add_to(map)

    # Buffer the random point by the buffer radius and assign to geometry property.
    randgpd.geometry = randgpd.geometry.buffer(buffer)
    
    # Reproject back to WGS84 (units: degrees)
    randgpd = randgpd.to_crs(epsg=4326)
    
    # to JSON
    geo_j = randgpd.geometry.to_json()
    
    # to Folium GeoJSON
    foliumgeom = folium.GeoJson(data=geo_j, style_function=lambda x: {"fillColor": "red"})
    
    # Add to map
    foliumgeom.add_to(map)

# View Map
map