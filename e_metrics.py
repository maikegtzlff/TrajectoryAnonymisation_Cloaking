#%% import libraries
import c_mcp as mcp
import pandas as pd


#%% metric: duration

#%% function to get probability distribution of duration metric
'''
duration: indicates the time spent at the same location by an individual --> time spent at clusters
clusters represented by 95% MCP --> time spent at MCP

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
