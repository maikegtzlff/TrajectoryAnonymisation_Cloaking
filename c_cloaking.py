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
    theta = math.degrees(random.random() * 2 * math.pi)
    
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
def get_cloaking_geom(mcp_sigloc_centroid, cloakingdist: range):
    # (a) displace centroid
    mcp_sigloc_centroid['randPoint_MCP'] = mcp_sigloc_centroid.apply(randPoint, axis=1) # axis=1 to apply function row-wise
    mcp_cntrid_rndm = mcp_sigloc_centroid.set_geometry('randPoint_MCP', crs=mcp_sigloc_centroid.crs) # crs same as input
    
    # (b) buffer displaced centroid within range
    mcp_cntrid_rndm['cloaking_geometry'] = mcp_cntrid_rndm['randPoint_MCP'].apply(lambda geom: geom.buffer(random.choice(cloakingdist)))
    mcp_cntrid_rndm_buffered = mcp_cntrid_rndm.set_geometry('cloaking_geometry', crs=mcp_cntrid_rndm.crs)

    return mcp_cntrid_rndm_buffered

#%% function to check whether cloaking area fully coveres MCP
def check_mcp_fullycloaked(row):
    mcp_geom = row['mcp_geometry']
    cloaking_geom = row['cloaking_geometry']
    contains = cloaking_geom.contains(mcp_geom)
    return pd.Series({'mcp_covered': contains})

#%% function to repeat cloaking up to 500 times or until MCP is covered
def get_repeat_cloaking_geom(gdf_cloakingarea_refresh, cloakingdist, n_iteration):
    #print('         not all MCPs covered by random cloaking area, re-try up to 500 times')
    # genereate cloaking area until MCP is covered
    i_loop = 0
    covered_arefresh = []

    while i_loop <= n_iteration and not gdf_cloakingarea_refresh['mcp_covered'].all():
        # The loop will terminate when either i_loop reaches 500 or all values in 'mcp_covered' are True
        i_loop = i_loop + 1
        #print(f'            iteration: {i_loop}')
        # (1a) generate random cloaking area
        # set geometry to MCP centroid
        gdf_cloakingarea_refresh.set_geometry('mcp_centroid_geometry', inplace=True)
        # generate cloaking area again
        gdf_cloakingarea_refresh = get_cloaking_geom(gdf_cloakingarea_refresh, cloakingdist)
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
            #print(f'stopped while loop after {i_loop}th iteration')

        # add MCPs covered in while loop to df
        covered_arefresh_df = pd.concat(covered_arefresh, ignore_index=True)

        return covered_arefresh_df, gdf_cloakingarea_refresh

#%% function to increase cloaking distance by 50m
def get_increased_cloakingdist(gdf_cloakingarea_refresh, m_increase, og_cloakingdist_m, n_iteration):
    #print(f'must increase buffer distance to cover MCP, increasing by {m_increase}m')
    # keep increasing until all MCP are covered
    # while - must be covered at some point, right?
    mcp_covered = []

    while not gdf_cloakingarea_refresh['mcp_covered'].all():
        # increase the maximum input range to the new minimum, add n_increase (i.e., 50m) as the new maximum
        min_cloakingdist =  max(og_cloakingdist_m) 
        max_cloakingdist =  min_cloakingdist + m_increase
        cloakingdist_m = range(min_cloakingdist, max_cloakingdist)
        #print(f'range of increased cloaking distance {cloakingdist_m}')

        # repeat up to 500 times before adding 50m again
        covered_arefresh_df, gdf_cloakingarea_refresh = get_repeat_cloaking_geom(gdf_cloakingarea_refresh, cloakingdist_m, n_iteration)
        covered_arefresh_df['mcp_covered_witin_input_range'] = False
        mcp_covered.append(covered_arefresh_df)
        
    mcp_covered_increased = pd.concat(mcp_covered, ignore_index=True)
    return mcp_covered_increased
 

#%% function to generate random cloaking geometries
def get_cloaking_geom_mcp(sigloc_gdf, mcp_level, cloakingdist, expected_crs = 3395, n_iteration = 500, m_increase=51, cluster_id = 'cluster_id'):

    # process data by cluster
    grouped_clusters = sigloc_gdf.groupby(cluster_id)
    cloaking_geom_l = []
    n_sigloc = sigloc_gdf.cluster_id.nunique()
    n = 0

    for cluster_id, cluster in grouped_clusters:
        n = n + 1
        #print(f'processing significant location {cluster_id}, {n}/{n_sigloc}')

        # (1) get cloaking geometry
        # (1a) get polygon representing the significant location/cluster
        mcp_sigloc_poly = mcp.get_mcp(cluster, mcp_level) # returns MCP geometry, cluster_id and rank, mcp_level and mcp area
        # (1b) get cloaking geometry
        # get centroid and width of mcp
        mcp_sigloc_centroid_gdf = mcp.get_mcp_info(mcp_sigloc_poly) # returns centroid geometry of MCP, as well as info on longest line
        
        # randomly displace and buffer centroid to get cloaking geometry
        cloaking_geom = get_cloaking_geom(mcp_sigloc_centroid_gdf, cloakingdist)
        # ensure cloaking_geom covers MCP fully
        cloaking_geom['mcp_covered'] = cloaking_geom.apply(check_mcp_fullycloaked, axis=1)
        # store geometries that contain mcp
        gdf_cloakingarea_covered = cloaking_geom[cloaking_geom['mcp_covered'] == True]
        # for some users/trajectories, the first random cloaking area might cover all MCPs
        # for others, cloaking areas have to be generated again
        gdf_cloakingarea_covered['mcp_covered_loop'] = 0
        gdf_cloakingarea_refresh = cloaking_geom[cloaking_geom['mcp_covered'] != True]
        
        if not gdf_cloakingarea_refresh.empty:
            # repeat cloaking geometry generation up to 500 times
            covered_arefresh_df, gdf_cloakingarea_nocoverage = get_repeat_cloaking_geom(gdf_cloakingarea_refresh, cloakingdist, n_iteration)
            # add cloaking geometry to df
            gdf_cloakingarea_covered_final = pd.concat([gdf_cloakingarea_covered, covered_arefresh_df], ignore_index=True)
            gdf_cloakingarea_covered_final['mcp_covered_witin_input_range'] = True

            # repeated cloaking area generation 500 times, what if buffer still does not cover MCP?
            # inrecase buffer distance by 50m
            if not gdf_cloakingarea_nocoverage.empty:
                 gdf_cloakingarea_covered_increase = get_increased_cloakingdist(gdf_cloakingarea_nocoverage, m_increase, cloakingdist, n_iteration)
                 gdf_cloakingarea_covered_final = pd.concat([gdf_cloakingarea_covered_final, gdf_cloakingarea_covered_increase], ignore_index=True)

        # no need to repeat cloaking area generation?
        else:
            gdf_cloakingarea_covered_final = gdf_cloakingarea_covered.copy()
            gdf_cloakingarea_covered_final['mcp_covered_witin_input_range'] = True
      
        # add info on cloaking distance to df
        gdf_cloakingarea_covered_final['og_cloaking_range'] = str(cloakingdist)
        gdf_cloakingarea_covered_final['cloaking_distance_m'] = (gdf_cloakingarea_covered_final['cloaking_geometry'].apply(get_polygon_width))/2
   
        cloaking_geom_l.append(gdf_cloakingarea_covered_final)
    
    cloaking_geom_covered =pd.concat(cloaking_geom_l)
    return cloaking_geom_covered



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

