#%%
import pandas as pd
import math
import random
from shapely import Point
import numpy as np

#%%
def get_cloaking_range(row, cloaking_range, i_dist = 50, min_dist = 50):
    # (a) is input cloaking range sufficient to fully cloak MCP?
    mcp_min_cdist = int(row['length_ll_m']/2)
    min_icdist = min(cloaking_range)
    max_icdist = max(cloaking_range)+1

    if min_icdist < mcp_min_cdist:
        # MCP is unlikely to be fully covered based on minimum input geometry
        # would maximum cloaking ditance cover the MCP?
        if max_icdist < mcp_min_cdist:
            # minimum distance + minimum cloaking radius to stay as close to orginal cloaking range as possible while preserving privacy
            cmin = mcp_min_cdist
            cmax = mcp_min_cdist + i_dist
            cloaking_range = range(cmin, cmax)
            crange_comment = 'min and max'
            crange_final = str(cloaking_range)

        elif max_icdist - min_dist <= mcp_min_cdist <= max_icdist:
            # new min distance is the same as max input dist
            cmin = mcp_min_cdist
            cmax = mcp_min_cdist + i_dist
            cloaking_range = range(cmin, cmax)
            crange_comment = 'min and max'
            crange_final = str(cloaking_range)
            
        else:
            # mcp_min_cdist as minmum cloaking distance
            cmin = mcp_min_cdist
            cmax = max_icdist            
            cloaking_range = range(cmin, cmax)
            #print(f'updated cloaking range {str(cloaking_range)}')
            crange_comment = 'min'
            crange_final = str(cloaking_range)

    else:
        crange_comment = 'original'
        cmin = min_icdist
        cmax = max_icdist
        crange_final = str(cloaking_range)
        # cloaking geometry should cover MCP fully (min_icdist > mcp_min_cdist)

 
    return pd.Series([crange_comment, crange_final, cmin, cmax], index=['comment_clk_radius', 'final_cloaking_radius', 'min_cloaking', 'max_cloaking'])


#%% Grant's final randpoint function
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
    theta = math.degrees(random.random() * 2 * math.pi) # different value for each row

    # The random longitude and latitude can then be calculated
    long_rand = pt.x + r * math.cos(theta)
    lat_rand = pt.y + r * math.sin(theta)
    
    # Return the random Point geometry
    #print('generated random point')
    return pd.Series({'rndpt': Point(long_rand, lat_rand)})

#%%
def get_cloaking_geometry_MCPc_1(mcp_df):
    # (a) basis for cloaking: displace centroid of MCP randomly within MCP
    mcp_df['randPoint_MCP'] = mcp_df.apply(randPoint, axis=1) # axis=1 to apply function row-wise
    mcp_df = mcp_df.set_geometry('randPoint_MCP', crs=mcp_df.crs) # crs same as input

    # (b) buffer displaced centroid to create cloaking geometry
    # (b1) find random buffer distance within given range
    mcp_df['rndm_clk_dist'] = mcp_df.apply(lambda row: np.random.choice(range(row['min_cloaking'], row['max_cloaking'] + 1)), axis=1)
    
    # apply  random buffer distance per row 
    mcp_df['cloaking_geometry'] = mcp_df.apply(lambda row: row['randPoint_MCP'].buffer(row['rndm_clk_dist']), axis=1)
    # set geometry to cloaking_geometry
    mcp_df = mcp_df.set_geometry('cloaking_geometry', crs=mcp_df.crs)
    # remove information on randomly displaced centroid and exact cloaking distance
    # mcp_df = mcp_df.drop(columns=['randPoint_MCP', 'min_cloaking', 'max_cloaking', 'rndm_clk_dist'])

    # (c) ensure MCP is fully covered by cloaking geometry
    mcp_df['mcp_covered'] = mcp_df.apply(lambda row: row['mcp_geometry'].within(row['cloaking_geometry']), axis=1)

    return(mcp_df)


#%%
def get_cloaking_geometry_MCPc(mcp_df, cloaking_range):
    # (a) update cloaking range based on MCP
    mcp_df[['comment_clk_radius', 'final_cloaking_radius', 'min_cloaking', 'max_cloaking']] = mcp_df.apply(lambda row: get_cloaking_range(row, cloaking_range = cloaking_range), axis=1)

    # (b) get cloaking geometry
    mcp_df = get_cloaking_geometry_MCPc_1(mcp_df)

    # (c) repeat until all MCPs are covered by their cloaking geometry
    # (c1) store cloaking geometries that cover MCP
    mcp_covered = mcp_df[mcp_df['mcp_covered']==True]
    # (c2) repeat cloaking geometry generation for MCPs not covered, until all are covered
    mcp_not_covered = mcp_df[mcp_df['mcp_covered']==False]

    if not mcp_not_covered.empty:
        mcp_covered_repeat_l = []
        i = 1
        while not mcp_not_covered.empty:
            # counting while loops
            print(f'finding fitting cloaking geometry: loop {i}')

            # aim: append rows to df once mcp_covered is True
            mcp_df_2 = get_cloaking_geometry_MCPc_1(mcp_not_covered)

            if mcp_df_2['mcp_covered'].any():
                mcp_covered_repeat = mcp_df_2[mcp_df_2['mcp_covered']==True] # returns an empty df if there are no True
                mcp_covered_repeat_l.append(mcp_covered_repeat)

            i = i+1
            mcp_not_covered = mcp_df_2[mcp_df_2['mcp_covered']==False]
            
        print(len(mcp_covered_repeat_l))
        mcp_covered_repeat = pd.concat(mcp_covered_repeat_l)
        mcp_covered = pd.concat([mcp_covered, mcp_covered_repeat], ignore_index=True)


    # remove information on randomly displaced centroid and exact cloaking distance
    mcp_covered = mcp_covered.drop(columns=['randPoint_MCP', 'min_cloaking', 'max_cloaking', 'rndm_clk_dist'])

    return(mcp_covered)






