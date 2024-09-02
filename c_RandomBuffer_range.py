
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
    # maximum displacement = half the widest length of the mcp
    # gdf.geometry.name
    pt = row['mcp_centroid_geometry']
    maxdisplcmnt=row['length_ll_m']/2
    mindisplcmnt = 0
    
    # Determine radius as the buffer multiplied by a random decimal value between 0 and 1
    r = (maxdisplcmnt-mindisplcmnt) * random.random() + mindisplcmnt    

    # Generate a random angle (in radians)
    theta = math.degrees(random.random() * 2 * math.pi)
    
    # The random longitude and latitude can then be calculated
    long_rand = pt.x + r * math.cos(theta)
    lat_rand = pt.y + r * math.sin(theta)
    
    # Return the random Point geometry
    #print('generated random point')
    return pd.Series({'rndpt': Point(long_rand, lat_rand)})


# 
def get_polygon_width(polygon):
    if polygon.is_empty:
        return 0
    minx, miny, maxx, maxy = polygon.bounds
    return(maxx - minx)

# function for buffer based on displaced centroid
def get_cloakingbuffer_range(mcp_cntrid, cloakingdist: range): #, maxdisplcmnt, mindisplcmnt):
    # check crs, must be in m for random point generation and buffering
    print('input crs', mcp_cntrid.crs)
    if mcp_cntrid.crs != 'epsg:2193':
        mcp_cntrid = mcp_cntrid.to_crs('EPSG:2193') 
        print('set crs to 2193 to process distances in meters')    

    # already proivded as input
    # A get centroid and longest line of MCP
    #cp_gdf_u_c = get_mcp_info(gdf)
    #print(cp_gdf_u_c.geometry.name)

    # B displace centroid of clustered stop points
    mcp_cntrid['randPoint_2193'] = mcp_cntrid.apply(randPoint, axis=1) # axis=1 to apply function row-wise
    mcp_cntrid_rndm = mcp_cntrid.set_geometry('randPoint_2193', crs='EPSG:2193')


    # C buffer displaced centroid and assign geometry to gdf
    # aim: different buffer distance for each MCP = each row in the gdf
    # apply function row-wise
    mcp_cntrid_rndm['cloaking_geometry'] = mcp_cntrid_rndm['randPoint_2193'].apply(lambda geom: geom.buffer(random.choice(cloakingdist)))
    mcp_cntrid_clk = mcp_cntrid_rndm.set_geometry('cloaking_geometry', crs='EPSG:2193')
    
    #gdf.to_crs(epsg=4326, inplace=True)
    print('output crs', mcp_cntrid_clk.crs)

    # add info on buffer distance to gdf
    mcp_cntrid_clk['range_cloaking_distance_m'] = str(cloakingdist)
    mcp_cntrid_clk['cloaking_distance_m'] = (mcp_cntrid_clk['cloaking_geometry'].apply(get_polygon_width))/2
    print('generated cloaking geometry')

    return(mcp_cntrid_clk)



# function to check whether cloaking area fully coveres MCP
def check_mcp_fullycloaked(row):
    mcp_geom = row['mcp_geometry']
    cloaking_geom = row['cloaking_geometry']
    contains = cloaking_geom.contains(mcp_geom)
    return pd.Series({'mcp_covered': contains})

