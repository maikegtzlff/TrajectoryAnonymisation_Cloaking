#%% import libraries
import c_mcp as mcp
import pandas as pd


#%% metric: duration
#%% function to set duration at cloaked stop to 0 seconds

def get_duration_stop_aftercklng(cloaked_traj, clstrd_stppts):
    # input df: expecting one user
    if cloaked_traj.uid.nunique()> 1:
        raise ValueError('input df must only have one unique value for uid. \napply function to grouped (by uid) df instead')
    
    cloaked_traj['cloaking_method'] = cloaked_traj['og_cloaking_range'].str.replace(' ', '') + '_sigloc' + cloaked_traj['siglvl'].astype(str)
    
    # get list of (clustered) stops after cloaking
    l_stops_aclkng = cloaked_traj['stop_id_clustered'].unique().tolist()
    # not interested in False, drop False from list
    l_stops_aclkng = [item for item in l_stops_aclkng if item]
    #print('number of stops after cloaking', len(l_stops_aclkng))

    # set duration at cloaked stop to 0 seconds
    clstrd_stppts['cloaking_method'] = cloaked_traj['cloaking_method'].unique()[0]    # adding info on cloaking method
    clstrd_stppts['duration_s_aclkng'] = np.where(clstrd_stppts['stop_id'].isin(l_stops_aclkng), clstrd_stppts['duration_s'], 0)

    return clstrd_stppts



#%% function to get probability distribution of duration metric
'''
duration: indicates the time spent at the same location by an individual --> time spent at clusters
clusters represented by 95% MCP --> time spent at MCP
duration at cluster can be replaced by 0 according to significance level because the full MCP must be covered by the cloaking geometry
'''
def get_duration_prob(clst_gdf, mcp_level=95, siglevel=2):

    # input df: expecting one user
    if clst_gdf.uid.nunique()> 1:
        raise ValueError('input df must only have one unique value for uid. \napply function to grouped (by uid) df instead')
    
    # get duration spent at all clusters (by user)
    grouped_clusters = clst_gdf.groupby('cluster_id')
    duration_mcp = []

    for cluster_id, cluster in grouped_clusters:
        # get MCP of all clusters, not only significant onces, and info on stime spent at MCP, and stop points within MCP
        mcp_sigloc_poly = mcp.get_mcp(cluster, mcp_level)
        duration_mcp.append(mcp_sigloc_poly)
    duration_mcp_df = pd.concat(duration_mcp)

    # normalise time spent at the same location by an indvidual
    # extracing duration values from the df
    P = duration_mcp_df[f'sum_time_{mcp_level}MCP_sec'].values
    Q = duration_mcp_df[f'sum_time_aclkng_{mcp_level}MCP_sec'].values

    
    # normalise duration values to be probability distributions
    P_norm = P / np.sum(P)
    Q_norm = Q / np.sum(Q)

    return(P_norm, Q_norm)


#%% JS divergence
# https://stats.stackexchange.com/questions/483871/what-is-the-correct-way-to-implement-jensen-shannon-distance
# 23 jul 2021 by Shiva Parsa Rad
import scipy
from scipy.stats import entropy
from numpy.linalg import norm
import numpy as np

def get_jsd(P, Q):
    '''
    input values are probabilities, must be normalised
    '''
    _P = P / norm(P, ord=1)
    _Q = Q / norm(Q, ord=1)
    _M = 0.5 * (_P + _Q)
    return 0.5 * (entropy(_P, _M) + entropy(_Q, _M))

#%% 
def get_duration_jsd(cloaked_traj, clstrd_stppts): #, mcp_level=95, siglevel=2):

    # input df: expecting one user
    if cloaked_traj.uid.nunique()> 1:
        raise ValueError('input df must only have one unique value for uid. \napply function to grouped (by uid) df instead')
    
    clstrd_stppts_clkd = get_duration_stop_aftercklng(cloaked_traj, clstrd_stppts)

    # get duration probability
    # get mcp_level and siglevel as input
    mcp_level = cloaked_traj.u_mcp_level.unique()[0]
    siglevel = cloaked_traj.siglvl.unique()[0]

    P_norm, Q_norm = get_duration_prob(clstrd_stppts_clkd, mcp_level=mcp_level, siglevel=siglevel)

    duration_jsd = get_jsd(P_norm, Q_norm)

    return duration_jsd # returns JSD value

#%% test function
reload(mcp)
get_duration_jsd(test, rank_clustered_stppts) # how to store jsd