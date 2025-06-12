#%% look at data
# look at info exported here
# (1d) export to parquet in case this info is needed later
#    u = cloaked_traj.uid.unique()[0]
#    duration_mcp_df.to_parquet(f'{opath}duration/{u}_duration_c{ci}.parquet')
#    LocNum.to_parquet(f'{opath}LocNum/{u}_LocNum_c{ci}.parquet')
#    irank_after_newtop10.to_parquet(f'{opath}irank/{u}_irank_{ci}.parquet')
u6_c2_duration = gpd.read_parquet('E:/data/output/Geolife/cloakedTrajectory/info_jsd_siglvl2_range(200,301)_95mcp/duration/6_duration_c2.parquet')
u6_c2_duration
#%%
print('JSD duration: time spent at different clusters')
print(f'user 6 has {u6_c2_duration.cluster_id.nunique()} different clusters - this is what the probability distribution is based on')

#%% by hand
distance.jensenshannon(np.array([3,0,1,0,1]), np.array([5,0,0,0,0]))** 2 # scipy JS distance is the squareoot of JS divergence, hence **2 to get JS Divergence
# jsd 0.16

#%% same not by hand
input_values = u6_c2_duration['sum_time_sec'].values
q_distribution, base = np.histogram(input_values, bins=[0, 3601, 7201, 10801, 14401, 18000])
print(q_distribution)
# bins are not of interest here because they were given as inputs
print(base[:-1])# upper bin value is of interest though
#%%
# get distributions
q_distribution, base = np.histogram(u6_c2_duration['sum_time_sec'].values, bins=[0, 3601, 7201, 10801, 14401, 18000])
p_distribution, base = np.histogram(u6_c2_duration['sum_time_aclkng_sec'].values, bins=[0, 3601, 7201, 10801, 14401, 18000])

print(f'distribution before cloaking: {q_distribution}')
print(f'distribution after cloaking: {p_distribution}')

# normalise distribution - not properly normalised, adss to more than 1

Q_norm = q_distribution / q_distribution.sum()
print(f'normalised distribution before cloaking: {Q_norm}')
P_norm = p_distribution / p_distribution.sum()
print(f'normalised distribution before cloaking: {P_norm}')

# get JS divergence
# input not normalised, because JS function normalises before calcualting JS
distance.jensenshannon(Q_norm, P_norm)** 2 # scipy JS distance is the squareoot of JS divergence, hence **2 to get JS Divergence
# 0.16389659003355966 same as if not normalised

#%% dynamic bins
n_bins = 5
min_v = 0
max_v = u6_c2_duration['sum_time_sec'].max()
q_distribution, base = np.histogram(u6_c2_duration['sum_time_sec'].values,
                                    np.arange(min_v, max_v, float(max_v-min_v)/n_bins))
print(f'distribution before cloaking: {q_distribution}')
print(base)
# use same base for values after cloaking
p_distribution, p_base = np.histogram(u6_c2_duration['sum_time_aclkng_sec'].values,bins = base)
print(f'distribution before cloaking: {p_distribution}')
print(p_base)

# get JS divergence
distance.jensenshannon(q_distribution, p_distribution)** 2 # scipy JS distance is the squareoot of JS divergence, hence **2 to get JS Divergence
# different result, because bins are different: 0.096 vs 0.163

###################################
#%%
from scipy.spatial import distance
import numpy as np

def get_jsdivergence(df, column_before, column_after):
    # input df: expecting one user
    # if df.uid.nunique()> 1:
    #    raise ValueError('input df must only have one unique value for uid. \napply function to grouped (by uid) df instead')
    
    # get probability distributions before and after cloaking
    P_norm = df[column_before].value_counts(normalize=True).values
    Q_norm = df[column_after].value_counts(normalize=True).values

    print('P: ',df[column_before].value_counts(normalize=False).values)
    print('P_norm:', P_norm)
    print('Q: ', df[column_after].value_counts(normalize=False).values)
    print('Q_norm:', Q_norm)
    
    # make sure arrays are the same length to calculate JSD
    # fixing ValueError: operands could not be broadcast together with shapes (5,) (2,) 
    if len(Q_norm) != len(P_norm) and len(Q_norm) != 1:
        print('Q_norm array does not have the same length as P_norm AND is not [1]. Must fill with 0s to calculated JSD.')
        Q_norm = np.pad(Q_norm, (0, len(P_norm) - len(Q_norm)), 'constant')
        print('updated Q_norm:', Q_norm)

    # normalising prior to JS divergence does not make a difference, as scipy function normalises
    return (distance.jensenshannon(P_norm, Q_norm))** 2 # scipy JS distance is the squareoot of JS divergence, hence **2 to get JS Divergence


#%% calculate metrics to base distirbutions on 
import c_mcp as mcp
import pandas as pd
import numpy as np

def get_jsd_metrics(cloaked_traj, clstrd_stppts, mcp_level = 95, opath ='E:/data/output/Geolife/cloakedTrajectory/info_jsd_siglvl2_range(200,301)_95mcp/', ci=0):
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

    # (1d) export to parquet in case this info is needed later
    u = cloaked_traj.uid.unique()[0]
    duration_mcp_df.to_parquet(f'{opath}duration/{u}_duration_c{ci}.parquet')
    LocNum.to_parquet(f'{opath}LocNum/{u}_LocNum_c{ci}.parquet')
    irank_after_newtop10.to_parquet(f'{opath}irank/{u}_irank_{ci}.parquet')
    


    # (2) caculate JS divergence
    print('duration_jsd')
    duration_jsd = get_jsdivergence(duration_mcp_df, 'sum_time_sec', 'sum_time_aclkng_sec')
    print('duration_jsd:', duration_jsd)
    print()

    print('LocNum_jsd')
    LocNum_jsd = get_jsdivergence(LocNum, 'LocNum', 'LocNum_aclkng')
    print('LocNum_jsd:', LocNum_jsd)
    print()

    print('irank_newtop10_jsd')
    irank_newtop10_jsd = get_jsdivergence(irank_after_newtop10, 'freq_stop', 'freq_stop_aclkng')
    print('irank_newtop10_jsd:', irank_newtop10_jsd)
    print()

    return duration_jsd, LocNum_jsd, irank_newtop10_jsd

#%% test function ############
duration_jsd, LocNum_jsd, irank_newtop10_jsd =  get_jsd_metrics(u6_ci, u6_rank_clustered_stppts_u, mcp_level = 95)

#%%
#user 6, 3th cloaking iteration
#duration_jsd
P_norm = np.array([0.2, 0.2, 0.2, 0.2, 0.2])
Q_norm = np.array([0.8, 0.2])

# The Jensen-Shannon divergence expects both input arrays to have the same shape because it performs element-wise operations on them.
#(distance.jensenshannon(np.array([0.2, 0.2, 0.2, 0.2, 0.2]), np.array([0.8, 0.2])))** 2 # scipy JS distance is the squareoot of JS divergence, hence **2 to get JS Divergence

if len(Q_norm) != len(P_norm) and len(Q_norm) != 1:
    print('Q_norm array does not have the same length as P_norm AND is not [1]. Must fill with 0s to calculated JSD.')
    Q_norm = np.pad(Q_norm, (0, len(P_norm) - len(Q_norm)), 'constant')
    print('updated Q_norm:', Q_norm)

(distance.jensenshannon(P_norm, Q_norm))** 2 # scipy JS distance is the squareoot of JS divergence, hence **2 to get JS Divergence


#%%
from scipy.spatial import distance
import numpy as np
# match  in length by padding with zeros
P_norm = np.array([0.2, 0.2, 0.2, 0.2, 0.2])
Q_norm = np.array([0.8, 0.2])
# can get JSD by filling array with 0 to match length of P_norm
# not if array is 1 and of length 1
Q_norm_padded = np.pad(Q_norm, (0, len(P_norm) - len(Q_norm)), 'constant')
print(Q_norm_padded)
(distance.jensenshannon(P_norm, Q_norm_padded))** 2 # scipy JS distance is the squareoot of JS divergence, hence **2 to get JS Divergence


#%% why does this work though? - array also have different length
P_norm= np.array([0.2, 0.2, 0.2, 0.2 ,0.2])
Q_norm= np.array([1.])
(distance.jensenshannon(P_norm, Q_norm))** 2 # scipy JS distance is the squareoot of JS divergence, hence **2 to get JS Divergence
#%%
#scipy\spatial\distance.py:1263, in jensenshannon(p, q, base, axis, keepdims)
# p = p / np.sum(p, axis=axis, keepdims=True)
# q = q / np.sum(q, axis=axis, keepdims=True)
# m = (p + q) / 2.0
# left = rel_entr(p, m)
# right = rel_entr(q, m)
p = P_norm / np.sum(P_norm, axis=0, keepdims=True)
print(P_norm)
print(p)

q = np.array([0.8, 0.2]) / np.sum(np.array([0.8, 0.2]), axis=0, keepdims=True)
print(np.array([0.8, 0.2]))
print(q)

m = (p + q) / 2.0
print(m)
############
#%% recalculate for all cloaked iterations of user 6
import geopandas as gpd
geolife_rank_clustered_stppts_u = gpd.read_parquet('E:/data/output/Geolife/rank_clustered_stppts.parquet')
u6_rank_clustered_stppts_u = geolife_rank_clustered_stppts_u[geolife_rank_clustered_stppts_u['uid']=='6']

for i in range(2,28):
    print(f'user 6, {i}th cloaking iteration')
    
    u6_ci = gpd.read_parquet(f'E:/data/output/Geolife/cloakedTrajectory/siglvl2_range(200,301)_95mcp/clkd_traj_siglvl2_range(200,301)_95mcp_{i}.parquet')
    u6_ci = u6_ci[u6_ci['uid']==6]

    if i in [2,4,5,8,17,18,23,24,27]:
        print('JSD had NaN previously')

    duration_jsd, LocNum_jsd, irank_newtop10_jsd =  get_jsd_metrics(u6_ci, u6_rank_clustered_stppts_u, ci=i)

#%% look at data underlying the distirbution frequencies
# iteration 2: all cloaked
# iteration3: not all cloaked
jsdpath = 'E:/data/output/Geolife/cloakedTrajectory/info_jsd_siglvl2_range(200,301)_95mcp/'
duration_s1allcloaked_c2 = gpd.read_parquet(f'{jsdpath}duration/6_duration_c2.parquet')
duration_s2_c3 = gpd.read_parquet(f'{jsdpath}duration/6_duration_c3.parquet')




###############################
#%% JSD metric final 2.0
duration_s1allcloaked_c2['test'] = duration_s1allcloaked_c2.sum_time_sec/duration_s1allcloaked_c2.sum_time_sec.sum()
duration_s1allcloaked_c2
#%%
import matplotlib.pyplot as plt

H, edges = np.histogram(duration_s1allcloaked_c2.sum_time_sec, bins=5)
plt.figure(figsize=(10, 4))
ax = plt.subplot(111)
ax.bar(edges[:-1], H / float(sum(H)), width=edges[1] - edges[0])
ax.set_xlabel("time spent at location (sec)")
ax.set_ylabel("Probability of ...")
ax.minorticks_on()
plt.show()