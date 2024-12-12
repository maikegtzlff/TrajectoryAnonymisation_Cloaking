#%% import libraries
import pandas as pd
import math
import random
import geopandas as gpd
from shapely.geometry import Polygon
from shapely.affinity import translate
from shapely import Point

import c_mcp as mcp
import p_preprocessing as pping
import e_metrics as emet
from importlib import reload
reload(emet)



#%% function to ensure gdf is projected (--> measurments are in meters)
def crs_is_projected(gdf, projected_crs=3395): 
    if gdf.crs.is_geographic:
        #print(f'reprojecting to EPSG:{projected_crs}')
        gdf_projected = gdf.to_crs(epsg=projected_crs )  
        return(gdf_projected)
    else:
        #print(f'input is projected, {gdf.crs}')
        return(gdf)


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

#%% function to get cloaking radius
def get_polygon_width(polygon):
    if polygon.is_empty:
        return 0
    minx, miny, maxx, maxy = polygon.bounds
    return(maxx - minx)

#%% function to generate cloaking geometry
import numpy as np

def get_cloaking_geom(mcp_sigloc_centroid, cloakingdist: range):
    # (a) displace centroid
    mcp_sigloc_centroid['randPoint_MCP'] = mcp_sigloc_centroid.apply(randPoint, axis=1) # axis=1 to apply function row-wise
    mcp_sigloc_centroid = mcp_sigloc_centroid.set_geometry('randPoint_MCP', crs=mcp_sigloc_centroid.crs) # crs same as input

    # (b) add info on cloaking range to df
    mcp_sigloc_centroid['cloaking_range'] = str(cloakingdist)

    # (c) buffer displaced centroid within range
    #mcp_sigloc_centroid['cloaking_geometry'] = mcp_sigloc_centroid['randPoint_MCP'].apply(lambda geom: geom.buffer(random.choice(cloakingdist)))
    # OR if interested in specific cloaking distance applied
    #mcp_sigloc_centroid['rndm_bffr_dist'] = mcp_sigloc_centroid['randPoint_MCP'].apply(lambda geom: random.choice(cloakingdist))
    #mcp_sigloc_centroid['cloaking_geometry'] = mcp_sigloc_centroid.apply(lambda row: row['randPoint_MCP'].buffer(row['rndm_bffr_dist']), axis=1)
    
    # apply is slow, instead use np.random.choice to generate random buffer distances
    random_buffer_distances = np.random.choice(cloakingdist, size=len(mcp_sigloc_centroid))
    # apply  random buffer distance per row 
    mcp_sigloc_centroid['cloaking_geometry'] = mcp_sigloc_centroid['randPoint_MCP'].buffer(random_buffer_distances)
    # set geometry to cloaking_geometry
    mcp_sigloc_centroid = mcp_sigloc_centroid.set_geometry('cloaking_geometry', crs=mcp_sigloc_centroid.crs)
    # remove information on randomly displaced centroid
    mcp_sigloc_centroid = mcp_sigloc_centroid.drop(columns='randPoint_MCP')

    # (d) check whether mcp is covered by cloaking geometry
    mcp_sigloc_centroid['mcp_covered'] = mcp_sigloc_centroid.apply(lambda row: row['mcp_geometry'].within(row['cloaking_geometry']), axis=1)
    

    return mcp_sigloc_centroid

def get_repeat_cloaking_geom(sigloc_buffered, cloaking_dist, n_iteration=100):
    sigloc_buffered_F = sigloc_buffered[sigloc_buffered['mcp_covered']==False]
    sigloc_covered = sigloc_buffered[sigloc_buffered['mcp_covered']==True]

    i_loop = 0
    covered_arefresh = []

    while i_loop <= n_iteration and not sigloc_buffered_F['mcp_covered'].all():
        # The loop will terminate when either i_loop reaches 100 or all values in 'mcp_covered' are True
        i_loop = i_loop + 1
        #print(f'            iteration: {i_loop}')
        # (1a) generate random cloaking area
        # set geometry to MCP centroid
        sigloc_buffered_F.set_geometry('mcp_centroid_geometry', inplace=True)
        # generate cloaking area again
        sigloc_buffered_F = get_cloaking_geom(sigloc_buffered_F, cloaking_dist)
        # store and remove MCPs that are covered
        sigloc_buffered_r = sigloc_buffered_F[sigloc_buffered_F['mcp_covered'] == True]
        sigloc_buffered_r['mcp_covered_loop'] = i_loop
        covered_arefresh.append(sigloc_buffered_r)
        #print(f'number of MCPs covered in {i_loop}th try:', len(sigloc_buffered_r))
        sigloc_buffered_F = sigloc_buffered_F[sigloc_buffered_F['mcp_covered'] != True]
        #print(f'number of MCPs not covered after {i_loop}th iteration: {len(sigloc_buffered_F)}')

    # add MCPs covered by cloaking area after repeated generation of random cloaking area to df 
    covered_arefresh_df = pd.concat(covered_arefresh)
    sigloc_covered = pd.concat([sigloc_covered, covered_arefresh_df])

    return sigloc_covered, sigloc_buffered_F

#%% increase cloaking distance for remaining MCPs

def get_increased_cloaking_geom(mcp_sigloc_centroid, cloaking_dist, n_iteration=100, dist_increase= 51, max_cloaking_dist = 5000):
    sigloc_buffered = get_cloaking_geom(mcp_sigloc_centroid, cloaking_dist)

    
    sigloc_buffered['og_cloaking_range'] = str(cloaking_dist)
    
    # repeat generation of cloaking geometry until MCP is covered
    sigloc_covered, sigloc_buffered_F = get_repeat_cloaking_geom(sigloc_buffered, cloaking_dist, n_iteration= n_iteration)


    # repeat cloaking with increased cloaking range
    covered_arefresh = []
    max_dist = max(cloaking_dist)

    while max_dist <= max_cloaking_dist and not sigloc_buffered_F['mcp_covered'].all():
        # increase cloaking distance
        min_dist = max(cloaking_dist)
        max_dist = max(cloaking_dist) + dist_increase

        cloaking_dist = range(min_dist, max_dist)
        #print(f'increased cloaking distance: {str(cloaking_dist)}')

        # repeat cloaking geometry generation until MCP is fully covered
        sigloc_covered_increased, sigloc_buffered_F = get_repeat_cloaking_geom(sigloc_buffered_F, cloaking_dist, n_iteration=n_iteration)
        sigloc_covered_increased['increased_cloaking_range'] = str(cloaking_dist)
        covered_arefresh.append(sigloc_covered_increased)

    sigloc_covered_increased = pd.concat(covered_arefresh)
    sigloc_covered = pd.concat([sigloc_covered, sigloc_covered_increased])

    if not sigloc_buffered_F.empty:
        raise ValueError('must increase maximum cloaking distance to cover MCP fully')


    return sigloc_covered





#%% function to cloak trajectory points
def get_cloaked_traj(t_gdf, sigloc_gdf, siglevel: int, mcp_level: int, cloakingdist: range, expected_crs = 3395, n_iteration = 500, m_increase=51, cluster_id = 'cluster_id', uid='uid'):
    
    # check crs is projected for all input gdf
    t_gdf = crs_is_projected(t_gdf, projected_crs=expected_crs)
    sigloc_gdf = crs_is_projected(sigloc_gdf, projected_crs=expected_crs)

    # cloaking: process trajectories by user
    grouped_users = t_gdf.groupby(uid)
    cloaked_traj_l_u = []
    n_users = t_gdf.uid.nunique()
    n = 0

    for uid, user in grouped_users:
        n = n + 1
        print(f'processing user {uid}, {n}/{n_users}')

        # (a) get cloaking geometries
        # subset sig loc by user
        sigloc_gdf_u = sigloc_gdf[sigloc_gdf['uid']==uid]
        # subset sig loc by significance level
        sigloc_gdf_u_siglvl = sigloc_gdf_u[sigloc_gdf_u['rank'] <= siglevel]
        cloaking_geom = get_cloaking_geom_mcp(sigloc_gdf_u_siglvl, mcp_level, cloakingdist, expected_crs, n_iteration, m_increase, cluster_id)
        
        # (b) cloaking: delete trajectory point within cloaking areas
        # identify points to remove from trajectory
        points_intersect = gpd.sjoin(user, cloaking_geom, predicate='intersects') 
        # removing points from trajectory
        cloaked_t = user[~user.point_id.isin(points_intersect.point_id.unique())]
        # add info on cloaking distance and sig level
        cloaked_t['mcp_per'] = mcp_level
        cloaked_t['og_cloaking_range'] = str(cloakingdist)
        cloaked_t['siglvl'] = siglevel
        cloaked_t['cloaking_parameters'] = (cloaked_t['og_cloaking_range'].str.replace(' ', '') + '_sigloc' + cloaked_t['siglvl'].astype(str) + '_' + cloaked_t['mcp_per'].astype(str) + 'MCP')

        

        # (c) calculate some metrics after cloaking
        # (c1) information loss based on gdf with sensitive pois removed
        cloaked_t['il_per_u']= round((abs(len(user) -  len(cloaked_t)) / len(user)) * 100, 2)
        cloaked_t['il_per_u_raw'] = round((abs(user.n_pts_raw.unique()[0] - len(cloaked_t)) / user.n_pts_raw.unique()[0])*100, 2)

        
        # (c2) trajectory length - movingpandas
        cloaked_t_length = pping.get_traj_descstats(cloaked_t, mcp_level, expected_crs)
        # get difference in trajectory length in percent
        #cloaked_t_length['diff_t_l_per'] = round(((cloaked_t_length['t_l_m'] - cloaked_t_length['t_l_m_raw']) / cloaked_t_length['t_l_m_raw']) * 100 , 2)
        # get difference in distance travelled by user
        cloaked_t_length['decrease_dist_u_per'] = (round(((cloaked_t_length['u_dist_km'] - cloaked_t_length['u_dist_km_raw']) / cloaked_t_length['u_dist_km_raw']) * 100 , 2))*-1
        #cloaked_t_length['decrease_dist_u_per_apoirmvd'] = (round(((cloaked_t_length['u_dist_km'] - cloaked_t_length['u_dist_km_poi_rmvd']) / cloaked_t_length['u_dist_km_poi_rmvd']) * 100 , 2))*-1
        
        # (c3) change in users MCP
        cloaked_t_length['change_u_mcp_raw'] = (round(((cloaked_t_length['u_mcp_area_km2'] - cloaked_t_length['u_mcp_area_km2_raw']) / cloaked_t_length['rog_km_raw']) * 100 , 2))
        #cloaked_t_length['change_u_mcp_apoirmvd'] = (round(((cloaked_t_length['u_mcp_area_km2'] - cloaked_t_length['u_mcp_area_km2_poi_rmvd']) / cloaked_t_length['u_mcp_area_km2_poi_rmvd']) * 100 , 2))
    
        # (c4) radius of gyration - scikit mobility
        # get rog
        cloaked_t_length_rog = pping.get_rog(cloaked_t_length)
        # get change in rog
        cloaked_t_length_rog['change_rog_raw'] = (round(((cloaked_t_length_rog['rog_km'] - cloaked_t_length_rog['rog_km_raw']) / cloaked_t_length_rog['rog_km_raw']) * 100 , 2))
        #cloaked_t_length_rog['change_rog_apoirmvd'] = (round(((cloaked_t_length_rog['rog_km'] - cloaked_t_length_rog['rog_km_poi_removed']) / cloaked_t_length_rog['rog_km_poi_removed']) * 100 , 2))

        # (c5 & 6 ) JSD duration and LocNum
        # cloaked_t_length_rog - cloaked trajectory
        # add cloaking information: cloaked_t_length_rog['cloaking_parameters']
        dur_jsd, LocNum_jsd, irank_sametop10_jsd, irank_newtop10_jsd = emet.get_metric_jsd(cloaked_t_length_rog, sigloc_gdf_u) # sigloc_gdf_u because we are interested in duration at all locations, not just significant ones
        cloaked_t_length_rog['jsd_duration'] = dur_jsd
        cloaked_t_length_rog['jsd_LocNum'] = LocNum_jsd
        cloaked_t_length_rog['jsd_irank_sametop10'] = irank_sametop10_jsd
        cloaked_t_length_rog['jsd_irank_newtop10'] = irank_newtop10_jsd


        cloaked_traj_l_u.append(cloaked_t_length_rog)

    
    cloaked_traj = pd.concat(cloaked_traj_l_u)
    return(cloaked_traj)

#%% function to repeat cloaking

def get_repeated_cloaked_traj(n: int, t_gdf, sigloc_gdf, siglevel_list: list, mcp_level: int, cloakingdist: range, expected_crs = 3395, n_iteration = 500, m_increase = 51, cluster_id = 'cluster_id', uid = 'uid'):
    n = n
    t_cloaked_rpt_l_il = []
    t_cloaked_rpt_l_il_raw = []
    t_cloaked_rpt_l_chngL_raw = []
    #t_cloaked_rpt_l_chngL_poirmvd = []
    t_cloaked_rpt_l_chngMCP_raw = []
    #t_cloaked_rpt_l_chngMCP_poirmvd = []
    t_cloaked_rpt_l_chngRoG_raw = []
    #t_cloaked_rpt_l_chngRoG_poirmvd = []
    t_cloaked_rpt_l_JSD_duration = []
    t_cloaked_rpt_l_JSD_LocNum = []
    t_cloaked_rpt_l_JSD_irank_sametop10 = []
    t_cloaked_rpt_l_JSD_irank_newtop10 = []


   

    for i in range(n):
        print(f'iteration {i}')

        cloaked_t_siglvl_l = []
        for siglvl in siglevel_list:
            cloaked_t = get_cloaked_traj(t_gdf, sigloc_gdf, siglvl, mcp_level, cloakingdist, expected_crs = expected_crs, n_iteration = n_iteration, m_increase = m_increase, cluster_id = cluster_id, uid= uid)
            cloaked_t_siglvl_l.append(cloaked_t)
        cloaked_t_siglvl_gdf = pd.concat(cloaked_t_siglvl_l) # cloaked trajectories, by sig level and range - only keep the last cloaking version
        

        # get metrics (1) - information loss
        il_raw = cloaked_t_siglvl_gdf.groupby(['uid', 'siglvl', 'og_cloaking_range'])['il_per_u_raw'].unique().reset_index()
        il_raw['il_per_u_raw'] = il_raw['il_per_u_raw'].astype(float)
        il_raw['iteration'] = i
        t_cloaked_rpt_l_il_raw.append(il_raw)

        il = cloaked_t_siglvl_gdf.groupby(['uid', 'siglvl', 'og_cloaking_range'])['il_per_u'].unique().reset_index()
        il['il_per_u'] = il['il_per_u'].astype(float)
        il['iteration'] = i
        t_cloaked_rpt_l_il.append(il)
        

        # get metrics (2) - change in trajectory length
        #chngL = cloaked_t_siglvl_gdf.groupby(['tid', 'siglvl', 'og_cloaking_range'])['diff_t_l_per'].unique().reset_index()
        #chngL['diff_t_l_per'] = chngL['diff_t_l_per'].astype(float)
        chngL = cloaked_t_siglvl_gdf.groupby(['uid', 'siglvl', 'og_cloaking_range'])['decrease_dist_u_per'].unique().reset_index()
        chngL['decrease_dist_u_per'] = chngL['decrease_dist_u_per'].astype(float)
        chngL['iteration'] = i
        t_cloaked_rpt_l_chngL_raw.append(chngL)

        #chngL_poirmvd = cloaked_t_siglvl_gdf.groupby(['uid', 'siglvl', 'og_cloaking_range'])['decrease_dist_u_per_apoirmvd'].unique().reset_index()
        #chngL_poirmvd['decrease_dist_u_per_apoirmvd'] = chngL_poirmvd['decrease_dist_u_per_apoirmvd'].astype(float)
        #chngL_poirmvd['iteration'] = i
        #t_cloaked_rpt_l_chngL_poirmvd.append(chngL_poirmvd)

        # get metrics (3) - change in users MCP
        chngMCP_raw = cloaked_t_siglvl_gdf.groupby(['uid', 'siglvl', 'og_cloaking_range'])['change_u_mcp_raw'].unique().reset_index()
        chngMCP_raw['change_u_mcp_raw'] = chngMCP_raw['change_u_mcp_raw'].astype(float)
        chngMCP_raw['iteration'] = i
        t_cloaked_rpt_l_chngMCP_raw.append(chngMCP_raw)
        
        #chngMCP_poirmvd = cloaked_t_siglvl_gdf.groupby(['uid', 'siglvl', 'og_cloaking_range'])['change_u_mcp_raw'].unique().reset_index()
        #chngMCP_poirmvd['change_u_mcp_raw'] = chngMCP_poirmvd['change_u_mcp_raw'].astype(float)
        #chngMCP_poirmvd['iteration'] = i
        #t_cloaked_rpt_l_chngMCP_poirmvd.append(chngMCP_poirmvd)


        # get metrics (4) - change in RoG
        chngRoG_raw = cloaked_t_siglvl_gdf.groupby(['uid', 'siglvl', 'og_cloaking_range'])['change_rog_raw'].unique().reset_index()
        chngRoG_raw['change_rog_raw'] = chngRoG_raw['change_rog_raw'].astype(float)
        chngRoG_raw['iteration']=i
        t_cloaked_rpt_l_chngRoG_raw.append(chngRoG_raw)
        
        #chngRoG_poirmvd = cloaked_t_siglvl_gdf.groupby(['uid', 'siglvl', 'og_cloaking_range'])['change_rog_apoirmvd'].unique().reset_index()
        #chngRoG_poirmvd['change_rog_apoirmvd'] = chngRoG_poirmvd['change_rog_apoirmvd'].astype(float)
        #chngRoG_poirmvd['iteration'] = i
        #t_cloaked_rpt_l_chngRoG_poirmvd.append(chngRoG_poirmvd)

        # get metric (5) - jsd of duration
        JSD_duration = cloaked_t_siglvl_gdf.groupby(['uid', 'siglvl', 'og_cloaking_range'])['jsd_duration'].unique().reset_index()
        JSD_duration['jsd_duration'] = JSD_duration['jsd_duration'].astype(float)
        JSD_duration['iteration'] = i
        t_cloaked_rpt_l_JSD_duration.append(JSD_duration)

        # get metric (6) - jsd of LocNum
        JSD_LocNum = cloaked_t_siglvl_gdf.groupby(['uid', 'siglvl', 'og_cloaking_range'])['jsd_LocNum'].unique().reset_index()
        JSD_LocNum['jsd_LocNum'] = JSD_LocNum['jsd_LocNum'].astype(float)
        JSD_LocNum['iteration'] = i
        t_cloaked_rpt_l_JSD_LocNum.append(JSD_LocNum)

        # get metrid (7) - jsd of irank
        JSD_irank_sametop10 = cloaked_t_siglvl_gdf.groupby(['uid', 'siglvl', 'og_cloaking_range'])['jsd_irank_sametop10'].unique().reset_index()
        JSD_irank_sametop10['jsd_irank_sametop10'] = JSD_irank_sametop10['jsd_irank_sametop10'].astype(float)
        JSD_irank_sametop10['iteration'] = i
        t_cloaked_rpt_l_JSD_irank_sametop10.append(JSD_irank_sametop10)

        JSD_irank_newtop10 = cloaked_t_siglvl_gdf.groupby(['uid', 'siglvl', 'og_cloaking_range'])['jsd_irank_newtop10'].unique().reset_index()
        JSD_irank_newtop10['jsd_irank_newtop10'] = JSD_irank_newtop10['jsd_irank_newtop10'].astype(float)
        JSD_irank_newtop10['iteration'] = i
        t_cloaked_rpt_l_JSD_irank_newtop10.append(JSD_irank_newtop10)


    t_cloaked_rpt_il_df = pd.concat(t_cloaked_rpt_l_il, ignore_index=True) # information loss for each sig level and range and iteration
    t_cloaked_rpt_il_raw_df = pd.concat(t_cloaked_rpt_l_il_raw, ignore_index=True)
    t_cloaked_rpt_chngL_raw_df = pd.concat(t_cloaked_rpt_l_chngL_raw, ignore_index=True)
    #t_cloaked_rpt_chngL_poirmvd_df = pd.concat(t_cloaked_rpt_l_chngL_poirmvd, ignore_index=True)  
    t_cloaked_rpt_chngMCP_raw_df = pd.concat(t_cloaked_rpt_l_chngMCP_raw, ignore_index=True)
    #t_cloaked_rpt_chngMCP_poirmvd_df = pd.concat(t_cloaked_rpt_l_chngMCP_poirmvd, ignore_index=True)
    t_cloaked_rpt_chngRoG_raw_df = pd.concat(t_cloaked_rpt_l_chngRoG_raw, ignore_index=True)
    #t_cloaked_rpt_chngRoG_poirmvd_df = pd.concat(t_cloaked_rpt_l_chngRoG_poirmvd, ignore_index=True)
    t_cloaked_rpt_JSD_duration_df = pd.concat(t_cloaked_rpt_l_JSD_duration, ignore_index=True)
    t_cloaked_rpt_JSD_LocNum_df = pd.concat(t_cloaked_rpt_l_JSD_LocNum, ignore_index=True)
    t_cloaked_rpt_JSD_irank_sametop10_df = pd.concat(t_cloaked_rpt_l_JSD_irank_sametop10, ignore_index=True)
    t_cloaked_rpt_JSD_irank_newtop10_df = pd.concat(t_cloaked_rpt_l_JSD_irank_newtop10, ignore_index=True)

    # get median, min, max, std information loss

    return(cloaked_t_siglvl_gdf, t_cloaked_rpt_il_raw_df, t_cloaked_rpt_il_df, t_cloaked_rpt_chngL_raw_df, t_cloaked_rpt_chngMCP_raw_df, t_cloaked_rpt_chngRoG_raw_df,  t_cloaked_rpt_JSD_duration_df, t_cloaked_rpt_JSD_LocNum_df, t_cloaked_rpt_JSD_irank_sametop10_df, t_cloaked_rpt_JSD_irank_newtop10_df) #t_cloaked_rpt_chngL_poirmvd_df, t_cloaked_rpt_chngMCP_poirmvd_df, t_cloaked_rpt_chngRoG_poirmvd_df)

#%% final function for cloaking at different cloaking distances
def cloaking_traj(n: int, t_gdf, sigloc_gdf, siglevel_list: list, mcp_level: int, cloakingdist_list: list, expected_crs = 3395, n_iteration = 500, m_increase = 51, cluster_id = 'cluster_id', uid = 'uid'):
    cloaked_t_l = []
    cloaked_t_rpt_il_raw_stats_l = []
    cloaked_t_rpt_il_stats_l = []
    cloaked_t_rpt_chngL_raw_stats_l = []
    #cloaked_t_rpt_l_chngL_poirmvd_stats_l = []
    cloaked_t_rpt_l_chngMCP_raw_stats_l = []
    #cloaked_t_rpt_l_chngMCP_poirmvd_stats_l = []
    cloaked_t_rpt_l_chngRoG_raw_stats_l = []
    #cloaked_t_rpt_l_chngRoG_poirmvd_stats_l = []
    cloaked_t_rpt_JSD_duration_stats_l = []
    cloaked_t_rpt_JSD_LocNum_stats_l = []
    cloaked_t_rpt_JSD_irank_sametop10_stats_l = []
    cloaked_t_rpt_JSD_irank_newtop10_stats_l = []


    for cdist in cloakingdist_list:
        print(cdist)
        cloaked_t, t_cloaked_rpt_il_raw_stats, t_cloaked_rpt_il_stats, t_cloaked_rpt_chngL_raw_stats, t_cloaked_rpt_chngMCP_raw_stats, t_cloaked_rpt_chngRoG_raw_stats, t_cloaked_rpt_JSD_duration_stats, t_cloaked_rpt_JSD_LocNum_stats, t_cloaked_rpt_JSD_irank_sametop10_stats, t_cloaked_rpt_JSD_irank_newtop10_stats = get_repeated_cloaked_traj(n, t_gdf, sigloc_gdf, siglevel_list, mcp_level, cdist, expected_crs = expected_crs, n_iteration = n_iteration, m_increase = m_increase, cluster_id = cluster_id, uid = uid)
        # t_cloaked_rpt_chngL_poirmvd_stats, t_cloaked_rpt_chngMCP_poirmvd_stats, t_cloaked_rpt_chngRoG_poirmvd_stats

        cloaked_t_l.append(cloaked_t)
        cloaked_t_rpt_il_raw_stats_l.append(t_cloaked_rpt_il_raw_stats)
        cloaked_t_rpt_il_stats_l.append(t_cloaked_rpt_il_stats)
        cloaked_t_rpt_chngL_raw_stats_l.append(t_cloaked_rpt_chngL_raw_stats)
        #cloaked_t_rpt_l_chngL_poirmvd_stats_l.append(t_cloaked_rpt_chngL_poirmvd_stats)
        cloaked_t_rpt_l_chngMCP_raw_stats_l.append(t_cloaked_rpt_chngMCP_raw_stats)
        #cloaked_t_rpt_l_chngMCP_poirmvd_stats_l.append(t_cloaked_rpt_chngMCP_poirmvd_stats)
        cloaked_t_rpt_l_chngRoG_raw_stats_l.append(t_cloaked_rpt_chngRoG_raw_stats)
        #cloaked_t_rpt_l_chngRoG_poirmvd_stats_l.append(t_cloaked_rpt_chngRoG_poirmvd_stats)
        cloaked_t_rpt_JSD_duration_stats_l.append(t_cloaked_rpt_JSD_duration_stats)
        cloaked_t_rpt_JSD_LocNum_stats_l.append(t_cloaked_rpt_JSD_LocNum_stats)
        cloaked_t_rpt_JSD_irank_sametop10_stats_l.append(t_cloaked_rpt_JSD_irank_sametop10_stats)
        cloaked_t_rpt_JSD_irank_newtop10_stats_l.append(t_cloaked_rpt_JSD_irank_newtop10_stats)


    cloaked_t_final = pd.concat(cloaked_t_l)
    cloaked_t_rpt_il_raw_stats_final = pd.concat(cloaked_t_rpt_il_raw_stats_l)
    cloaked_t_rpt_il_stats_final = pd.concat(cloaked_t_rpt_il_stats_l)
    cloaked_t_rpt_chngL_raw_stats_final = pd.concat(cloaked_t_rpt_chngL_raw_stats_l)
    #cloaked_t_rpt_l_chngL_poirmvd_stats_final = pd.concat(cloaked_t_rpt_l_chngL_poirmvd_stats_l)
    cloaked_t_rpt_l_chngMCP_raw_stats_final = pd.concat(cloaked_t_rpt_l_chngMCP_raw_stats_l)
    #cloaked_t_rpt_l_chngMCP_poirmvd_stats_final = pd.concat(cloaked_t_rpt_l_chngMCP_poirmvd_stats_l)
    cloaked_t_rpt_l_chngRoG_raw_stats_final = pd.concat(cloaked_t_rpt_l_chngRoG_raw_stats_l)
    #cloaked_t_rpt_l_chngRoG_poirmvd_stats_final = pd.concat(cloaked_t_rpt_l_chngRoG_poirmvd_stats_l)
    cloaked_t_rpt_JSD_duration_stats_final = pd.concat(cloaked_t_rpt_JSD_duration_stats_l)
    cloaked_t_rpt_JSD_LocNum_stats_final = pd.concat(cloaked_t_rpt_JSD_LocNum_stats_l)
    cloaked_t_rpt_JSD_irank_sametop10_stats_final = pd.concat(cloaked_t_rpt_JSD_irank_sametop10_stats_l)
    cloaked_t_rpt_JSD_irank_newtop10_stats_final = pd.concat(cloaked_t_rpt_JSD_irank_newtop10_stats_l)


    # cloaked_t_rpt_l_chngL_poirmvd_stats_final, cloaked_t_rpt_l_chngMCP_poirmvd_stats_final, cloaked_t_rpt_l_chngRoG_poirmvd_stats_final
    return cloaked_t_final, cloaked_t_rpt_il_raw_stats_final, cloaked_t_rpt_il_stats_final, cloaked_t_rpt_chngL_raw_stats_final, cloaked_t_rpt_l_chngMCP_raw_stats_final, cloaked_t_rpt_l_chngRoG_raw_stats_final, cloaked_t_rpt_JSD_duration_stats_final, cloaked_t_rpt_JSD_LocNum_stats_final, cloaked_t_rpt_JSD_irank_sametop10_stats_final, cloaked_t_rpt_JSD_irank_newtop10_stats_final


#%% function for boxplot or violin chart
import seaborn as sns
from matplotlib import pyplot as plt
import matplotlib.patheffects as path_effects

plt.style.use('ggplot') 

def get_metrics_chart(charttype, df, og_df, metric, metrictitle, nit=100, add_median=False, cloakingmethod='og_cloaking_range', palette = 'viridis'):
    # chart type: boxplot or violinplot
    # metric diff_t_l_per for difference in length or il_per_u for information loss
    plt.figure(figsize=(10, 6))
    if charttype == 'boxplot':
        ax = sns.boxplot(
            x=cloakingmethod, 
            y=metric, 
            hue='siglvl', 
            data=df,
            palette=palette)

        if add_median == True:
            # annotate boxplot with median values
            medians = df.groupby([cloakingmethod, 'siglvl'])[metric].median()
            # get the center of the boxes
            og_cloaking_ranges = df[cloakingmethod].unique()
            xticks = ax.get_xticks()
            # labeling
            for i, (og_cloaking_range, siglvl) in enumerate(df.groupby(['og_cloaking_range', 'siglvl']).groups):
                
                median_value = medians.loc[og_cloaking_range, siglvl]
                
                # only annotate if median value is !0
                if median_value == 0:
                    continue

                # get offset based on siglvl
                if siglvl == 4:
                    hue_offset = -0.07
                elif siglvl == 5:
                    hue_offset = 0.14
                elif siglvl == 10:
                    hue_offset = 0.34
                else:
                    hue_offset = -0.3

                # get x-position for matching cloaking method
                x_pos = xticks[list(og_cloaking_ranges).index(og_cloaking_range)] + hue_offset
                
                # increase vertical offset from median
                vertical_offset = 1

                # add label
                text = ax.text(x_pos, median_value + vertical_offset, f'{median_value:.2f}', 
                    horizontalalignment='center', verticalalignment='bottom',
                    size=12, color='black', weight='semibold', rotation=90)
                # add buffer to label
                text.set_path_effects([path_effects.withStroke(linewidth=3, foreground='white')])

    if charttype == 'violinplot':
        sns.violinplot(
            x=cloakingmethod, 
            y=metric, 
            hue='siglvl', 
            data=df,
            palette=palette)

    plt.legend(title='Level of significance cloaked', title_fontsize='13', fontsize='11')
    plt.title(f'{metrictitle} after cloaking\n (1 user, {og_df.tid.nunique()} trajectories before cloaking, 2 sec median sampling rate, {nit} iterations, 95% MCP)')
    plt.xlabel('cloaking radius (m)')
    plt.ylabel(f'{metrictitle} (%) by user')
    plt.show()

    print(df.groupby([cloakingmethod, 'siglvl'])[metric].median())

