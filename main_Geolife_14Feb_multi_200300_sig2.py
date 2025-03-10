#%% load libraries
import os
os.chdir('D:/')
import numpy as np
import geopandas as gpd
import pandas as pd

from importlib import reload

import c_mcp_debugging as mcp
import c_cloaking_debugging as clk
import gc

#%% load data
local_crs = 4549
rank_clustered_stppts = gpd.read_parquet('D:/data/output/Geolife/clipped/preprocessing/traj/geolife_clipped_rank_clustered_stppts.parquet')
mcp_sigloc_poly = mcp.get_sigloc_mcp(rank_clustered_stppts, mcp_level = 95, expected_crs=local_crs)

mcp_sigloc_poly['length_ll_m'] = mcp_sigloc_poly['length_ll_m'].fillna(0)
mcp_sigloc_poly['uid'] = mcp_sigloc_poly['cluster_id'].str.split('_').str[0]

mcp_sigloc_poly['uid'] = mcp_sigloc_poly['uid'].astype('int64')
rank_clustered_stppts['uid'] = rank_clustered_stppts['uid'].astype('int64')

#only apply cloaking to users with at least one significant location
# - checks already implemented in preprocesing steps
#u_sigloc = rank_clustered_stppts.uid.unique()
#traj_gdf_nf_active_desc_stps_senpts_rmvd = traj_gdf_nf_active_desc_stps_senpts_rmvd[traj_gdf_nf_active_desc_stps_senpts_rmvd['uid'].isin(u_sigloc)]

#%%
import pandas as pd
import p_preprocessing as pping
def get_change_metrics_u(cloaked_gdf, local_crs, mcp_level =95):
    
    print(f'{pd.Timestamp.now()}: getting desc stats after cloaking')
    cloaked_t_desc = pping.get_traj_descstats(cloaked_gdf, mcp_level, local_crs)
    
    #debugging
    #print('debugging')
    #print(cloaked_t_desc.columns)
    # this next line introduces duplicate column names
    # cloaked_t_desc.columns = [col.replace('_x', '_raw').replace('_y', '') for col in cloaked_t_desc.columns] 
    # instead do this
    cloaked_t_desc.drop(columns=['uid_n_point_id_y', 'tid_n_point_id_y'], inplace=True)
    cloaked_t_desc.rename(columns={'uid_n_point_id_x': 'uid_n_point_id_raw', 'tid_n_point_id_x': 'tid_n_point_id_raw'}, inplace=True)    

    cloaked_t_desc.rename(columns={'rog_km': 'rog_km_raw'}, inplace=True)    
    
    # only keep those columns, and unique values (one value per user)
    cloaked_t_desc = cloaked_t_desc[['uid', 
                                    'u_dist_km_raw', 'u_dist_km', 
                                    'u_mcp_area_m2_raw', 'u_mcp_area_m2',
                                    'uid_n_point_id_raw', 'uid_n_point_id',
                                    'rog_km_raw']].copy()
    cloaked_t_desc = cloaked_t_desc.drop_duplicates() # because there is only one value by user
    
    # get rog after cloaking
    print(f'{pd.Timestamp.now()}: getting rog after cloaking')
    cloaked_t_rog = pping.get_rog_u(cloaked_gdf) # in main calculated while noise filtering data
    # join rog to cloaked_t_desc
    cloaked_t_desc = cloaked_t_desc.merge(cloaked_t_rog, on='uid')
    
    # calculate change in these metrics
    print(f'{pd.Timestamp.now()}: calculating change')
    cloaked_t_desc['u_dist_km_chng_per'] = round(((cloaked_t_desc['u_dist_km'] - cloaked_t_desc['u_dist_km_raw']) / cloaked_t_desc['u_dist_km_raw']) * 100, 2) # _x = _raw
    cloaked_t_desc['u_mcp_area_m2_chng_per'] = round(((cloaked_t_desc['u_mcp_area_m2'] - cloaked_t_desc['u_mcp_area_m2_raw']) / cloaked_t_desc['u_mcp_area_m2_raw']) * 100, 2)
    cloaked_t_desc['uid_n_point_id_chng_per'] = round(((cloaked_t_desc['uid_n_point_id'] - cloaked_t_desc['uid_n_point_id_raw']) / cloaked_t_desc['uid_n_point_id_raw']) * 100, 2)
    cloaked_t_desc['rog_km_raw_chng_per'] = round(((cloaked_t_desc['rog_km'] - cloaked_t_desc['rog_km_raw']) / cloaked_t_desc['rog_km_raw']) * 100, 2)
    return(cloaked_t_desc)

# %%
import e_JSD_bins_final_final_final as jsdm
import c_cloaking_jsd_final as clk
import c_mcp_debugging as mcp
import numpy as np
import c_cloaking_MCPcovered as cmcp
import p_preprocessing as pping
import datetime as dt


def cloaking_jsd_u(r, t_gdf, mcp_sigloc_poly_u, rank_clustered_stppts_u, siglevel, cloaking_dist_range, expected_crs, n_iteration=1000000, dist_increase= 51, max_cloaking_dist=5000,
                   duration_bins = [0,180,300,600,900,1200,1500,1800,2400,3000,3600,7200,10800,14400,21600,28800,36000,43200,50400,57600,64800,72000,86400,np.inf],
                   LocNum_bins = [0,1,2,3,4,5,7,8,9,10,np.inf], 
                   irank_bins = [0,4,10,15,30,45,100,150,250,300,400,500,600,700,800,900,1000,1500,2000,2500,3000,3500,4000,4500,5000,5500,6000,np.inf]):
    # general info to add to output
    u = t_gdf.uid.unique()[0] # applied to one user only
    # because rank_clustered_stppts_u could be empty
    
    # calculate this only once
    # (a) get metrics for JSD before cloaking 
    # only interested in distinct locations - clusters
    # important: input is ranl_clustered_stpps, not clustered trajectories...
    #print(len(rank_clustered_stppts_u))
    duration_date_raw, LocNum_raw, irank_raw = jsdm.get_metricsjsd(rank_clustered_stppts_u, 'raw')
    
    
    # (b) cloaking - repeated
    # check crs is projected for all input gdf
    t_gdf = clk.crs_is_projected(t_gdf, projected_crs=expected_crs)
    rank_clustered_stppts_u = clk.crs_is_projected(rank_clustered_stppts_u, projected_crs=expected_crs)

    # repeat from here on

    i_l = []
    duration_jsd_l = []
    LocNum_jsd_l = []
    irank_jsd_l = []

    chng_metrics_l = []

    for i in r:
        print(f'repetition: {i}/{max(r)}')
        # (b.1) get cloaking geometries for user
        sigloc_gdf_siglvl = mcp_sigloc_poly_u[mcp_sigloc_poly_u['rank'] <= siglevel]
        print('getting cloaking geometry')
        #sigloc_gdf_u = clk.get_increased_cloaking_geom(sigloc_gdf_siglvl, cloaking_dist_range, n_iteration, dist_increase, max_cloaking_dist)
        # debugging
        #print('debugging')
        #print('len sigloc_gdf_siglvl', len(sigloc_gdf_siglvl))
        sigloc_gdf_u = cmcp.get_cloaking_geometry_MCPc(sigloc_gdf_siglvl, range(100, 151))

        
        # (b.2) cloaking: delete trajectory point within cloaking areas
        # identify points to remove from trajectory
        points_intersect = gpd.sjoin(t_gdf, sigloc_gdf_u, predicate='intersects') 
        # removing points from trajectory
        cloaked_t = t_gdf[~t_gdf.point_id.isin(points_intersect.point_id.unique())]

        # (c) get metrics for JSD after cloaking
        # clusters remaining after cloaking
        clusters_aclkng_u = cloaked_t.dropna(subset=['stop_id_clustered']) # trajectory points remining in clusters
        
        # interested in stop points remaining after clustering 
        # (are these stop points representing one stop, or a stop segment? might impact accuracy of time spent at location etc)
        clusters_aclkng_u_id =  jsdm.get_cluster_id(rank_clustered_stppts_u, clusters_aclkng_u)
        cid_aclkg = clusters_aclkng_u_id.stop_id_clustered.unique()

        rank_clustered_stppts_acklg = rank_clustered_stppts[rank_clustered_stppts['stop_id'].isin(cid_aclkg)]
        # no clusters left after cloaking?
        print(len(rank_clustered_stppts_acklg))
        if rank_clustered_stppts_acklg.empty:
            print('no clusters left after cloaking')
            # creating a df with info on the user, otherwise NaN
            #duration_date = pd.DataFrame({'uid': [u], 'date': [np.nan], 'cluster_id': [np.nan], 'duration_s_date_raw': [np.nan]})
            #LocNum = pd.DataFrame({'uid':[u], 'date': [np.nan], 'Loc_num_raw': [np.nan]})
            #irank = pd.DataFrame({'uid': [u], 'cluster_id': [np.nan], 'freq_stop_raw': [np.nan]})
            # add 0 for column after
            duration_m = duration_date_raw.copy()
            duration_m['duration_s_date_cloaked'] = 0
            LocNum_m = LocNum_raw.copy()
            LocNum_m['Loc_num_cloaked'] = 0
            irank_m = irank_raw.copy()
            irank_m['freq_stop_cloaked'] = 0
        else:
            # calculate metrics after cloaking
            duration_date, LocNum, irank = jsdm.get_metricsjsd(rank_clustered_stppts_acklg, 'cloaked')

            # (c.1) compare metrics before and after cloaking
            duration_m = jsdm.compare_metricsjsd(duration_date_raw, duration_date, 'duration_s_date_cloaked')
            LocNum_m = jsdm.compare_metricsjsd(LocNum_raw, LocNum, 'Loc_num_cloaked')
            irank_m = jsdm.compare_metricsjsd(irank_raw, irank, 'freq_stop_cloaked')

        # (c.2) calculate JSD
        duration_jsd = jsdm.get_jsd(duration_m, 'duration_s_date_raw', 'duration_s_date_cloaked', duration_bins)
        LocNum_jsd = jsdm.get_jsd(LocNum_m, 'Loc_num_raw', 'Loc_num_cloaked', LocNum_bins)
        irank_jsd = jsdm.get_jsd(irank_m, 'freq_stop_raw', 'freq_stop_cloaked', irank_bins)

        # (c.3) save JSD metrics
        i_l.append(i)
        duration_jsd_l.append(duration_jsd)
        LocNum_jsd_l.append(LocNum_jsd)
        irank_jsd_l.append(irank_jsd)




        # (d) get change based metrics
        # cloaked trajectory = cloaked_t
        chng_metrics_df = get_change_metrics_u(cloaked_t, local_crs=expected_crs)
        # add info on iteration
        chng_metrics_df['iteration'] = i
        chng_metrics_l.append(chng_metrics_df)
        
        # can now delete cloaked_t to save on memory
        cloaked_t = pd.DataFrame()
        del cloaked_t


    jsd_df = pd.DataFrame({
            'iteration': i_l,
            'duration_jsd': duration_jsd_l,
            'LocNum_jsd': LocNum_jsd_l,
            'irank_jsd': irank_jsd_l
        })
    
    # adding general info
    jsd_df['uid'] = u
    jsd_df['og_cloaking_range'] = str(cloaking_dist_range)
    jsd_df['u_mcp_level'] = 95
    jsd_df['siglvl'] = siglevel
    jsd_df['cloaking_method'] = jsd_df['og_cloaking_range'] + '_sigloc_' + str(siglevel)

    chng_metrics_df = pd.concat(chng_metrics_l)
    metrics_df = jsd_df.merge(chng_metrics_df, on=['uid', 'iteration'])
    #print('debugging: ', len(metrics_df) == len(chng_metrics_df) == len(jsd_df))


    gc.collect()

    return(metrics_df)


#%% read each user individually
#from pathlib import Path

#def get_metrics_cloaked_u(mcp_sigloc_poly, rank_clustered_stppts, cloaking_range, sigloc, iterations_range, local_crs, traj_path = 'D:/data/output/Geolife/preprocessing/traj_byUser_Geolife/traj_byUserr', opath ='D:/data/output/Geolife/cloaking/metrics/final_metrics/'):

    # open trajectory file for each user
#    traj_path = Path(traj_path)
#    n = 0
#    n_users = sum(1 for f in traj_path.iterdir() if f.is_file() and f.suffix == '.parquet')

#    for file_path in traj_path.iterdir():
#        if file_path.is_file() and file_path.suffix == '.parquet':

            #print(f'processing {file_path.name}')
            # read parquet file into a gpd df
#            user_df = gpd.read_parquet(file_path)  

            # debugging: there is two mcp columns, only one is needed
#            user_df.drop(columns=['u_mcp_level_raw'], inplace=True)
#            print(user_df.columns)

            # to align with dtype of mcp and stop points
#            user_df['uid'] = user_df['uid'].astype('object')
#            uid = user_df.uid.unique()[0]

            # get mcp poly and ranked stppts per user
#            mcp_sigloc_poly_u = mcp_sigloc_poly[mcp_sigloc_poly['uid']==uid]
#            rank_clustered_stppts_u = rank_clustered_stppts[rank_clustered_stppts['uid']==uid]

#            n = n + 1
#            print(pd.Timestamp.now())
#            print(f'cloaking user {uid}, {n}/{n_users}')
#            metrics_df_u = cloaking_jsd_u(iterations_range, user_df, mcp_sigloc_poly_u, rank_clustered_stppts_u, sigloc, cloaking_range, expected_crs = local_crs)

            # write metrics to parquet for each user
#            cloaking_mthd = f'jsd_sigloc{str(sigloc)}_c{str(cloaking_range)}'.replace(" ", "")
#            iterations = f'{str(iterations_range)}'.replace(" ", "")
#            if not os.path.exists(f'{opath}{cloaking_mthd}'):
#                os.makedirs(f'{opath}{cloaking_mthd}')
#            print(f'writing to {opath}{cloaking_mthd}/{cloaking_mthd}_uid{uid}_iterations{iterations}.parquet')
#            metrics_df_u.to_parquet(f'{opath}{cloaking_mthd}/{cloaking_mthd}_uid{uid}_iterations{iterations}.parquet')

            # save on memory
#            metrics_df_u = pd.DataFrame()
#            gc.collect()





#%%
import os
max_workers = os.cpu_count()
max_workers

#%% alternative approach
import os
import gc
import pandas as pd
import geopandas as gpd
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

def process_user_file(file_path, mcp_sigloc_poly, rank_clustered_stppts, sigloc, iterations_range, local_crs, cloaking_range, opath):
    try:
        # Read parquet file into a GeoDataFrame
        user_df = gpd.read_parquet(file_path)

        # this columnn causes issues
        user_df.drop(columns=['u_mcp_level_raw'], inplace=True)

        # To align with dtype of mcp and stop points
        user_df['uid'] = user_df['uid'].astype('object')
        uid = user_df.uid.unique()[0]

        # Get mcp poly and ranked stop points per user
        mcp_sigloc_poly_u = mcp_sigloc_poly[mcp_sigloc_poly['uid'] == uid]
        rank_clustered_stppts_u = rank_clustered_stppts[rank_clustered_stppts['uid'] == uid]

        print(pd.Timestamp.now())
        print(f'Cloaking user {uid}')
        metrics_df_u = cloaking_jsd_u(iterations_range, user_df, mcp_sigloc_poly_u, rank_clustered_stppts_u, sigloc, cloaking_range, expected_crs=local_crs)

        # Write metrics to parquet for each user
        cloaking_mthd = f'jsd_sigloc{str(sigloc)}_c{str(cloaking_range)}'.replace(" ", "")
        iterations = f'{str(iterations_range)}'.replace(" ", "")
        
        output_dir = f'{opath}{cloaking_mthd}'
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        output_file = f'{output_dir}/{cloaking_mthd}_uid{uid}_iterations{iterations}.parquet'
        print(f'Writing to {output_file}')
        metrics_df_u.to_parquet(output_file)

        # Save on memory
        metrics_df_u = pd.DataFrame()
        gc.collect()
    except Exception as e:
        print(f"Error processing {file_path.name}: {e}")

def get_metrics_cloaked_u(mcp_sigloc_poly, rank_clustered_stppts, cloaking_range, sigloc, iterations_range, local_crs, traj_path='D:/data/output/Geolife/preprocessing/traj_byUser_Geolife/traj_byUserr', opath='D:/data/output/Geolife/cloaking/metrics/final_metrics/'):
    # Open trajectory folder path
    traj_path = Path(traj_path)
    n_users = sum(1 for f in traj_path.iterdir() if f.is_file() and f.suffix == '.parquet')

    # Prepare for concurrent file processing
    with ThreadPoolExecutor(max_workers=max_workers) as executor:  # You can adjust max_workers based on system capability
        # Iterate over files and submit tasks for concurrent processing
        futures = []
        for file_path in traj_path.iterdir():
            if file_path.is_file() and file_path.suffix == '.parquet':
                # Pass cloaking_range as part of the task arguments
                futures.append(executor.submit(process_user_file, file_path, mcp_sigloc_poly, rank_clustered_stppts, sigloc, iterations_range, local_crs, cloaking_range, opath))
        
        # Wait for all tasks to complete
        for future in futures:
            future.result()  # This will raise an exception if the task failed
#%%
iterations_range = range(1,101)
local_crs = 4549
traj_path = 'D:/data/output/Geolife/clipped/preprocessing/traj/traj_byUser/traj_byUser_A/'
opath = 'D:/data/output/Geolife/clipped/cloaking_metrics/'



# %% 2 sig loc at 100 to 150m - for User sample A
get_metrics_cloaked_u(mcp_sigloc_poly, rank_clustered_stppts, range(100,151), 2, iterations_range, local_crs, traj_path, opath)


#%%
get_metrics_cloaked_u(mcp_sigloc_poly, rank_clustered_stppts, range(100,151), 5, iterations_range, local_crs, traj_path, opath)
#%%
get_metrics_cloaked_u(mcp_sigloc_poly, rank_clustered_stppts, range(100,151), 10, iterations_range, local_crs, traj_path, opath)




# %% 2 sig loc at 200 to 300m - for User sample A
get_metrics_cloaked_u(mcp_sigloc_poly, rank_clustered_stppts, range(200,301), 2, iterations_range, local_crs, traj_path, opath)
#%%
get_metrics_cloaked_u(mcp_sigloc_poly, rank_clustered_stppts, range(200,301), 5, iterations_range, local_crs, traj_path, opath)
#%%
get_metrics_cloaked_u(mcp_sigloc_poly, rank_clustered_stppts, range(200,301), 10, iterations_range, local_crs, traj_path, opath)


# %% 2 sig loc at 400 to 500m - for User sample A
get_metrics_cloaked_u(mcp_sigloc_poly, rank_clustered_stppts, range(400,501), 2, iterations_range, local_crs, traj_path, opath)
#%%
get_metrics_cloaked_u(mcp_sigloc_poly, rank_clustered_stppts, range(400,501), 5, iterations_range, local_crs, traj_path, opath)
#%%
get_metrics_cloaked_u(mcp_sigloc_poly, rank_clustered_stppts, range(400,501), 10, iterations_range, local_crs, traj_path, opath)
