

#%% haversine distance
# https://stackoverflow.com/questions/66296081/how-to-pass-columns-in-two-data-frames-to-haversine-function
# Feb 20, 2021 j-i-l

#import pandas as pd
#import numpy as np

def haversine_array(lon1, lat1, lon2, lat2):
    """
    Calculate the great circle distance between two points 
    on the earth (specified in decimal degrees)
    """
    # convert decimal degrees to radians 
    lon1, lat1, lon2, lat2 = map(lambda x: x/360.*(2*np.pi), [lon1, lat1, lon2, lat2])
    # haversine formula 
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = np.sin(dlat/2)**2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon/2)**2
    c = 2 * np.arcsin(np.sqrt(a)) 
    km = 6367 * c
    return km

#%% calculate haversine distance
lon1 = donutmask_200m_geom['lon_d'].astype(float)
lat1 = donutmask_200m_geom['lat_d'].astype(float)
lon2 = donutmask_200m_geom['lon_r'].astype(float)
lat2 = donutmask_200m_geom['lat_r'].astype(float)

# using the haversine implementation above

donutmask_200m_geom['haversine_dist'] = haversine_array(lon1, lat1, lon2, lat2)
donutmask_200m_geom.head()
#%%

