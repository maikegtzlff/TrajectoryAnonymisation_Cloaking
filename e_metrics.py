#%% import libraries
import c_mcp as mcp
import pandas as pd


#%% metric: duration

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
    P = duration_mcp_df['sum_time_0.95MCP_sec'].values
    
    # normalise duration values to be probability distributions
    P_norm = P / np.sum(P)

    # get values after cloaking
    duration_mcp_df['sum_time_0.95MCP_sec_aclked'] = np.where(duration_mcp_df['rank'] <= siglevel, 0, duration_mcp_df['sum_time_0.95MCP_sec'])
    Q = duration_mcp_df['sum_time_0.95MCP_sec_aclked'].values   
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
for i in [2,4,5,10]:
    dur_P_norm, dur_Q_norm_sigloc2 =get_duration_prob(rank_clustered_stppts, 95, i)
    duration_jsd = get_jsd(dur_P_norm, dur_Q_norm_sigloc2 )
    print(f'up to {i} significant locations cloaked: {round(duration_jsd,3)}')