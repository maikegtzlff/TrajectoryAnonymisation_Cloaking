
import geopandas as gpd
from shapely import Point
import pandas as pd
import math
import random


# # Grant's final randpoint function
# https://github.com/ptal-io/locationprivacy/blob/main/notebooks/Geomasking.ipynb
# This function expects a Shapely Point geometry and Buffer radius as input.
def randPoint(row):
    # maximum displacement = half the widest length of the mcp
    pt = row['geometry']
    maxdisplcmnt=row.length_ll_m/2
    mindisplcmnt = 0
    
    # Determine radius as the buffer multiplied by a random decimal value between 0 and 1
    r = (maxdisplcmnt-mindisplcmnt) * random.random() + mindisplcmnt    

    # Generate a random angle (in radians)
    theta = math.degrees(random.random() * 2 * math.pi)
    
    # The random longitude and latitude can then be calculated
    long_rand = pt.x + r * math.cos(theta)
    lat_rand = pt.y + r * math.sin(theta)
    
    # Return the random Point geometry
    return pd.Series({'rndpt': Point(long_rand, lat_rand)})



#%% function for buffer based on displaced centroid
def get_cloakingbuffer_range_(gdf, cloakingdist: range): #, maxdisplcmnt, mindisplcmnt):
    # check crs, must be in m for random point generation and buffering
    print('input crs', gdf.crs)
    if gdf.crs != 'epsg:2193':
        gdf = gdf.to_crs('EPSG:2193') 
        print('set crs to 2193 to process distances in meters')    

    # A displace centroid of clustered stop points
    #gdf['randPoint_2193'] = gdf.apply(lambda row: randPoint(row.geometry, maxdisplcmnt, mindisplcmnt), axis=1) # returns ValueError
    #gdf['randPoint_2193'] = gdf.apply(lambda x: randPoint((x.geometry), maxdisplcmnt, mindisplcmnt), axis=1)
    gdf['randPoint_2193'] = gdf.apply(randPoint_, axis=1)

    gdf.set_geometry('randPoint_2193', inplace=True, crs='EPSG:2193')


    # B buffer displaced centroid and assign geometry to gdf
    #cloakingdist_r = random.randint(cloakingdist)
    cloakingdist_r = random.choice(cloakingdist)
    print('random cloaking distance: ', cloakingdist_r)


    gdf['cloaking_geometry'] = gdf.geometry.buffer(cloakingdist_r)
    gdf.set_geometry('cloaking_geometry', inplace=True, crs='EPSG:2193')
    #gdf.to_crs(epsg=4326, inplace=True)
    print('output crs', gdf.crs)
    # add info on buffer distance to gdf
    gdf['cloaking_distance_m'] = cloakingdist_r
    gdf['range_cloaking_distance_m'] = str(cloakingdist)



    return(gdf)

#%% test function for one cluster/mcp
cp_gdf_t = cp_gdf[cp_gdf['cluster_id'] == '05001957978e7d64c4c542c191feb5e9d5365a13_1'] # point geometry
cp_gdf_t.explore()
# change name of geometry column
cp_gdf_t.rename(columns={'mcp_centroid_geometry': 'geometry'}, inplace=True)
# setting geometry to MCP geometr
cp_gdf_t.set_geometry('geometry', inplace=True, crs='EPSG:2193')

#%%
# test function  
t_buffer = get_cloakingbuffer_range_(cp_gdf_t, range(100, 150))
t_buffer.explore()
#%%



# function to check whether cloaking area fully coveres MCP
def check_mcp_fullycloaked(row):
    mcp_geom = row['mcp_geometry']
    cloaking_geom = row['cloaking_geometry']
    contains = cloaking_geom.contains(mcp_geom)
    return pd.Series({'mcp_covered': contains})

