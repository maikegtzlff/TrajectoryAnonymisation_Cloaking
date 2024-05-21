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


#%% # Grant's final randpoint function
# https://github.com/ptal-io/locationprivacy/blob/main/notebooks/Geomasking.ipynb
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





#%% final steps
# displace centroid
sig2_m['randPoint_3857'] = sig2_m.apply(lambda row: randPoint(row.geometry, 500, 60), axis=1)
sig2_m.head()
#%% set the geometry to the random point
sig2_m.set_geometry('randPoint_3857',inplace=True, crs='EPSG:3857')
print(sig2_m.geometry)
sig2_m.head()

#%% buffer displaced centroid and assign geometry 
#sig2_m.geometry = sig2_m.geometry.buffer(500) # replaces randomPoint_3857 column
sig2_m['buffer'] = sig2_m.geometry.buffer(500)
sig2_m.set_geometry('buffer',inplace=True, crs='EPSG:3857')


print(sig2_m.geometry)
sig2_m.head()
#%% Reproject back to WGS84 (units: degrees)
sig2_m.to_crs(epsg=4326, inplace=True)
print(sig2_m.geometry)
sig2_m.head()
#%%
sig2_m.explore()