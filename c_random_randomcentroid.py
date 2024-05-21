#%%
# These will do the heavy lifting
# Make sure to install the modules if they don't already exist
import sys
!{sys.executable} -m pip install geopandas
!{sys.executable} -m pip install shapely
!{sys.executable} -m pip install folium

import geopandas as gpd
from shapely import Point
import folium

# These are important for a few small tasks
import pandas as pd
from datetime import datetime
import math
import random

#%%
sig2.explore()
#%%
if sig2.crs != 'epsg:4326':
    sig2 = sig2.set_crs('EPSG:4326') # data is in WGS84 (lat/lng)
    print('set crs to 4326')

sig2.head()    # Look at the first few rows.
#%% https://github.com/ptal-io/locationprivacy/blob/main/notebooks/Geomasking.ipynb


#%% final function
# This function expects a Shapely Point geometry and Buffer radius as input.
def randPoint(pt, buff, minbuff):
    
    # Determine radius as the buffer multiplied by a random decimal value between 0 and 1
    r = (buff-minbuff) * random.random() + minbuff    

    # Generate a random angle (in radians)
    theta = math.degrees(random.random() * 2 * math.pi)
    
    # The random longitude and latitude can then be calculated
    long_rand = pt.x + r * math.cos(theta)
    lat_rand = pt.y + r * math.sin(theta)
    
    # Return the random Point geometry
    return Point(long_rand, lat_rand)

#%% randomised buffer
# set up the basemap with a Latitude, Longitude, Zoom, and Tile type.
map = folium.Map(location=[-36.85, 174.76],
           zoom_start=13,
           tiles='CartoDB positron')
map
#%%
for i, row in sig2.iterrows():
    geo_j = gpd.GeoSeries(row.geometry).to_json()
    folium_j = folium.GeoJson(data=geo_j)
    folium_j.add_to(map)

map
#%%
# Make a copy of our original data and reproject to Spherical Mercator (units: meters)
sig2_m = sig2.copy()
sig2_m.geometry = sig2_m.geometry.to_crs(epsg=3857)

buffer = 200
minbuff = 60

# Loop through all points (rows in our GeoDataFrame)
for i, row in sig2_m.iterrows():

    # Generate a random point
    randgeom = randPoint(gpd.GeoSeries(row.geometry), buffer, minbuff)
    
    # Generate a GeoDataFrame with that random point geometry
    randgpd = gpd.GeoDataFrame(geometry=[randgeom], crs="EPSG:3857")
    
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
# original point geometries as blue markers, random circle region in red
# random circle region will always contain the original markers = important for maintaining a useful dataset


#%%
sig2_m.head()

#%% Grant's final randpoint function
def randPoint(pt, buff, minbuff):
    
    # Determine radius as the buffer multiplied by a random decimal value between 0 and 1
    r = (buff-minbuff) * random.random() + minbuff    

    # Generate a random angle (in radians)
    theta = math.degrees(random.random() * 2 * math.pi)
    
    # The random longitude and latitude can then be calculated
    long_rand = pt.x + r * math.cos(theta)
    lat_rand = pt.y + r * math.sin(theta)
    
    # Return the random Point geometry
    return Point(long_rand, lat_rand)





#%% final steps
# displace centroid
sig2_m['randPoint_3857'] = sig2_m.apply(lambda row: randPoint(row.geometry, 500, 60), axis=1)
sig2_m.head()
#%% set the geometry to the random point
sig2_m.set_geometry('randPoint_3857',inplace=True, crs='EPSG:3857')
print(sig2_m.geometry)
sig2_m.head()

#%% buffer displaced centroid and assign geometry 
sig2_m.geometry = sig2_m.geometry.buffer(500) # replaces randomPoint_3857 column
print(sig2_m.geometry)
sig2_m.head()
#%% Reproject back to WGS84 (units: degrees)
sig2_m.to_crs(epsg=4326, inplace=True)
sig2_m.explore()