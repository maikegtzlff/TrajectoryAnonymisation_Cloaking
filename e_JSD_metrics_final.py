#%%
def get_jsdivergence(df, column_before, column_after):
    from scipy.spatial import distance

    # input df: expecting one user
    #if df.uid.nunique()> 1:
    #    raise ValueError('input df must only have one unique value for uid. \napply function to grouped (by uid) df instead')
    
    # get probability distributions before and after cloaking
    P_norm = df[column_before].value_counts(normalize=True).values
    Q_norm = df[column_after].value_counts(normalize=True).values

    print(P_norm)
    print(Q_norm)
    # normalising prior to JS divergence does not make a difference, as scipy function normalises
    return (distance.jensenshannon(P_norm, Q_norm))** 2 # scipy JS distance is the squareoot of JS divergence, hence **2 to get JS Divergence


#%% calculate metrics to base distirbutions on 
import c_mcp as mcp
import pandas as pd
import numpy as np

def get_jsd_metrics(cloaked_traj, clstrd_stppts, mcp_level = 95):
    # input df: expecting one user
    if cloaked_traj.uid.nunique()> 1:
        raise ValueError('input df must only have one unique value for uid. \napply function to grouped (by uid) df instead')
    
    cloaked_traj['cloaking_method'] = cloaked_traj['og_cloaking_range'].str.replace(' ', '') + '_sigloc' + cloaked_traj['siglvl'].astype(str)
    
    # get list of (clustered) stops after cloaking
    l_stops_aclkng = cloaked_traj['stop_id_clustered'].dropna().unique().tolist()
    #print('number of stops after cloaking', len(l_stops_aclkng))

    # (1) get info needed for JSD
    # (1a) duration metric
    '''
    duration: indicates the time spent at the same location by an individual --> time spent at clusters
    clusters represented by 95% MCP --> time spent at MCP
    duration at cluster can be replaced by 0 according to significance level because the full MCP must be covered by the cloaking geometry
    '''
    # set duration at cloaked stop to 0 seconds
    clstrd_stppts['cloaking_method'] = cloaked_traj['cloaking_method'].unique()[0] # adding info on cloaking method
    clstrd_stppts['duration_s_aclkng'] = np.where(clstrd_stppts['stop_id'].isin(l_stops_aclkng), clstrd_stppts['duration_s'], 0)
    # get duration spent at all clusters (by user)
    grouped_clusters = clstrd_stppts.groupby('cluster_id')
    duration_mcp = []

    for cluster_id, cluster in grouped_clusters:
        # get MCP of all clusters, not only significant onces, and info on time spent at MCP, and stop points within MCP
        mcp_sigloc_poly = mcp.get_mcp(cluster, mcp_level)
        duration_mcp.append(mcp_sigloc_poly)
    duration_mcp_df = pd.concat(duration_mcp)
    duration_mcp_df.rename(columns={col: col.replace('_0.95MCP', '').replace('_95MCP', '') 
                   if '_95MCP' in col or '_0.95MCP' in col else col 
                   for col in duration_mcp_df.columns}, inplace=True)


    # (1b) LocNum metric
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
    LocNum.rename(columns={'cluster_id': 'LocNum', 'cluster_id_aclkng': 'LocNum_aclkng'}, inplace=True)


    # (1c) i-rank metric: top 10 locations for an indvidual (i-rank)
    irank_before = clstrd_stppts.groupby(['cluster_id'])['stop_id'].nunique().reset_index().sort_values(by='stop_id', ascending=False).head(10)
    # i-rank relating to same top 10 locations
    # where cluster_id is 0
    clstrd_stppts['stop_id_aclkng'] = np.where(clstrd_stppts['stop_id'].isin(l_stops_aclkng), clstrd_stppts['stop_id'], np.nan) # nan  not counted by nunique()
    # count frequencies after cloaking
    #irank_after_all = clstrd_stppts.groupby(['cluster_id'])['stop_id_aclkng'].nunique().reset_index()
    # i-rank realting to new top 10 locations
    irank_after_newtop10 = clstrd_stppts.groupby(['cluster_id'])['stop_id_aclkng'].nunique().reset_index().sort_values(by='stop_id_aclkng', ascending=False).head(10)
    # match these frequency counts to the previously identfied top ten cluster, based on 
    irank_after_newtop10 = irank_before.merge(irank_after_newtop10, on = 'cluster_id', how='left')
    irank_after_newtop10.rename(columns={'stop_id': 'freq_stop', 'stop_id_aclkng': 'freq_stop_aclkng'}, inplace=True)

    # (1d) export to parquet incase this info is needed later
    #duration_mcp_df, LocNum, irank_after_newtop10



    # (2) caculate JS divergence
    duration_jsd = get_jsdivergence(duration_mcp_df, 'sum_time_sec', 'sum_time_aclkng_sec')
    LocNum_jsd = get_jsdivergence(LocNum, 'LocNum', 'LocNum_aclkng')
    irank_newtop10_jsd = get_jsdivergence(irank_after_newtop10, 'freq_stop', 'freq_stop_aclkng')

    return duration_jsd, LocNum_jsd, irank_newtop10_jsd

#%% test function
duration_jsd, LocNum_jsd, irank_newtop10_jsd =  get_jsd_metrics(u6_ci, u6_rank_clustered_stppts_u, mcp_level = 95)


