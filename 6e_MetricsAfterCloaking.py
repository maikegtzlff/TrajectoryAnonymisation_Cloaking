#%% load libraries and data
import pandas as pd
import numpy as np
import geopandas as gpd
import shapely as shp
import matplotlib.pyplot as plt
import datetime

import movingpandas as mpd
mpd.show_versions()

from geopandas import GeoDataFrame, read_file
from shapely.geometry import Point, LineString, Polygon
from datetime import datetime, timedelta

import warnings
warnings.filterwarnings('ignore')

os.chdir('H:/DataProcessing/MovementAnonymisation/')
#%% read data

# raw trajectory data
t = pd.read_csv('Output_041223/trajectories/trajectories_with_sigloc/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc.csv')

# cloaked trajectories
cloaked_t2_b100 = pd.read_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_t2_b100.csv') 
cloaked_t2_b200 = pd.read_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_t2_b200.csv') 
cloaked_t2_b500 = pd.read_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_t2_b500.csv') 
cloaked_t5_b200 = pd.read_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_t5_b200.csv') 
cloaked_t5_b500 = pd.read_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_t5_b500.csv') 
cloaked_u60_t2_b200 = pd.read_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_u60_t2_b200.csv') 
cloaked_u60_t2_b500 = pd.read_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_u60_t2_b500.csv') 
cloaked_u60_t5_b200 = pd.read_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_u60_t5_b200.csv') 
cloaked_u60_t5_b500 = pd.read_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_u60_t5_b500.csv') 
cloaked_o60_t2_b200 = pd.read_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_o60_t2_b200.csv') 
cloaked_o60_t2_b500 = pd.read_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_o60_t2_b500.csv') 
cloaked_o60_t5_b200 = pd.read_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_o60_t5_b200.csv') 
cloaked_o60_t5_b500 = pd.read_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_o60_t5_b500.csv') 
cloaked_br = pd.read_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_br.csv') 
cloaked_u10_t2_b200 = pd.read_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_u10_t2_b200.csv') 
cloaked_u10_t2_b500 = pd.read_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_u10_t2_b500.csv') 
cloaked_u10_t5_b200 = pd.read_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_u10_t5_b200.csv') 
cloaked_u10_t5_b500 = pd.read_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_u10_t5_b500.csv') 
cloaked_o10_t2_b200 = pd.read_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_o10_t2_b200.csv') 
cloaked_o10_t2_b500 = pd.read_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_o10_t2_b500.csv') 
cloaked_o10_t5_b200 = pd.read_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_o10_t5_b200.csv') 
cloaked_o10_t5_b500 = pd.read_csv('Cloaking_Output_100124/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc_cloaked_o10_t5_b500.csv') 

#%%
cloaked_t2_b100['method'] = 'cloaked_t2_b100'
cloaked_t2_b200['method'] = 'cloaked_t2_b200'
cloaked_t2_b500['method'] = 'cloaked_t2_b500'
cloaked_t5_b200['method'] = 'cloaked_t5_b200'
cloaked_t5_b500['method'] =  'cloaked_t5_b500'
cloaked_u60_t2_b200['method'] =  'cloaked_u60_t2_b200'
cloaked_u60_t2_b500['method'] =  'cloaked_u60_t2_b500'
cloaked_u60_t5_b200['method'] =  'cloaked_u60_t5_b200'
cloaked_u60_t5_b500['method'] =  'cloaked_u60_t5_b500'
cloaked_o60_t2_b200['method'] =  'cloaked_o60_t2_b200'
cloaked_o60_t2_b500['method'] =  'cloaked_o60_t2_b500'
cloaked_o60_t5_b200['method'] =  'cloaked_o60_t5_b200'
cloaked_o60_t5_b500['method'] =  'cloaked_o60_t5_b500'
cloaked_br['method'] =  'cloaked_br'
cloaked_u10_t2_b200['method'] =  'cloaked_u10_t2_b200'
cloaked_u10_t2_b500['method'] =  'cloaked_u10_t2_b500'
cloaked_u10_t5_b200['method'] =  'cloaked_u10_t5_b200'
cloaked_u10_t5_b500['method'] =  'cloaked_u10_t5_b500'
cloaked_o10_t2_b200['method'] =  'cloaked_o10_t2_b200'
cloaked_o10_t2_b500['method'] =  'cloaked_o10_t2_b500'
cloaked_o10_t5_b200['method'] =  'cloaked_o10_t5_b200'
cloaked_o10_t5_b500['method'] =  'cloaked_o10_t5_b500'

#%%
#%%  function to calculate information loss by user id/ trajectory id
def get_informationloss(raw_df, cloaked_df, id, cloaking_method):
    # count number of trajectory points by tid/uid for raw trajectory
    t_count_id = raw_df.groupby([id])['nzl'].count().reset_index()
    t_count_id.rename(columns={'nzl': 'n_raw'}, inplace=True)

    # count number of trajectory points by tid/uid for cloaked trajectory
    cloaked_count_id = cloaked_df.groupby([id])['nzl'].count().reset_index()
    cloaked_count_id.rename(columns={'nzl': 'n_aftercloaking'}, inplace=True)

    # merge point counts and calculate number of points lost
    il_cloaked = t_count_id.merge(cloaked_count_id, how='outer')
    il_cloaked['method'] = cloaking_method
    il_cloaked['diff_n_points'] = (il_cloaked['n_raw'] - il_cloaked['n_aftercloaking'])*-1
    il_cloaked['informationloss_per'] = (100/il_cloaked['n_raw'])*il_cloaked['diff_n_points']
    il_cloaked['informationloss_based_on'] = id
    # replace NaN with 100% information loss as trajectory does not exit anymore after cloaking
    il_cloaked.informationloss_per = il_cloaked.informationloss_per.fillna(-100)
    
    print('cloaking method: ', cloaking_method)
    print('information loss by ', id)
    print('maximum: ', round(il_cloaked.informationloss_per.min(),2))
    print('median: ', round(il_cloaked.informationloss_per.median(),2))
    print('minimum: ', round(il_cloaked.informationloss_per.max(),2))
    print('standard deviation: ', round(il_cloaked.informationloss_per.std(),2))

    return(il_cloaked)
#%% function to calculate trajectory lentght after cloaking
def get_trajectorylength(cloaked_df, cloaking_method):
    # load data into movingpandas format
    traj_collection = mpd.TrajectoryCollection(cloaked_df, 'tid', t='datetime_akl_tz', x='lng', y='lat')
    # crs='epsg:4326' default
    print(len(traj_collection)) # number of trajectories

    # get sampling interval and trajectory length after cloaking
    traj_collection_l = [] # empty list

    for traj in traj_collection:
        tid = traj.df.tid.unique()[0]
        # "computed as the median time difference between consecutice rows in th the trajectory's df"
        # same result as t.df.timedelta.median()
        t_si = traj.get_sampling_interval()
        # "Length is calculated using CRS units, except if the CRS is geographic (e.g. EPSG:4326 WGS84) then length is calculated in meters."
        #print(traj.crs) # epsg:4326 -> length in m
        t_l_m = traj.get_length()
        traj_collection_l.append((tid, t_si, t_l_m )) # save trajectory sampling interval and length to list
    traj_collection_df = pd.DataFrame(traj_collection_l, columns=['tid', 't_si_ac' , 't_l_m_ac'])
    # tidy up df
    traj_collection_df['traj_sampling_s_ac'] = traj_collection_df['t_si_ac'] /np.timedelta64(1,'s') # sampling interval to seconds
    traj_collection_df['traj_length_km_ac'] = traj_collection_df['t_l_m_ac'] / 1000 # trajectory length to km
    # add sampling rate and trajectory length info to df
    cloaked_df_si_tl = cloaked_df.merge(traj_collection_df, left_on='tid', right_on='tid')

    # calculate difference in trajectory length
    cloaked_df_si_tl['dif_traj_length_km'] = (cloaked_df_si_tl['traj_length_km'] - cloaked_df_si_tl['traj_length_km_ac'])*-1
    cloaked_df_si_tl['dif_traj_length_km_per'] = (100/cloaked_df_si_tl['traj_length_km']) * cloaked_df_si_tl['dif_traj_length_km']
    cloaked_df_si_tl['method']= cloaking_method
    # only interetsed in tid, as trajectory length is measured by tid
    cloaked_df_si_tl_tid = cloaked_df_si_tl.drop_duplicates(subset='tid')
    # reduce df size
    cloaked_df_si_tl_tid_df = cloaked_df_si_tl_tid[['uid', 'tid', 'traj_sampling_s', 'traj_length_km', 'traj_length_km_ac', 'dif_traj_length_km', 'dif_traj_length_km_per', 'method']].copy()
    cloaked_df_si_tl_tid_df['dif_based_on'] = 'tid'

    print(cloaking_method)
    print('change in trajectory length:')
    print('difference based on trajectory id')
    print('maximum:', round(cloaked_df_si_tl_tid_df.dif_traj_length_km_per.min(),2))
    print('median: ', round(cloaked_df_si_tl_tid_df.dif_traj_length_km_per.median(),2))
    print('minimum: ', round(cloaked_df_si_tl_tid_df.dif_traj_length_km_per.max(),2))
    print('standard deviation:', round(cloaked_df_si_tl_tid_df.dif_traj_length_km_per.std(),2))


    return(cloaked_df_si_tl_tid_df)

#%% trajectory length by user
# sum up length of all trips
def get_tl_change_u(df, cloaking_method):
    tl_u = tl.groupby(['uid'])['traj_length_km', 'traj_length_km_ac'].sum().reset_index()
    tl_u['dif_traj_length_km_u']= (tl_u['traj_length_km'] - tl_u['traj_length_km_ac'])*-1
    tl_u['dif_traj_length_km_u_per'] = (100/tl_u['traj_length_km'])*tl_u['dif_traj_length_km_u']
    tl_u['dif_based_on'] = 'uid'
    tl_u['method']= cloaking_method

    print(cloaking_method)
    print('change in trajectory length by user:')
    print('maximum:', round(tl_u.dif_traj_length_km_u_per.min(),2), '%')
    print('median: ', round(tl_u.dif_traj_length_km_u_per.median(),2), '%')
    print('minimum: ', round(tl_u.dif_traj_length_km_u_per.max(),2), '%')
    print('standard deviation:', round(tl_u.dif_traj_length_km_u_per.std(),2))

    return(tl_u)

#%% function to calculate radius of gyration after cloaking 
from skmob.measures.individual import radius_of_gyration # computes radius of gyration for each user in km
def get_rog(raw_df, cloaked_df, cloaking_method):

    # radius of gyration in km by user, only one record per user needed (raw trajectory, rog already calculated)
    t_rg = raw_df[['uid', 'radius_of_gyration_u_km']].copy().drop_duplicates(subset='uid') # raw radius of gyration in km by user
    
    # calculate rog for cloaked trajectories
    rg_df = radius_of_gyration(cloaked_df)

    # add radius of gyration to df
    rg_df.rename(columns={'radius_of_gyration':'radius_of_gyration_u_km_after'}, errors='raise', inplace=True)
    rg = t_rg.merge(rg_df)
    print(len(t_rg)==len(rg))
    
    # calculate change in radius of gyration
    rg['method']= cloaking_method
    rg['diff_rg_km'] = (rg['radius_of_gyration_u_km'] - rg['radius_of_gyration_u_km_after'])*-1
    rg['diff_rg_per'] = (100/rg['radius_of_gyration_u_km'])*rg['diff_rg_km']

    print(cloaking_method)
    print('change in radius of gyration by user:')
    print('maximum:', round(rg.diff_rg_per.min(),2), '%')
    print('median: ', round(rg.diff_rg_per.median(),2), '%')
    print('minimum: ', round(rg.diff_rg_per.max(),2), '%')
    print('standard deviation:', round(rg.diff_rg_per.std(),2))

    return(rg)

#%% basic scatter plot trajectory length vs change in trajectory length
# independent variable on x axis
# dependent variable on y axis
def get_scatter_inverty(df, x, y, xlabel, ylabel, title, alpha=0.3):
    plt.scatter(df[x], df[y], alpha=alpha)
    plt.xlabel(xlabel)
    plt.ylabel(ylabel)
    plt.title(title)
    plt.gca().invert_yaxis() # invert y axis
    plt.show() # the shorther the trajectory the bigger the change in trajectory length after cloaking

def get_scatter(df, x, y, xlabel, ylabel, title, alpha=0.3):
    plt.scatter(df[x], df[y], alpha=alpha)
    plt.xlabel(xlabel)
    plt.ylabel(ylabel)
    plt.title(title)
    plt.show() # the shorther the trajectory the bigger the change in trajectory length after cloaking

#%% function to get changed in number of trajectory points, trajectory length and radius of gyration
def get_changes(raw_df, cloaked_df, id, cloaking_method):

    # information loss
    il = get_informationloss(raw_df=raw_df, cloaked_df=cloaked_df, id=id, cloaking_method=cloaking_method)

    # changes in trajectory length
    tl = get_trajectorylength(cloaked_df=cloaked_df, cloaking_method=cloaking_method)
    #tl_u = get_tl_change_u(tl, cloaking_method=cloaking_method)

    # changed in radius of gyration
    #rog = get_rog(raw_df=raw_df, cloaked_df=cloaked_df, cloaking_method=cloaking_method) 

    # combine changes 
    il_tl = il.merge(tl)
    #il_tl_rog = il_tl.merge(rog)
    #il_tl_rog.drop(columns=['informationloss_based_on', 'diff_n_points', 'dif_traj_length_km_u', 'dif_based_on', 'diff_rg_km'], inplace=True)
    il_tl.drop(columns=['informationloss_based_on', 'diff_n_points', 'dif_based_on'], inplace=True)


    # scatter plots
    #get_scatter_inverty(il_tl, 'traj_length_km', 'dif_traj_length_km', 'trajectory length (km)', 'change in trajectory length (%)', il_tl.method)
    #get_scatter_inverty(il_tl, 'n_raw', 'informationloss_per', 'total number of trajectory points', 'information loss (%)', il_tl.method)
    #get_scatter_inverty(il_tl, 'traj_length_km', 'informationloss_per', 'total trajectory length (km)', 'information loss (%)', il_tl.method)
  

    return(il_tl)






#%%
cloaked_dfs = [cloaked_t2_b100, cloaked_t2_b200, cloaked_t2_b500,
                cloaked_t5_b200, cloaked_t5_b500,
                cloaked_br,
                cloaked_u60_t2_b200, cloaked_u60_t2_b500,
                cloaked_u60_t5_b200, cloaked_u60_t5_b500,
                cloaked_o60_t2_b200, cloaked_o60_t2_b500,
                cloaked_o60_t5_b200, cloaked_o60_t5_b500,
                cloaked_u10_t2_b200, cloaked_u10_t2_b500,
                cloaked_u10_t5_b200, cloaked_u10_t5_b500,
                cloaked_o10_t2_b200, cloaked_o10_t2_b500,
                cloaked_o10_t5_b200, cloaked_o10_t5_b500]


#%%
changes_l = []

for df in cloaked_dfs:
    c = get_changes(t, df, 'tid', df['method'])
    changes_l.append(c)
#%% u60 t2 b200 is missing
m = get_changes(t, cloaked_u60_t2_b200, 'tid', 'cloaked_u60_t2_b200') #cloaked_u60_t2_b200['method'])
m
#%%
print(len(changes_l))
changes_l.append(m)
print(len(changes_l))

#%% save changes to csv
changes_df = pd.concat(changes_l)
changes_df.to_csv('Cloaking_Output_100124/Metrics/changesaftercloaking_A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc.csv')

#%%
#%% get list number for each cloaking method
i = 0
while i < len(changes_l):
    print(i)
    print(changes_l[i].method.unique())

    i += 1
#%% 'cloaked_u60_t2_b500' is listed twice, remove duplicate
changes_l_nd = changes_l.copy()
print(len(changes_l_nd))
changes_l_nd.pop(6)
print(len(changes_l_nd))
#%% get list number for each cloaking method
i = 0
while i < len(changes_l_nd):
    print(i)
    print(changes_l_nd[i].method.unique())

    i += 1





#%%
import seaborn as sns
#%% change in trajectory length - same level of significance, different obfuscation radii
fig, ax = plt.subplots(figsize=(6,6))

sns.regplot(data=changes_l_nd[0], x='traj_length_km', y='dif_traj_length_km_per',
            scatter_kws = {'color': 'mediumblue', 'alpha': 0.3, 's':15},
            line_kws = {'color': 'mediumblue'},
            ax=ax, label = changes_l_nd[0].method.unique())
sns.regplot(data=changes_l_nd[1], x='traj_length_km', y='dif_traj_length_km_per',
            scatter_kws = {'color': 'red', 'alpha': 0.3, 's':15},
            line_kws = {'color': 'red'},
            ax=ax, label = changes_l_nd[1].method.unique())
sns.regplot(data=changes_l_nd[2], x='traj_length_km', y='dif_traj_length_km_per',
            scatter_kws = {'color': 'orange', 'alpha': 0.3, 's':15},
            line_kws = {'color': 'orange'},
            ax=ax, label = changes_l_nd[2].method.unique())           

ax.invert_yaxis()
ax.set(ylabel='change in trajectory length (%)', xlabel='raw trajectory length (km)')
ax.legend()
fig.suptitle('change in trajectory length - same level of significance, different obfuscation radii')

#%%
#%% change in trajectory length - same obfuscation radius, different level of significance
fig, ax = plt.subplots(figsize=(6,6))


sns.regplot(data=changes_l_nd[1], x='traj_length_km', y='dif_traj_length_km_per',
            scatter_kws = {'color': 'red', 'alpha': 0.3, 's':15},
            line_kws = {'color': 'red'},
            ax=ax, label = changes_l_nd[1].method.unique())
sns.regplot(data=changes_l_nd[3], x='traj_length_km', y='dif_traj_length_km_per',
            scatter_kws = {'color': 'blue', 'alpha': 0.3, 's':15},
            line_kws = {'color': 'blue'},
            ax=ax, label = changes_l_nd[3].method.unique())           

ax.invert_yaxis()
ax.set(ylabel='change in trajectory length (%)', xlabel='raw trajectory length (km)')
ax.legend()
fig.suptitle('change in trajectory length - same obfuscation radius, different level of significance')


#%% change in trajectory length - based on sampling rate, same significance level, different obfuscation radii
fig, ax = plt.subplots(figsize=(6,6))

sns.regplot(data=changes_l_nd[0], x='traj_length_km', y='dif_traj_length_km_per',
            scatter_kws = {'color': 'mediumblue', 'alpha': 0.3, 's':15},
            line_kws = {'color': 'mediumblue'},
            ax=ax, label = changes_l_nd[0].method.unique())
sns.regplot(data=changes_l_nd[1], x='traj_length_km', y='dif_traj_length_km_per',
            scatter_kws = {'color': 'red', 'alpha': 0.3, 's':15},
            line_kws = {'color': 'red'},
            ax=ax, label = changes_l_nd[1].method.unique())
sns.regplot(data=changes_l_nd[2], x='traj_length_km', y='dif_traj_length_km_per',
            scatter_kws = {'color': 'orange', 'alpha': 0.3, 's':15},
            line_kws = {'color': 'orange'},
            ax=ax, label = changes_l_nd[2].method.unique())       

ax.invert_yaxis()
ax.set(ylabel='change in trajectory length (%)', xlabel='raw trajectory length (km)')
ax.legend()
fig.suptitle('change in trajectory length - same level of significance, different obfuscation radii')

#%%
def get_scatter_reg(df1, df2, x, y, xlabel, ylabel, title, file_location, alpha=0.3, s=15):
    fig, ax = plt.subplots(figsize=(6,6))

    sns.regplot(data=df1, x=x, y=y,
            scatter_kws = {'color': 'mediumblue', 'alpha': alpha, 's':s},
            line_kws = {'color': 'mediumblue'},
            ax=ax, label = df1.method.unique())
    sns.regplot(data=df2, x=x, y=y,
            scatter_kws = {'color': 'red', 'alpha': alpha, 's':s},
            line_kws = {'color': 'red'},
            ax=ax, label = df2.method.unique())

    ax.invert_yaxis()
    ax.set_ylim(5, -105)
    ax.set(ylabel=ylabel, xlabel=xlabel)
    ax.legend()
    fig.suptitle(title)
    # save plot 
    plt.savefig(file_location + '/' + x + '_vs_' + y  + '_' + df1.method.unique()[0] + '_' +  df2.method.unique()[0] +'.png', transparent=True)

##### change in trajectory length vs trajectory length #####
#%%
get_scatter_reg(changes_l_nd[1], changes_l_nd[2], 
    'traj_length_km', 'dif_traj_length_km_per', 
    'raw trajectory length (km)', 'change in trajectory length (%)',
    'change in trajectory length - same significance level',
    'Cloaking_Output_100124/Metrics/plots')


#%%
get_scatter_reg(changes_l_nd[1], changes_l_nd[3], 
    'traj_length_km', 'dif_traj_length_km_per', 
    'raw trajectory length (km)', 'change in trajectory length (%)', 
    'change in trajectory length - same obfuscation radius',
    'Cloaking_Output_100124/Metrics/plots' )

#%% 2 significant locations: sampling rates under 60 seconds, 200 and 500 m buffer
get_scatter_reg(changes_l_nd[21], changes_l_nd[6], 
    'traj_length_km', 'dif_traj_length_km_per',
    'raw trajectory length (km)', 'change in trajectory length (%)', 
    'change in trajectory length - trajectories with sampling rates under 60 seconds',
    'Cloaking_Output_100124/Metrics/plots' )
#%%
#%% 5 significant locations: sampling rates under 60 seconds, 200 and 500 m buffer
get_scatter_reg(changes_l_nd[7], changes_l_nd[8], 
    'traj_length_km', 'dif_traj_length_km_per',
    'raw trajectory length (km)', 'change in trajectory length (%)',
    'change in trajectory length - trajectories with sampling rates under 60 seconds',
    'Cloaking_Output_100124/Metrics/plots')

#%% sampling rates over 60 seconds
#%% 2 significant locations: sampling rates over 60 seconds, 200 and 500 m buffer
get_scatter_reg(changes_l_nd[9], changes_l_nd[10], 
    'traj_length_km', 'dif_traj_length_km_per', 
    'raw trajectory length (km)', 'change in trajectory length (%)', 
    'change in trajectory length - trajectories with sampling rates over 60 seconds',
    'Cloaking_Output_100124/Metrics/plots')

#%% 5 significant locations: sampling rates over 60 seconds, 200 and 500 m buffer
get_scatter_reg(changes_l_nd[11], changes_l_nd[12], 
    'traj_length_km', 'dif_traj_length_km_per', 
    'raw trajectory length (km)', 'change in trajectory length (%)',
    'change in trajectory length - trajectories with sampling rates over 60 seconds',
    'Cloaking_Output_100124/Metrics/plots')


#%% UNDER/OVER 10 SECONDS
#%% 2 significant locations: sampling rates under 60 seconds, 200 and 500 m buffer
get_scatter_reg(changes_l_nd[13], changes_l_nd[14], 
    'traj_length_km', 'dif_traj_length_km_per', 
    'raw trajectory length (km)', 'change in trajectory length (%)', 
    'change in trajectory length - trajectories with sampling rates under 10 seconds',
    'Cloaking_Output_100124/Metrics/plots')
#%%
#%% 5 significant locations: sampling rates under 60 seconds, 200 and 500 m buffer
get_scatter_reg(changes_l_nd[15], changes_l_nd[16], 
    'traj_length_km', 'dif_traj_length_km_per', 
    'raw trajectory length (km)', 'change in trajectory length (%)',
    'change in trajectory length - trajectories with sampling rates under 10 seconds',
    'Cloaking_Output_100124/Metrics/plots')

#%% sampling rates over 60 seconds
#%% 2 significant locations: sampling rates over 60 seconds, 200 and 500 m buffer
get_scatter_reg(changes_l_nd[17], changes_l_nd[18], 
    'traj_length_km', 'dif_traj_length_km_per', 
    'raw trajectory length (km)', 'change in trajectory length (%)', 
    'change in trajectory length - trajectories with sampling rates over 10 seconds',
    'Cloaking_Output_100124/Metrics/plots' )

#%% 5 significant locations: sampling rates over 60 seconds, 200 and 500 m buffer
get_scatter_reg(changes_l_nd[19], changes_l_nd[20], 
    'traj_length_km', 'dif_traj_length_km_per',
    'raw trajectory length (km)', 'change in trajectory length (%)',
    'change in trajectory length - trajectories with sampling rates over 10 seconds',
    'Cloaking_Output_100124/Metrics/plots')




##### information loss vs trajectory points #####
#%%
get_scatter_reg(changes_l_nd[1], changes_l_nd[2], 
    'n_raw', 'informationloss_per', 'number of raw trajectory points', 
    'information loss (%)', 'information loss - same significance level',
    'Cloaking_Output_100124/Metrics/plots')

#%%
get_scatter_reg(changes_l_nd[1], changes_l_nd[3], 
    'n_raw', 'informationloss_per', 'number of raw trajectory points',
    'information loss (%)', 'information loss  - same obfuscation radius',
    'Cloaking_Output_100124/Metrics/plots' )

#%% 2 significant locations: sampling rates under 60 seconds, 200 and 500 m buffer
get_scatter_reg(changes_l_nd[21], changes_l_nd[6],
     'n_raw', 'informationloss_per', 
     'number of raw trajectory points', 'information loss (%)',
     'information loss  - trajectories with sampling rates under 60 seconds',
     'Cloaking_Output_100124/Metrics/plots')

#%% 5 significant locations: sampling rates under 60 seconds, 200 and 500 m buffer
get_scatter_reg(changes_l_nd[7], changes_l_nd[8], 
    'n_raw', 'informationloss_per', 
    'number of raw trajectory points', 'information loss (%)',
    'information loss  - trajectories with sampling rates under 60 seconds',
    'Cloaking_Output_100124/Metrics/plots' )

#%% sampling rates over 60 seconds
#%% 2 significant locations: sampling rates over 60 seconds, 200 and 500 m buffer
get_scatter_reg(changes_l_nd[9], changes_l_nd[10], 
    'n_raw', 'informationloss_per', 
    'number of raw trajectory points', 'information loss (%)', 
    'information loss  - trajectories with sampling rates over 60 seconds',
     'Cloaking_Output_100124/Metrics/plots')

#%% 5 significant locations: sampling rates over 60 seconds, 200 and 500 m buffer
get_scatter_reg(changes_l_nd[11], changes_l_nd[12], 
    'n_raw', 'informationloss_per', 
    'number of raw trajectory points', 'information loss (%)',
    'information loss  - trajectories with sampling rates over 60 seconds',
     'Cloaking_Output_100124/Metrics/plots' )

#%% UNDER/OVER 10 SECONDS
#%% 2 significant locations: sampling rates under 60 seconds, 200 and 500 m buffer
get_scatter_reg(changes_l_nd[13], changes_l_nd[14], 
    'n_raw', 'informationloss_per', 
    'number of raw trajectory points', 'information loss (%)', 
    'information loss  - trajectories with sampling rates under 10 seconds',
     'Cloaking_Output_100124/Metrics/plots' )
#%%
#%% 5 significant locations: sampling rates under 60 seconds, 200 and 500 m buffer
get_scatter_reg(changes_l_nd[15], changes_l_nd[16],
    'n_raw', 'informationloss_per', 
    'number of raw trajectory points', 'information loss (%)',
    'information loss  - trajectories with sampling rates under 10 seconds',
     'Cloaking_Output_100124/Metrics/plots' )

#%% sampling rates over 60 seconds
#%% 2 significant locations: sampling rates over 60 seconds, 200 and 500 m buffer
get_scatter_reg(changes_l_nd[17], changes_l_nd[18],
    'n_raw', 'informationloss_per', 
    'number of raw trajectory points', 'information loss (%)', 
    'information loss  - trajectories with sampling rates over 10 seconds',
     'Cloaking_Output_100124/Metrics/plots' )

#%% 5 significant locations: sampling rates over 60 seconds, 200 and 500 m buffer
get_scatter_reg(changes_l_nd[19], changes_l_nd[20], 
    'n_raw', 'informationloss_per', 
    'number of raw trajectory points', 'information loss (%)',
    'information loss  - trajectories with sampling rates over 10 seconds',
     'Cloaking_Output_100124/Metrics/plots' )












##### information loss vs trajectory length #####
#%%
get_scatter_reg(changes_l_nd[1], changes_l_nd[2], 
    'traj_length_km', 'informationloss_per', 'trajectory length (km)', 
    'information loss (%)', 'information loss - same significance level',
    'Cloaking_Output_100124/Metrics/plots')

#%%
get_scatter_reg(changes_l_nd[1], changes_l_nd[3], 
    'traj_length_km', 'informationloss_per', 'trajectory length (km)',
    'information loss (%)', 'information loss  - same obfuscation radius',
    'Cloaking_Output_100124/Metrics/plots' )

#%% 2 significant locations: sampling rates under 60 seconds, 200 and 500 m buffer
get_scatter_reg(changes_l_nd[21], changes_l_nd[6],
     'traj_length_km', 'informationloss_per', 
     'trajectory length (km)', 'information loss (%)',
     'information loss  - trajectories with sampling rates under 60 seconds',
     'Cloaking_Output_100124/Metrics/plots')

#%% 5 significant locations: sampling rates under 60 seconds, 200 and 500 m buffer
get_scatter_reg(changes_l_nd[7], changes_l_nd[8], 
    'traj_length_km', 'informationloss_per', 
    'trajectory length (km)', 'information loss (%)',
    'information loss  - trajectories with sampling rates under 60 seconds',
    'Cloaking_Output_100124/Metrics/plots' )

#%% sampling rates over 60 seconds
#%% 2 significant locations: sampling rates over 60 seconds, 200 and 500 m buffer
get_scatter_reg(changes_l_nd[9], changes_l_nd[10], 
    'traj_length_km', 'informationloss_per', 
    'trajectory length (km)', 'information loss (%)', 
    'information loss  - trajectories with sampling rates over 60 seconds',
     'Cloaking_Output_100124/Metrics/plots')

#%% 5 significant locations: sampling rates over 60 seconds, 200 and 500 m buffer
get_scatter_reg(changes_l_nd[11], changes_l_nd[12], 
    'traj_length_km', 'informationloss_per', 
    'trajectory length (km)', 'information loss (%)',
    'information loss  - trajectories with sampling rates over 60 seconds',
     'Cloaking_Output_100124/Metrics/plots' )

#%% UNDER/OVER 10 SECONDS
#%% 2 significant locations: sampling rates under 60 seconds, 200 and 500 m buffer
get_scatter_reg(changes_l_nd[13], changes_l_nd[14], 
    'traj_length_km', 'informationloss_per', 
    'trajectory length (km)', 'information loss (%)', 
    'information loss  - trajectories with sampling rates under 10 seconds',
     'Cloaking_Output_100124/Metrics/plots' )
#%%
#%% 5 significant locations: sampling rates under 60 seconds, 200 and 500 m buffer
get_scatter_reg(changes_l_nd[15], changes_l_nd[16],
    'traj_length_km', 'informationloss_per', 
    'trajectory length (km)', 'information loss (%)',
    'information loss  - trajectories with sampling rates under 10 seconds',
     'Cloaking_Output_100124/Metrics/plots' )

#%% sampling rates over 60 seconds
#%% 2 significant locations: sampling rates over 60 seconds, 200 and 500 m buffer
get_scatter_reg(changes_l_nd[17], changes_l_nd[18],
    'traj_length_km', 'informationloss_per', 
    'trajectory length (km)', 'information loss (%)', 
    'information loss  - trajectories with sampling rates over 10 seconds',
     'Cloaking_Output_100124/Metrics/plots' )

#%% 5 significant locations: sampling rates over 60 seconds, 200 and 500 m buffer
get_scatter_reg(changes_l_nd[19], changes_l_nd[20], 
    'traj_length_km', 'informationloss_per', 
    'trajectory length (km)', 'information loss (%)',
    'information loss  - trajectories with sampling rates over 10 seconds',
     'Cloaking_Output_100124/Metrics/plots' )

#%%
#%%
t = 0
for i in changes_l_nd:
    print(t)
    print(i.method.unique())
    t= t+1

#%%


#%%
##### information loss vs trajectory length #####
#%% increasing sensitivity level
get_scatter_reg(changes_l_nd[2], changes_l_nd[4], 
    'traj_length_km', 'informationloss_per', 'trajectory length (km)', 
    'information loss (%)', 'information loss - same obfuscation radius',
    'Cloaking_Output_100124/Metrics/plots')

#%% b 200
get_scatter_reg(changes_l_nd[1], changes_l_nd[3], 
    'traj_length_km', 'informationloss_per', 'trajectory length (km)', 
    'information loss (%)', 'information loss - same obfuscation radius',
    'Cloaking_Output_100124/Metrics/plots')
#%% under 60 seconds
get_scatter_reg(changes_l_nd[21], changes_l_nd[7], 
    'traj_length_km', 'informationloss_per', 'trajectory length (km)', 
    'information loss (%)', 'information loss - same obfuscation radius',
    'Cloaking_Output_100124/Metrics/plots')

#%% over 60 seconds
get_scatter_reg(changes_l_nd[9], changes_l_nd[11], 
    'traj_length_km', 'informationloss_per', 'trajectory length (km)', 
    'information loss (%)', 'information loss - same obfuscation radius',
    'Cloaking_Output_100124/Metrics/plots')

#%% under 10 seconds
get_scatter_reg(changes_l_nd[13], changes_l_nd[15], 
    'traj_length_km', 'informationloss_per', 'trajectory length (km)', 
    'information loss (%)', 'information loss - same obfuscation radius',
    'Cloaking_Output_100124/Metrics/plots')

#%% over 10 seconds
get_scatter_reg(changes_l_nd[17], changes_l_nd[19], 
    'traj_length_km', 'informationloss_per', 'trajectory length (km)', 
    'information loss (%)', 'information loss - same obfuscation radius',
    'Cloaking_Output_100124/Metrics/plots')

## b 500
#%%
get_scatter_reg(changes_l_nd[2], changes_l_nd[4], 
    'traj_length_km', 'informationloss_per', 'trajectory length (km)', 
    'information loss (%)', 'information loss - same obfuscation radius',
    'Cloaking_Output_100124/Metrics/plots')


#%% under 60
get_scatter_reg(changes_l_nd[6], changes_l_nd[8], 
    'traj_length_km', 'informationloss_per', 'trajectory length (km)', 
    'information loss (%)', 'information loss - same obfuscation radius',
    'Cloaking_Output_100124/Metrics/plots')

#%% over 60
get_scatter_reg(changes_l_nd[10], changes_l_nd[12], 
    'traj_length_km', 'informationloss_per', 'trajectory length (km)', 
    'information loss (%)', 'information loss - same obfuscation radius',
    'Cloaking_Output_100124/Metrics/plots')

#%% under 10
get_scatter_reg(changes_l_nd[14], changes_l_nd[16], 
    'traj_length_km', 'informationloss_per', 'trajectory length (km)', 
    'information loss (%)', 'information loss - same obfuscation radius',
    'Cloaking_Output_100124/Metrics/plots')

#%% over 10
get_scatter_reg(changes_l_nd[18], changes_l_nd[20], 
    'traj_length_km', 'informationloss_per', 'trajectory length (km)', 
    'information loss (%)', 'information loss - same obfuscation radius',
    'Cloaking_Output_100124/Metrics/plots')

#%%


### same sensitivity level (t5), increased obfuscation radius
##### information loss vs trajectory length #####
#%% t5
get_scatter_reg(changes_l_nd[3], changes_l_nd[4], 
    'traj_length_km', 'informationloss_per', 'trajectory length (km)', 
    'information loss (%)', 'information loss - same significance level',
    'Cloaking_Output_100124/Metrics/plots')
#%% under 60 seconds, t5
get_scatter_reg(changes_l_nd[7], changes_l_nd[8], 
    'traj_length_km', 'informationloss_per', 'trajectory length (km)', 
    'information loss (%)', 'information loss - same significance level',
    'Cloaking_Output_100124/Metrics/plots')

#%% over 60 seconds, t5
get_scatter_reg(changes_l_nd[11], changes_l_nd[12], 
    'traj_length_km', 'informationloss_per', 'trajectory length (km)', 
    'information loss (%)', 'information loss - same significance level',
    'Cloaking_Output_100124/Metrics/plots')

#%% under 10 seconds, t5
get_scatter_reg(changes_l_nd[15], changes_l_nd[16], 
    'traj_length_km', 'informationloss_per', 'trajectory length (km)', 
    'information loss (%)', 'information loss - same significance level',
    'Cloaking_Output_100124/Metrics/plots')

#%% over 10 seconds, t5
get_scatter_reg(changes_l_nd[19], changes_l_nd[20], 
    'traj_length_km', 'informationloss_per', 'trajectory length (km)', 
    'information loss (%)', 'information loss - same significance level',
    'Cloaking_Output_100124/Metrics/plots')



#%% increasing obfuscation radius t2
get_scatter_reg(changes_l_nd[1], changes_l_nd[2], 
    'traj_length_km', 'informationloss_per', 'trajectory length (km)', 
    'information loss (%)', 'information loss - same significance level',
    'Cloaking_Output_100124/Metrics/plots')

#%% under 60, t2
get_scatter_reg(changes_l_nd[6], changes_l_nd[21], 
    'traj_length_km', 'informationloss_per', 'trajectory length (km)', 
    'information loss (%)', 'information loss - same significance level',
    'Cloaking_Output_100124/Metrics/plots')
#%% over 60, t2
get_scatter_reg(changes_l_nd[9], changes_l_nd[10], 
    'traj_length_km', 'informationloss_per', 'trajectory length (km)', 
    'information loss (%)', 'information loss - same significance level',
    'Cloaking_Output_100124/Metrics/plots')

#%% under 10, t2
get_scatter_reg(changes_l_nd[13], changes_l_nd[14], 
    'traj_length_km', 'informationloss_per', 'trajectory length (km)', 
    'information loss (%)', 'information loss - same significance level',
    'Cloaking_Output_100124/Metrics/plots')
#%% over 10, t2
get_scatter_reg(changes_l_nd[17], changes_l_nd[18], 
    'traj_length_km', 'informationloss_per', 'trajectory length (km)', 
    'information loss (%)', 'information loss - same significance level',
    'Cloaking_Output_100124/Metrics/plots')