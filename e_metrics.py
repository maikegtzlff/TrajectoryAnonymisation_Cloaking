#%% import libraries
import c_mcp as mcp
import pandas as pd

#%% i-rank and G-rank: visitation frequency of top X locations for either all users or an indvidual
# top 100 lpocations fo all users (G-rank)








#%% function to set duration at cloaked stop to 0 seconds
def get_duration_stop_aftercklng(cloaked_traj, clstrd_stppts):
    # input df: expecting one user
    if cloaked_traj.uid.nunique()> 1:
        raise ValueError('input df must only have one unique value for uid. \napply function to grouped (by uid) df instead')
    
    cloaked_traj['cloaking_method'] = cloaked_traj['og_cloaking_range'].str.replace(' ', '') + '_sigloc' + cloaked_traj['siglvl'].astype(str)
    
    # get list of (clustered) stops after cloaking
    l_stops_aclkng = cloaked_traj['stop_id_clustered'].dropna().unique().tolist()
    #print('number of stops after cloaking', len(l_stops_aclkng))

    # set duration at cloaked stop to 0 seconds
    clstrd_stppts['cloaking_method'] = cloaked_traj['cloaking_method'].unique()[0]    # adding info on cloaking method
    clstrd_stppts['duration_s_aclkng'] = np.where(clstrd_stppts['stop_id'].isin(l_stops_aclkng), clstrd_stppts['duration_s'], 0)


    # LocNum metric
    # get date
    clstrd_stppts['date'] = clstrd_stppts['start_time'].dt.date
    # keep cluster id if stop is present after cloaking
    clstrd_stppts['cluster_id_aclkng'] = np.where(clstrd_stppts['stop_id'].isin(l_stops_aclkng), clstrd_stppts['cluster_id'], np.nan) # nan  not counted by nunique(), also, no nan present before cloaking

    LocNum_before = clstrd_stppts.groupby('date')['cluster_id'].nunique().reset_index() # number of clusters by date
    LocNum_after = clstrd_stppts.groupby('date')['cluster_id_aclkng'].nunique().reset_index() # number of clusters by date
    # join based on date. left join so that all dates are kept. Cluster_id after cloaking should have nans where no cluster is left after cloaking
    LocNum = LocNum_before.merge(LocNum_after, on = 'date', how='left')
    # replace nan with 0 
    LocNum['cluster_id_aclkng'] = LocNum['cluster_id_aclkng'].fillna(0) # ready to get values for probability distribution


    # i-rank metric: top 10 locations for an indvidual (i-rank)
    irank_before = clstrd_stppts.groupby(['cluster_id'])['stop_id'].nunique().reset_index().sort_values(by='stop_id', ascending=False).head(10)
    # i-rank relating to same top 10 locations
    # where cluster_id is 0
    clstrd_stppts['stop_id_aclkng'] = np.where(clstrd_stppts['stop_id'].isin(l_stops_aclkng), clstrd_stppts['stop_id'], np.nan) # nan  not counted by nunique()
    # count frequencies after cloaking
    irank_after_all = clstrd_stppts.groupby(['cluster_id'])['stop_id_aclkng'].nunique().reset_index()
    # match these frequency counts to the previously identfied top ten cluster, based on 
    irank_sametop10 = irank_before.merge(irank_after_all, on = 'cluster_id', how='left')

    # i-rank realting to new top 10 locations
    irank_after_newtop10 = clstrd_stppts.groupby(['cluster_id'])['stop_id_aclkng'].nunique().reset_index().sort_values(by='stop_id_aclkng', ascending=False).head(10)


    return clstrd_stppts, LocNum, irank_sametop10, irank_after_newtop10

#%%
def get_prob_values(df, column_before, column_after, df2=None):

    # normalise time spent at the same location by an indvidual
    # extracing duration values from the df
    P = df[column_before].values
    if df2 is None:
        Q = df[column_after].values
    else:
        Q = df2[column_after].values

    
    # normalise duration values to be probability distributions
    P_norm = P / np.sum(P)
    Q_norm = Q / np.sum(Q)

    return(P_norm, Q_norm)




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
    P_norm, Q_norm = get_prob_values(duration_mcp_df, f'sum_time_{mcp_level}MCP_sec', f'sum_time_aclkng_{mcp_level}MCP_sec')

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
def get_metric_jsd(cloaked_traj, clstrd_stppts): #, mcp_level=95, siglevel=2):

    # input df: expecting one user
    if cloaked_traj.uid.nunique()> 1:
        raise ValueError('input df must only have one unique value for uid. \napply function to grouped (by uid) df instead')
    
    clstrd_stppts_clkd, LocNum, irank_sametop10, irank_after_newtop10 = get_duration_stop_aftercklng(cloaked_traj, clstrd_stppts)

    # get duration probability
    # get mcp_level and siglevel as input
    mcp_level = cloaked_traj.u_mcp_level.unique()[0]
    siglevel = cloaked_traj.siglvl.unique()[0]

    # p and q normalised for duration
    P_norm, Q_norm = get_duration_prob(clstrd_stppts_clkd, mcp_level=mcp_level, siglevel=siglevel)
    duration_jsd = get_jsd(P_norm, Q_norm)

    # get p and q normalised for loc num --> different column: cluster_id and cluster_id_aclkng
    P_norm, Q_norm = get_prob_values(LocNum, 'cluster_id', 'cluster_id_aclkng')
    LocNum_jsd = get_jsd(P_norm, Q_norm)

    # get p and q normalised for irank (same top 10 loc)
    P_norm, Q_norm = get_prob_values(irank_sametop10, 'stop_id', 'stop_id_aclkng')
    irank_sametop10_jsd = get_jsd(P_norm, Q_norm)

    # get p and q normalised for irank (new top 10 loc after cloaking)
    P_norm, Q_norm = get_prob_values(irank_sametop10, 'stop_id', 'stop_id_aclkng', irank_after_newtop10)
    irank_newtop10_jsd = get_jsd(P_norm, Q_norm)


    return duration_jsd, LocNum_jsd, irank_sametop10_jsd, irank_newtop10_jsd

