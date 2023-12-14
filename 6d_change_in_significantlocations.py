
#%% import packages and set working directory
import os
import numpy as np
import pandas as pd 
import geopandas as gpd

# set wd
os.chdir('H:/DataProcessing/MovementAnonymisation/Output_041223/trajectories')
#os.chdir('/Users/maikegatzlaff/Desktop/trajectories')
#%%
#%%# load data
sigloc_stop_segments = pd.read_csv('Output_reclustering/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg_stops_reclustered_workhome_ranked.csv')

# add datetime
sigloc_stop_segments['datetime_akl_tz_dt'] = pd.to_datetime(sigloc_stop_segments['datetime_akl_tz']) 
print('currently no timezone assigned? ', sigloc_stop_segments['datetime_akl_tz_dt'].dt.tz)
sigloc_stop_segments['datetime_akl_tz_dt'] = sigloc_stop_segments['datetime_akl_tz_dt'].dt.tz_convert('Pacific/Auckland')
print('currently no timezone assigned? ', sigloc_stop_segments['datetime_akl_tz_dt'].dt.tz)
print(sigloc_stop_segments.dtypes)

sigloc_stop_segments.head()

#%%
print(len(sigloc_stop_segments))
print(sigloc_stop_segments.uid.nunique())
print(sigloc_stop_segments.tid.nunique())

#%% look at significant locations after re-clustering / based on cloaked_t2_b200
print(sigloc_stop_segments.rank_5050_round_down.unique())
sigloc_cloaked_t2_b200 = sigloc_stop_segments[sigloc_stop_segments['rank_5050_round_down'] <= 5] # rank 0?
print(len(sigloc_cloaked_t2_b200) == sigloc_cloaked_t2_b200.point_id.nunique())
print(len(sigloc_cloaked_t2_b200))
print(sigloc_cloaked_t2_b200.uid.nunique())
print(sigloc_cloaked_t2_b200.tid.nunique())
print(sigloc_cloaked_t2_b200.rank_5050_round_down.unique())
sigloc_cloaked_t2_b200

#%%
sigloc_cloaked_t2_b200.to_csv('compare_siglocations/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg_stops_reclustered_sigloc.csv', index=False)  





#%% look at significant locations before anonymisation
sigloc_nf = pd.read_csv('trajectories_with_sigloc/A_1_8_03_top100_ftdf_150kmh_nf_d_sigloc.csv')
#%% look at top 5 locations
print(sigloc_nf.rank_5050_round_down.unique())
sigloc_raw = sigloc_nf[sigloc_nf['rank_5050_round_down'] <= 5] # rank 0?
print(len(sigloc_raw) == sigloc_raw.point_id_u.nunique())
print(len(sigloc_raw))
print(sigloc_raw.uid.nunique())
print(sigloc_raw.tid.nunique())
print(sigloc_raw.rank_5050_round_down.unique())
sigloc_raw

#%%
sigloc_raw.to_csv('compare_siglocations/A_1_8_03_top100_ftdf_150kmh_noisefiltered_rg_stops_clustered_sigloc.csv', index=False) 


#%% RAND INDEX
from sklearn.metrics.cluster import adjusted_rand_score
adjusted_rand_score(list(sigloc_cloaked_t2_b200['cluster_id_1']), list(sigloc_cloaked_t2_b200['cluster_id'])) # 1
# rand index is 1 (perfect agreement), because clusters of stops have not changed
# ranking has changed, but ranking is not taken into account

#%% rand index manually
# http://computing4all.com/courses/introductory-data-science/lessons/evaluation-of-clustering-results/
import numpy as np
from sklearn.cluster import KMeans
def RandIndex(result, gt):
    TP=0
    TN=0
    FP=0
    FN=0
    
    for i in range(0, len(result)-1):
        for j in range(i+1, len(result)):
            if ( result[i]==result[j]):
                # Positive pair
                if (gt[i]==gt[j]):
                    #True
                    TP=TP+1
                else: #False
                    FP=FP+1
            else: # Negative pair
                if (gt[i]==gt[j]): # False
                    FN=FN+1
                else: # True 
                    TN=TN+1
    
    RI= (TP+TN)/(TP+TN+FP+FN)

    # based on Nergiz et al. 2008: calculate accuracy, precision, and recall
    accuracy = RI
    precision = TP/(TP+FP)
    recall = TP/(TP+FN)

    ri_df = pd.DataFrame(data = {'RI_accuracy': [accuracy], 'precision': [precision], 'recall':[recall]})
    return(ri_df)


#%% test that clusters are the same
c_ri = RandIndex(list(sigloc_cloaked_t2_b200['cluster_id_1']), list(sigloc_cloaked_t2_b200['cluster_id'])) # 1 same as using from sklearn.metrics.cluster import adjusted_rand_score, a lot slower
c_ri
#%% interested in changes in cluster, not in specific points
# drop cluster_id duplicates

#%% look at changes in cluster ranking = change in significance
csigloc = sigloc_cloaked_t2_b200[['point_id', 'rank_5050_round_down_1', 'rank_5050_round_down']]
csigloc['rank_change'] = csigloc['rank_5050_round_down_1'] == csigloc['rank_5050_round_down']
print(csigloc['rank_change'].unique())
#%% look at clusters that stayed at the same significane level
csigloc_true = csigloc.loc[csigloc['rank_change'] ==True]
print(csigloc_true['rank_5050_round_down'].unique()) # significane level 2
csigloc_true
#%% look at clusters where the signficance level has changed
csigloc_false = csigloc.loc[csigloc['rank_change'] ==False]
print(csigloc_false['rank_5050_round_down_1'].unique())
print(csigloc_false['rank_5050_round_down'].unique())
csigloc_false['rank_diff'] = csigloc_false['rank_5050_round_down_1'] - csigloc['rank_5050_round_down']
print(csigloc_false['rank_diff'].unique())

csigloc_false




#%% cound clusters by user
sigloc_cloaked_t2_b200.head()
#%%
print(sigloc_cloaked_t2_b200['cluster_id_1'].nunique()) # 593
print(sigloc_cloaked_t2_b200['cluster_id'].nunique()) # 593
#%%
n_u_cluster = sigloc_cloaked_t2_b200.groupby('uid')[['cluster_id_1','cluster_id']].nunique().reset_index() # same number of clusters before and after...
n_u_cluster.rename(columns={'cluster_id_1':'n_u_cluster_before', 'cluster_id':'n_u_cluster_after'}, inplace=True)
n_u_cluster['anonym_method'] = 'Cloaking_2SigLoc_200mBuffer'
n_u_cluster

#%% look at records with more than 5 clusters
n_u_cluster

#%% get rand index and other metrics on cluster deviation
e_l = []
for i in sigloc_cloaked_t2_b200['uid'].unique():
    print(i)
    # subset data by user
    u = sigloc_cloaked_t2_b200.loc[sigloc_cloaked_t2_b200['uid'] == i]
    c_ri = RandIndex(list(u['cluster_id_1']), list(u['cluster_id'])) # 1 same as using from sklearn.metrics.cluster import adjusted_rand_score, a lot slower
    c_ri['uid'] = i

    #c_ri_l = c_ri.values.tolist()

    e_l.append(c_ri)

e_l_df = pd.concat(e_l)

#%%
print('accuracy: ', e_l_df.RI_accuracy.unique())
print('precision: ', e_l_df.precision.unique())
print('recall: ', e_l_df.recall.unique())

e_l_df
#%%
c_info = n_u_cluster.merge(e_l_df)
c_info