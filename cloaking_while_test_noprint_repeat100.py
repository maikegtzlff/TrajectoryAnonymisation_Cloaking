#%% 
#import gc
#gc.enable()
#%% 
import geopandas as gpd
import shapely
from shapely import Point
import pandas as pd
import math
import random

#%% reading files from
# set wd
os.chdir('D:/DataProcessing/CloakingTrajectories/')

# writing files to
# "E:/DataProcessing/CloakingTrajectories'
#%%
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
    #print('input crs', mcp_cntrid.crs)
    if mcp_cntrid.crs != 'epsg:2193':
        mcp_cntrid = mcp_cntrid.to_crs('EPSG:2193') 
        #print('set crs to 2193 to process distances in meters')    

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
    #print('output crs', mcp_cntrid_clk.crs)

    # add info on buffer distance to gdf
    mcp_cntrid_clk['range_cloaking_distance_m'] = str(cloakingdist)
    mcp_cntrid_clk['cloaking_distance_m'] = (mcp_cntrid_clk['cloaking_geometry'].apply(get_polygon_width))/2
    #print('generated cloaking geometry')

    return(mcp_cntrid_clk)



# function to check whether cloaking area fully coveres MCP
def check_mcp_fullycloaked(row):
    mcp_geom = row['mcp_geometry']
    cloaking_geom = row['cloaking_geometry']
    contains = cloaking_geom.contains(mcp_geom)
    return pd.Series({'mcp_covered': contains})


######

#%% functions to cloak one user 
def get_cloaking_mcp_iteration(gdf_mcp, cloakingdist_m, n_iteration = 500): 
    
    # (1) generate buffered random point aka 'cloaking_geometry'
    gdf_cloakingarea = get_cloakingbuffer_range(gdf_mcp, cloakingdist_m)

    # (2) ensure mcp is fully covered by cloaking area
    gdf_cloakingarea['mcp_covered'] = gdf_cloakingarea.apply(check_mcp_fullycloaked, axis=1)
    # subset mcp's fully covered by cloaking area
    gdf_cloakingarea_covered = gdf_cloakingarea[gdf_cloakingarea['mcp_covered'] == True]
    gdf_cloakingarea_covered['mcp_covered_loop'] = 0

    #print('number of MCPs covered in first try:', len(gdf_cloakingarea_covered))

    gdf_cloakingarea_refresh = gdf_cloakingarea[gdf_cloakingarea['mcp_covered'] != True]
    #print('number of MCPs not covered in first try: ', len(gdf_cloakingarea_refresh))
    #print(' ')
    # drop clusters with no MCP
    gdf_cloakingarea_refresh.dropna(subset=['cluster_id'], inplace=True)

    # for some users/trajectories, the first random cloaking area might cover all MCPs
    # for others, colarking areas have to be generated again
    if not gdf_cloakingarea_refresh.empty:
        #print('not all MCPs covered by random cloaking area, re-try up to 500 times')
        # (3) genereate cloaking area until MCP is covered
        i_loop = 0
        covered_arefresh = []
        while i_loop <= n_iteration and not gdf_cloakingarea_refresh['mcp_covered'].all():
          # The loop will terminate when either i_loop reaches 500 or all values in 'mcp_covered' are True
          i_loop = i_loop + 1
          #print(f'iteration: {i_loop}')
          # (1a) generate random cloaking area
          gdf_cloakingarea_refresh = get_cloakingbuffer_range(gdf_cloakingarea_refresh, cloakingdist_m)
          # (2a) make sure condition is met
          gdf_cloakingarea_refresh['mcp_covered'] = gdf_cloakingarea_refresh.apply(check_mcp_fullycloaked, axis=1)
          # store and remove MCPs that are covered
          gdf_cloakingarea_coveredarefresh = gdf_cloakingarea_refresh[gdf_cloakingarea_refresh['mcp_covered'] == True]
          gdf_cloakingarea_coveredarefresh['mcp_covered_loop'] = i_loop
          covered_arefresh.append(gdf_cloakingarea_coveredarefresh)
          #print(f'number of MCPs covered in {i_loop}th try:', len(gdf_cloakingarea_coveredarefresh))
          gdf_cloakingarea_refresh = gdf_cloakingarea_refresh[gdf_cloakingarea_refresh['mcp_covered'] != True]

          #print('mcp covered', gdf_cloakingarea_refresh['mcp_covered'].all())
          #print(' ')
          #if i_loop == n_iteration:
          #     print(f'stopped while loop after {i_loop}th iteration')

        # add MCPs covered in while loop to df
        covered_arefresh_df = pd.concat(covered_arefresh, ignore_index=True)
        gdf_cloakingarea_covered_final = pd.concat([gdf_cloakingarea_covered, covered_arefresh_df], ignore_index=True)
        gdf_cloakingarea_covered_final['mcp_covered_witin_input_range'] = True
    else:
        #print('all MCPs covered on first try')
        gdf_cloakingarea_covered_final = gdf_cloakingarea_covered.copy()
        gdf_cloakingarea_covered_final['mcp_covered_witin_input_range'] = True

    return(gdf_cloakingarea_covered_final, gdf_cloakingarea_refresh)


#%% increase cloaking distance if needed
def get_cloaking_mcp_covered(gdf_mcp: gpd.GeoDataFrame, cloakingdist_m, n_increase = 51, n_iteration = 500):
    
    gdf_cloakingarea_covered_final, gdf_cloakingarea_refresh = get_cloaking_mcp_iteration(gdf_mcp, cloakingdist_m, n_iteration)
    #print('inital buffering done')
        
    # (4) increase cloaking distance after 500 iterations
    if not gdf_cloakingarea_refresh.empty:
        #print('must increase buffer distance to cover MCP')
        #print(f'increasing by {n_increase}m')
        # keep increasing until all MCP are covered
        # while - must be covered at some point, right?
        mcp_covered = []
        og_cloakingdist_m = cloakingdist_m

        while not gdf_cloakingarea_refresh['mcp_covered'].all():
            #print(f'mcp not covered by input cloaking distance, creating new random cloaking distance within range and increasing by {n_increase}m')
            # increase the maximum input range to the new minimum, add n_increase (i.e., 50m) as the new maximum
            min_cloakingdist =  max(cloakingdist_m) 
            max_cloakingdist =  min_cloakingdist + n_increase
            cloakingdist_m = range(min_cloakingdist, max_cloakingdist)
            #print('range of increased cloaking distance', cloakingdist_m)
            # range not updating as acpected, stays at 

            # check whether MCP is covered by buffer
            gdf_cloakingarea_covered_final_increased, gdf_cloakingarea_refresh = get_cloaking_mcp_iteration(gdf_cloakingarea_refresh, cloakingdist_m, n_iteration)
            #print('mcps now covered', len(gdf_cloakingarea_covered_final_increased))
            gdf_cloakingarea_covered_final_increased['mcp_covered_witin_input_range'] = False
            mcp_covered.append(gdf_cloakingarea_covered_final_increased)
            #print('mcps that require increased cloaking range', len(gdf_cloakingarea_refresh))

        mcp_covered_increased = pd.concat(mcp_covered, ignore_index=True)

        gdf_cloakingarea_covered_final = pd.concat([gdf_cloakingarea_covered_final, mcp_covered_increased], ignore_index=True)
        gdf_cloakingarea_covered_final['og_input_range'] = str(og_cloakingdist_m)
    
    else:
        #print('NO need to increase buffer distance')
        gdf_cloakingarea_covered_final['og_input_range'] = str(cloakingdist_m)

    return(gdf_cloakingarea_covered_final)



#%% next: cloaking aka point in polygon
def get_cloaked_traj(gdf_traj_nf: gpd.GeoDataFrame, gdf_mcp: gpd.GeoDataFrame, cloakingdist_m, n_increase = 51, n_iteration = 500):
 
    # (1) generate buffer (within range) around randomly displaced MCP centroid
    cloakingarea_covered  = get_cloaking_mcp_covered(gdf_mcp=gdf_mcp, cloakingdist_m=cloakingdist_m,  n_increase = n_increase, n_iteration = n_iteration)

    # (1) cloaking: point in polygon
    # identify points to remove from trajectory
    points_intersect = gpd.sjoin(gdf_traj_nf, cloakingarea_covered, predicate='intersects') 
    #print('points to remove:', type(points_intersect))
    # removing points from trajectory
    cloaked_t = gdf_traj_nf[~gdf_traj_nf.point_id.isin(points_intersect.point_id.unique())]

    # want to keep information on how many trajectories/MCPs have been cloaked at an increased ranged

    return(cloaked_t, points_intersect)

#%% get maxium length of mcp
# https://gis.stackexchange.com/questions/370394/getting-maximum-length-inside-polygon-using-geopandas
# BERA Aug 3, 2020
#import geopandas as gpd
from shapely import LineString, segmentize
from itertools import combinations

def get_longestline(polygongeometry):
    """A function which finds the approximate longest line in an input polygon geometry"""
    #List all coordinates in the polygon exterior
    all_vertex_coordinates = list(polygongeometry.exterior.coords)
    #Create line between all combinations of them
    all_lines = [LineString(vertexpair) for vertexpair in combinations(all_vertex_coordinates, 2)]
    #Intersect/clip each of them with the input polygon geometry
    clipped = [polygongeometry.intersection(line) for line in all_lines]
    #Extract the lines, other possible intersection outputs can be geometry collections and points
    clipped = [line for line in clipped if isinstance(line, LineString)]
    #Find the longest line    
    longest_line = max(clipped, key=lambda x: x.length)
    return longest_line    

#%% update get info on mcp function
def get_mcp_info_f(mcp_gdf):
    # remove MCP where area is 0 (geometry problems)
    mcp_gdf_d = mcp_gdf.drop(mcp_gdf[mcp_gdf['area'] == 0].index) # dropping clusters because their MCP is 0
    #print('number of mcp with 0m2 removed:', len(mcp_gdf) - len(mcp_gdf_d))

    # Create a column of densified geometry (vertices inserted every x distance).
    # Shorter length = more accurate longest line but longer computation time. Start with a high value and lower it,
    # until the accuracy of the longest line is acceptable. Otherwise the script will be very slow for large datasets.
    mcp_gdf_d['densified_geometry'] = mcp_gdf_d.apply(
        lambda x: shapely.segmentize(geometry=x.geometry, max_segment_length=100), axis=1) #Insert extra vertices every 100 m.
    mcp_gdf_d['longestline'] = mcp_gdf_d.densified_geometry.apply(get_longestline) #Apply the function
    # get length of longest line
    mcp_gdf_d['length_ll_m'] = mcp_gdf_d['longestline'].length
    
    # not needed as we dropped the id column
    # rename columns to match other df
    # mcp_gdf_d.rename(columns={'id':'cluster_id'}, errors='raise', inplace='True')
    
    # get info on mcp type
    mcp_gdf_d['centroid_type']= mcp_gdf.MCP_type.unique()[0] 

    # get centroid of mcp and set geometry to centroid
    mcp_gdf_d['mcp_centroid_geometry'] = mcp_gdf_d.centroid
    mcp_gdf_d.rename(columns={'geometry':'mcp_geometry'}, inplace=True) # rename original geometry colums
    mcp_gdf_d.set_geometry('mcp_centroid_geometry', inplace=True)

    return(mcp_gdf_d)


#%% function to apply cloaking to each users individually
def get_cloaked_traj_final(gdf_traj_nf: gpd.GeoDataFrame, 
                           gdf_mcp: gpd.GeoDataFrame, clustered_ranked, siglvl, 
                           cloakingdist_m, n_increase = 51, n_iteration = 500, 
                           expected_crs=2193):
    
    # (0) check input requirements
    # trajectory must be a gdf in 2193
    if gdf_traj_nf.crs != expected_crs or gdf_mcp.crs != expected_crs: 
        #print(f'gdf must be in {expected_crs}, but got {gdf_traj_nf.crs} for gdf_traj_nf, {gdf_mcp.crs} for gdf_mcp') 
        #print('transforming crs')
        gdf_traj_nf.to_crs(expected_crs, inplace=True)
        #print(gdf_traj_nf.crs)
        gdf_mcp.to_crs(expected_crs, inplace=True)
        #print(gdf_mcp.crs)
        #print(' ')

    # (1a) prep clusters for merging
    # drop duplicate clusters, only interested in one point represneting the cluster centroid and rank
    clustered_ranked_centroid = clustered_ranked.drop_duplicates(subset=['cluster_id'])
    # set geometry to centroid
    clustered_ranked_centroid['cluster_centroid_geom_2193'] = clustered_ranked_centroid.apply(lambda row: Point(row['centroid_lng_2193'], row['centroid_lat_2193']), axis=1)
    clustered_ranked_centroid.set_geometry('cluster_centroid_geom_2193')
    # clean up df
    # remove columns linked to individual stop points
    clustered_ranked_centroid.drop(columns=['stop_id', 'geometry_stoppoint', 'start_time', 'end_time','traj_id', 'duration_s', 'lng', 'lat', 'cluster', 'lng_2193', 'lat_2193'], inplace=True)
    clustered_ranked_centroid['centroid_type']='cluster_centroid'

    # (1b) link MCP back to clusters to get info on cluster rank etc
    # left join to maintain MCP geometry - aka point geometry of centroid
    # left join to only maintain info on clusters with an MCP
    # rename geometry column, so that geometry of MCP remains as geometry for gpd after merge
    clustered_ranked_centroid.rename(columns={'geometry': 'cluster_geometry'}, inplace=True)
    mcp_ranked = gdf_mcp.merge(clustered_ranked_centroid,  left_on='id', right_on='cluster_id', how='left')
    #print(type(gdf_mcp))
    #print(type(clustered_ranked_centroid))
    #print(type(mcp_ranked))


    # (1c) subset MCPs based on level of significance
    mcp_sig = mcp_ranked.loc[mcp_ranked['rank'] <= siglvl].reset_index(drop=True)

    # tidy up df
    #print(mcp_sig['id'].equals(mcp_sig['cluster_id']), 'expected True')
    if mcp_sig['id'].equals(mcp_sig['cluster_id']):
        mcp_sig.drop(columns=['id'], inplace=True)
    mcp_sig.rename(columns={'centroid_type_x':'MCP_type'}, errors='raise', inplace='True')
    mcp_sig.drop(columns=['centroid_type_y'], inplace=True)

    # (1d) pre-process MCPs (find width and centroid)
    l_mcp_u_info = get_mcp_info_f(mcp_sig)
    #print('l_mcp_u_info: ', l_mcp_u_info.columns[l_mcp_u_info.columns.str.startswith('uid')]) # uid
    #print('got MCP length and centroid')
    #print('')


    # (2) apply cloaking by user
    #print('now cloaking')
    t_cloaked_list = [] # empty list for cloaked trajectories
    t_ptsintersect_list = [] # empty list for cloaked points

    grouped = gdf_traj_nf.groupby('uid')
    
    # 'subset' trajectories by user
    for u, t_u in grouped:
        #print('uid:', u) # uid
        #print('number of points by user ', len(t_u))

        # select mcp for this user
        cloakingarea_u = l_mcp_u_info.loc[l_mcp_u_info['uid'] == u].reset_index(drop=True)
        #print('cloakingarea_u: ', cloakingarea_u.columns[cloakingarea_u.columns.str.startswith('uid')]) # uid
        #UnboundLocalError: cannot access local variable 'points_intersect_u' where it is not associated with a value

        # CLOAKING
        cloaked_t_u, points_intersect_u = get_cloaked_traj(t_u, cloakingarea_u, cloakingdist_m, n_increase, n_iteration)
        #print('cloaked points: ', points_intersect_u.columns[points_intersect_u.columns.str.startswith('uid')]) #'uid_left', 'uid_right'

        # add info on significance level cloaked
        cloaked_t_u['sig_rank_cloaked'] = siglvl
        cloaked_t_u['og_cloaking_range'] = str(cloakingdist_m)
        points_intersect_u['sig_rank_cloaked'] = siglvl

        # appending to list
        t_cloaked_list.append(cloaked_t_u)
        t_ptsintersect_list.append(points_intersect_u)

    cloaked_t_gdf = pd.concat(t_cloaked_list)
    ptscloaked_gdf = pd.concat(t_ptsintersect_list)

    # add information on cloaking method
    cloaked_t_gdf['cloaking_method'] = cloaked_t_gdf['sig_rank_cloaked'].astype(str) + 'sigLoc_' + cloaked_t_gdf['og_cloaking_range'].str.strip()
    # no info on MCP
    ptscloaked_gdf['cloaking_method'] = ptscloaked_gdf['sig_rank_cloaked'].astype(str) + 'sigLoc_' + ptscloaked_gdf['og_input_range'].str.strip() + '_' + ptscloaked_gdf['MCP_type']


    # tidy up uid column
    #print('cloaked points df: ', ptscloaked_gdf.columns[ptscloaked_gdf.columns.str.startswith('uid')]) #'uid_left', 'uid_right'
    #print('uid the same: ', ptscloaked_gdf['uid_left'].equals(ptscloaked_gdf['uid_right']))
    if ptscloaked_gdf['uid_left'].equals(ptscloaked_gdf['uid_right']):
        ptscloaked_gdf.rename(columns={'uid_left':'uid'}, errors='raise', inplace='True')
        ptscloaked_gdf.drop(columns=['uid_right'], inplace=True)
    #print('cloaked points df: ', ptscloaked_gdf.columns[ptscloaked_gdf.columns.str.startswith('uid')]) #'uid'


    return(cloaked_t_gdf, ptscloaked_gdf)


#%% load data - input for cloaking
# noise filtered trajectories
traj_df_nf_a = pd.read_csv('output/UberNear/preprocessing/280824_230524_150524_maike_test_all_noisefiltered_droppedDuplicatesUidLatLngUnix.csv')
traj_gdf_nf_a = gpd.GeoDataFrame(traj_df_nf_a, geometry = gpd.points_from_xy(traj_df_nf_a.lng, traj_df_nf_a.lat), crs='EPSG:4326') 
traj_gdf_nf_a_2193 = traj_gdf_nf_a.to_crs(2193)
traj_gdf_nf_a_2193.crs

del traj_df_nf_a
del traj_gdf_nf_a

# ranked clusteres of stopped
c_dist_stp_r10 = pd.read_csv('output/UberNear/displacement/mcp/c_dist_stp_r10.csv')
c_dist_stp_r10 = gpd.GeoDataFrame(c_dist_stp_r10, geometry = gpd.points_from_xy(c_dist_stp_r10.lng_2193, c_dist_stp_r10.lat_2193), crs='EPSG:2193') 

#%% MCP (90,95, or 99%)
# 95% MCP
mcp95_gdf = gpd.read_file('output/UberNear/displacement/mcp/sfdf_cp_2.gpkg')
mcp95_gdf['centroid_type']='95mcp_centroid'

print(mcp95_gdf.crs)
print(mcp95_gdf.geometry)
# look at number of clusters
print(len(c_dist_stp_r10.drop_duplicates(subset=['cluster_id']))) # 840
print(mcp95_gdf.id.nunique()) # 828, lost some clusters because minimum number of points was not met *i.e.,at least 5 points


#%% cloak full sample 
# range(100, 151), sig 5 ==> 5min run time
# range(200, 301), sig 5 ==> 1 min run time

#%%time
#t_cloaked_t_gdf_c100150_sig5_u500i_i51, t_ptscloaked_gdf_c100150_sig5_u500i_i51 = get_cloaked_traj_final(traj_gdf_nf_a_2193, mcp95_gdf, c_dist_stp_r10, 5, range(100, 151))
##print(t_ptscloaked_gdf_c100150_sig5_u500i_i51.head())
#t_cloaked_t_gdf_c100150_sig5_u500i_i51.head()

#%%
import warnings
warnings.filterwarnings("ignore")
#warnings.filterwarnings("default")


#%% different cloaking ranges applied to varying number of significant locations
#%%time
# freezes after about an hour of running
# might freeze becuase the files created and stored are too large (combined, taking up too much memory for VS code)...

#l_t_cloaked_t_gdf = []
#l_t_ptscloaked_gdf = []
#for r in [range(100, 151), range(200, 301), range(400, 501)]:
    #print('range cloaked', r)
#    for s in [2, 4, 5, 10]:
#        print('number of signicicant locations cloaked', s)
#        t_cloaked_t_gdf, t_ptscloaked_gdf = get_cloaked_traj_final(traj_gdf_nf_a_2193, mcp95_gdf, c_dist_stp_r10, s, r)
#        l_t_cloaked_t_gdf.append(t_cloaked_t_gdf)
#        l_t_ptscloaked_gdf.append(t_ptscloaked_gdf)
#        print(f'cloaked at {r} and significance level up to {s}')

# last print statement should be range(400, 501) and up to 10
# crashed VM while cloaking range (200, 301) at significance 5 - worked on second try
# crashed VS afterwards -> sig level 10, range (200, 301)

#%% broken into smaller chuncks
def get_cloaked_siglevels(traj_gdf, mcp_gdf, clusters_ranked, clk_range, siglevel = [2, 4, 5, 10]):
    
    #empty lists
    l_t_cloaked_t_gdf = []
    l_t_ptscloaked_gdf = []
    
    #cloak trajectories
    for s in siglevel:
        #print('number of signicicant locations cloaked', s)
        t_cloaked_t_gdf, t_ptscloaked_gdf = get_cloaked_traj_final(traj_gdf, mcp_gdf, clusters_ranked, s, clk_range)
        l_t_cloaked_t_gdf.append(t_cloaked_t_gdf)
        l_t_ptscloaked_gdf.append(t_ptscloaked_gdf)
        print(f'cloaked at {clk_range} and significance level up to {s}')
    
    return(l_t_cloaked_t_gdf, l_t_ptscloaked_gdf)
    
    # store as dfs

#%% range 100 to 151m
%%time
# 13 mins
t_cloaked_95mcp_r100150, cloaked_pts_95mcp_r100150 = get_cloaked_siglevels(traj_gdf_nf_a_2193, mcp95_gdf, c_dist_stp_r10, range(100,151))

#%% save output before running next chunck
from typing import Literal

#%% function to write lists of df to csv
# file_name = t_cloaked_95mcp_r200300  - same as df name
# trajOrPoi either cloaked_traj or points_cloaked

def df_l_to_csv(l_df: list, file_name: str, trajOrPoi: Literal['cloaked_traj', 'points_cloaked'], output_path = 'E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/'):
    for i in range(0, len(l_df)):
        sig_level = l_df[i].sig_rank_cloaked.unique()[0]
        l_df[i].to_csv(f'{output_path}{trajOrPoi}/{file_name}_{sig_level}.csv', index=False)
        print(f'saved to csv {trajOrPoi}/{file_name}_{sig_level}.csv')

#%% save cloaked trajectories at r100 to 150m
%%time
df_l_to_csv(t_cloaked_95mcp_r100150, 't_cloaked_95mcp_r100150', 'cloaked_traj')

#%% save cloaked points
%%time
# 1 hours
# points_cloaked/cloaked_pts_95mcp_r100150_2.csv
# points_cloaked/cloaked_pts_95mcp_r100150_4.csv
# points_cloaked/cloaked_pts_95mcp_r100150_5.csv
# points_cloaked/cloaked_pts_95mcp_r100150_10.csv
df_l_to_csv(cloaked_pts_95mcp_r100150, 'cloaked_pts_95mcp_r100150', 'points_cloaked')


#%% 
%%time
# 5 to 6 min
t_cloaked_95mcp_r200300, cloaked_pts_95mcp_r200300 = get_cloaked_siglevels(traj_gdf_nf_a_2193, mcp95_gdf, c_dist_stp_r10, range(200,301))
# save output before running next chunck
#%%
%%time
# 1h 20 min
df_l_to_csv(t_cloaked_95mcp_r200300, 't_cloaked_95mcp_r200300', 'cloaked_traj')
df_l_to_csv(cloaked_pts_95mcp_r200300, 'cloaked_pts_95mcp_r200300', 'points_cloaked')

#%% crashes VS code, not after restarting the kernel and no other cloaked trajectories in memory!
%%time
# 4 min 21s
t_cloaked_95mcp_r400500, cloaked_pts_95mcp_r400500 = get_cloaked_siglevels(traj_gdf_nf_a_2193, mcp95_gdf, c_dist_stp_r10, range(400,501))

#%%
%%time
# 1h 29 minutes
df_l_to_csv(t_cloaked_95mcp_r400500, 't_cloaked_95mcp_r400500', 'cloaked_traj')
df_l_to_csv(cloaked_pts_95mcp_r400500, 'cloaked_pts_95mcp_r400500', 'points_cloaked')




#%%
#############################################
########## repeat cloaking 100 times ########
### only interested in cloaked trajectory ###
#############################################
#%% change function - not interested in cloaked points
def get_cloaked_siglevels_t(traj_gdf, mcp_gdf, clusters_ranked, clk_range, siglevel = [2, 4, 5, 10]):
    
    #empty lists
    l_t_cloaked_t_gdf = []
    l_t_ptscloaked_gdf = []
    
    #cloak trajectories
    for s in siglevel:
        #print('number of signicicant locations cloaked', s)
        t_cloaked_t_gdf, t_ptscloaked_gdf = get_cloaked_traj_final(traj_gdf, mcp_gdf, clusters_ranked, s, clk_range)
        l_t_cloaked_t_gdf.append(t_cloaked_t_gdf)
        l_t_ptscloaked_gdf.append(t_ptscloaked_gdf)
        print(f'cloaked at {clk_range} and significance level up to {s}')
    
    return(l_t_cloaked_t_gdf) #, l_t_ptscloaked_gdf)
    



#%% information needed for metrics - aka information that must be saved after every loop
# only need to save one version of the cloaked trajectory - per parameter configuration

def get_informationloss(clkd_gdf, raw_gdf):
    # difference in number of trajectory points by user before and after cloaking 
    # (1) get number of trajectory points by user, set this to 100%
    n_pts_u_raw = raw_gdf.groupby(['uid']).size().reset_index(name='n_pts_u_raw')

    # (2) get number of trajectory points by user after cloaking
    n_pts_u_clked = clkd_gdf.groupby(['uid', 'cloaking_method', 'repetition']).size().reset_index(name='n_pts_u_a_clkng')

    # (3) calculate information loss: percentage of points lost (1-2)
    # output: df with uid and information loss, plus info on cloaking method 
    # merge the counts
    counts = pd.merge(n_pts_u_clked, n_pts_u_raw, on='uid')
    counts['n_pts_lst'] = counts['n_pts_u_raw'] - counts['n_pts_u_a_clkng']
    counts['percentage_pts_lst'] = (counts['n_pts_lst'] / counts['n_pts_u_raw']) * 100

    # return information loss
    return(counts)


#%% input variables needed:    
# traj_gdf_nf_a_2193, mcp95_gdf, c_dist_stp_r10     
# can delete all other variables to free up memory
# del traj_df_nf_a
# del traj_gdf_nf_a
##################### CLOAKING 100 times ###############################
#%% cloaking range 200 to 300m , all significance level (i.e., up to 2, up to 4, up to 5, up to 10)
%%time

t_cloaked_95mcp_r200300_l = []
t_cloaked_95mcp_r200300_l_il = []

clking_repetition = range(100)
siglevel_l = [2, 4, 5, 10]

for i in clking_repetition:
    print(f'cloaking round {i}')
    t_cloaked_95mcp_r200300 = get_cloaked_siglevels_t(traj_gdf_nf_a_2193, mcp95_gdf, c_dist_stp_r10, range(200,301), siglevel = siglevel_l)
    for i_sig in range(len(siglevel_l)):
        t_cloaked_95mcp_r200300[i_sig]['repetition'] = i
    
    # calculating information loss for each repetition
    print('calculating information loss')
    for i_sig in range(len(siglevel_l)):
        il = get_informationloss(t_cloaked_95mcp_r200300[i_sig], traj_gdf_nf_a_2193)
        t_cloaked_95mcp_r200300_l_il.append(il)
  
    # only keep last cloaking version (or first, or a random?)
    if i == max(clking_repetition):
        print(f'appending {i}th cloaked version to list')
        t_cloaked_95mcp_r200300_l.append(t_cloaked_95mcp_r200300)


#%% save cloaked trajectory to parquet
%%time
# ImportError: Missing optional dependency 'pyarrow.parquet'. pyarrow is required for Parquet support.  "
#import pyarrow as pa
#import pyarrow.parquet as pq
#t_cloaked_95mcp_r200300_l[0][0].to_parquet('E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/after100r/t_cloaked_95mcp_r200300_100repeated.parquet')
t_cloaked_95mcp_r200300_l[0][0].to_csv('E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/after100r/t_cloaked_95mcp_r200300_100repeated.csv', index=False)

### median information loss
#%% get median information loss per user over all repetitions
t_cloaked_95mcp_r200300_l_il_repeated = pd.concat(t_cloaked_95mcp_r200300_l_il)
# get number of repetitions for column names
r = t_cloaked_95mcp_r200300_l_il_repeated.repetition.max()
il_median_by_uid = t_cloaked_95mcp_r200300_l_il_repeated.groupby(['uid', 'cloaking_method'])['info_loss'].median().reset_index()
il_median_by_uid.rename(columns={'info_loss': f'median_infoloss_rep{r}'}, inplace=True)
il_median_by_uid
#%%
#%% fix information loss calculation 
# number of points remaining after cloaking, not cloaked points (aka removed points)
il_median_by_uid.rename(columns={'median_infoloss_rep99':'median_percentage_pts_remaining'}, errors='raise', inplace='True')
il_median_by_uid['median_percentage_pts_remaining'] = il_median_by_uid['median_percentage_pts_remaining']*-1
il_median_by_uid['median_infoloss_rep99'] = 100 - il_median_by_uid['median_percentage_pts_remaining']
il_median_by_uid.head()
#%% save information loss to parquet
#import pyarrow as pa
#import pyarrow.parquet as pq
# ImportError: DLL load failed while importing lib: The specified procedure could not be found.
import fastparquet
il_median_by_uid.to_parquet('E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/after100r/metrics/t_cloaked_95mcp_r200300__median_il_100repeated.parquet', engine='fastparquet')
il_median_by_uid.to_csv('E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/after100r/metrics/t_cloaked_95mcp_r200300__median_il_100repeated.csv', index=False)

#%% split into separate columns based on _
cloaking_info = il_median_by_uid['cloaking_method'].str.split('_', expand=True)
cloaking_info.columns = ['sigLoc', 'og_cloakingRange']
il_median_by_uid = pd.concat([il_median_by_uid, cloaking_info], axis=1)
il_median_by_uid = il_median_by_uid.copy()
il_median_by_uid['sigLoc_int'] = il_median_by_uid['sigLoc'].str.split('sigLoc').str[0].astype(int)
il_median_by_uid.head()

#%% boxplot for information loss
import seaborn as sns
import matplotlib.pyplot as plt
plt.style.use('ggplot')
sns.set(style='whitegrid')
plt.figure(figsize=(8, 6)) 

sns.boxplot(x='og_cloakingRange', y='median_infoloss_rep99', hue= 'sigLoc_int',data=il_median_by_uid)

#plt.gca().invert_yaxis()
#plt.title('Information loss after repeating cloaking 100 times')
plt.xlabel('Cloaking radius (m)')
plt.ylabel('median information loss (%) by user')
plt.legend(title = 'level of significance cloaked', bbox_to_anchor=(1.05, 1.0), loc='upper left')

plt.savefig('E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/after100r/metrics/il_median_by_uid_t_cloaked_95mcp_r200300_repeated100.png', dpi=300, transparent=True)

plt.show()




#%%
### change in radius of gyration
print(type(t_cloaked_95mcp_r200300_l[0][0])) # geopandas





##################################################
##################################################
#%% 
#import gc
#gc.enable()
#%% 
import os
import geopandas as gpd
import shapely
from shapely import Point
import pandas as pd
import math
import random

#%% reading files from
# set wd
os.chdir('D:/DataProcessing/CloakingTrajectories/')

# writing files to
# "E:/DataProcessing/CloakingTrajectories'
#%% radius of gyration for noise filtered trajectories
import skmob
from skmob.measures.individual import radius_of_gyration
#%%
#%% load noise filtered trajectoires - ~ 3min
%%time
# noise filtered trajectories
traj_df_nf_a = pd.read_csv('output/UberNear/preprocessing/280824_230524_150524_maike_test_all_noisefiltered_droppedDuplicatesUidLatLngUnix.csv')
traj_gdf_nf_a = gpd.GeoDataFrame(traj_df_nf_a, geometry = gpd.points_from_xy(traj_df_nf_a.lng, traj_df_nf_a.lat), crs='EPSG:4326') 
traj_gdf_nf_a_2193 = traj_gdf_nf_a.to_crs(2193)
print(traj_gdf_nf_a_2193.crs)

del traj_df_nf_a
del traj_gdf_nf_a
# ~15GB out of 64
#%% remove columns to minimise memory?
%%time
traj_gdf_nf_a_2193_r = traj_gdf_nf_a_2193[['uid', 'lat', 'lng', 'datetime_gmt']].copy()
del traj_gdf_nf_a_2193
# 8GB out of 64GB
#%% get radius of gyration for trajectories before cloaking - 12 seconds
%%time
tdf = skmob.TrajDataFrame(traj_gdf_nf_a_2193_r, latitude='lat', longitude='lng', datetime='datetime_gmt', user_id='uid')
# datetime column --> ValueError: Tz-aware datetime.datetime cannot be converted to datetime64 unless utc=True, at position 5573
del traj_gdf_nf_a_2193_r
# 8 GB
#%% get rog
%%time
rg_df = radius_of_gyration(tdf)
rg_df
# 8GB 
#%%
del tdf
# 7.2GB
#%% prep for merge: rename rog column
rg_df.rename(columns={'radius_of_gyration':'nf_radius_of_gyration'}, errors='raise', inplace='True')
rg_df.head()
#%% write RoG to csv
%%time
import fastparquet
rg_df.to_parquet('E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/after100r/metrics/RoG_280824_230524_150524_maike_test_all_noisefiltered_droppedDuplicatesUidLatLngUnix.parquet', engine='fastparquet')
rg_df.to_csv('E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/after100r/metrics/RoG_280824_230524_150524_maike_test_all_noisefiltered_droppedDuplicatesUidLatLngUnix.csv', index=False)

#%% read a cloaked df to test function - 2 min 32s
%%time
t_cloaked_95mcp_r200300_5 = pd.read_csv('E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/t_cloaked_95mcp_r200300_5.csv')
t_cloaked_95mcp_r200300_5_gdf = gpd.GeoDataFrame(t_cloaked_95mcp_r200300_5, geometry = gpd.points_from_xy(t_cloaked_95mcp_r200300_5.lng, t_cloaked_95mcp_r200300_5.lat), crs='EPSG:4326') 
t_cloaked_95mcp_r200300_5_gdf_2193= t_cloaked_95mcp_r200300_5_gdf.to_crs(2193)
print(t_cloaked_95mcp_r200300_5_gdf_2193.crs)

del t_cloaked_95mcp_r200300_5
del t_cloaked_95mcp_r200300_5_gdf
# 11 to 12GB out of 64GB


#%% read rog of nf traj
rg_df = pd.read_csv('E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/after100r/metrics/RoG_280824_230524_150524_maike_test_all_noisefiltered_droppedDuplicatesUidLatLngUnix.csv')

#%% 
def get_change_in_rog_ckld(clkd_gdf, tnf_rog):
    # (1) calculate rog 
    tdf_c = skmob.TrajDataFrame(clkd_gdf, latitude='lat', longitude='lng', datetime='datetime_gmt', user_id='uid')
    rg_df_c = radius_of_gyration(tdf_c)
    rg_df_c.rename(columns={'radius_of_gyration':'c_radius_of_gyration'}, errors='raise', inplace='True')
    print('calculated RoG')

    # (2) get difference in rog
    # merge rog based on uid
    rg_df = tnf_rog.merge(rg_df_c, on='uid')
    rg_df['dif_RoG_km'] = rg_df['c_radius_of_gyration'] - rg_df['nf_radius_of_gyration']
    print('calculated difference in RoG')
    # get dif in percentage
    rg_df['per_change_RoG'] = (rg_df['dif_RoG_km'] / rg_df['nf_radius_of_gyration']) * 100

    return(rg_df)


#%%
#%% test how much meomory does the cloaked verison require to be stored as tdf
t_cloaked_95mcp_r200300_5_gdf_2193_r = t_cloaked_95mcp_r200300_5_gdf_2193[['uid', 'lat', 'lng', 'datetime_gmt']].copy()
del t_cloaked_95mcp_r200300_5_gdf_2193
# 6.2GB instead of ~ 13GB

#%% get change in rog - 35 sec
%%time
c_rog = get_change_in_rog_ckld(t_cloaked_95mcp_r200300_5_gdf_2193_r, rg_df)
c_rog
# 6.3GB out of 64GB

#%% visualise change in radius of gyration
import seaborn as sns
import matplotlib.pyplot as plt

c_rog['og_cloakingRange'] = 'range(200, 301)'
c_rog['sigLoc_int'] = 5

plt.style.use('ggplot')
sns.set(style='whitegrid')
plt.figure(figsize=(8, 6)) 

sns.boxplot(x='og_cloakingRange', y='per_change_RoG', hue= 'sigLoc_int',data=c_rog)

#plt.gca().invert_yaxis()
#plt.title('Information loss after repeating cloaking 100 times')
plt.xlabel('Cloaking radius (m)')
plt.ylabel('change in Radius of Gyration (%) by user')
plt.legend(title = 'level of significance cloaked', bbox_to_anchor=(1.05, 1.0), loc='upper left')

plt.savefig('E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/after100r/metrics/change_RoG_by_uid_t_cloaked_95mcp_r200300_sig5.png', dpi=300, transparent=True)

plt.show()


#%%


#%%
##### change in trajctory length - by TID



#############################################

# %%
