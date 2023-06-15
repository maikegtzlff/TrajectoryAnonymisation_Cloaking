#%%
t_2193.rank_5050.unique()

#%% list of user ids belonging to significant locations
t_2193_wr = t_2193.loc[~t_2193['rank_5050'].isna()]
print(t_2193_wr.uid.nunique()) # 1,140
t_2193_wr.rank_5050.unique()
#%%
t_2193_wr_u = t_2193_wr.uid.unique() # array of unique uids


#%% list of user ids with no signifcant location
t_2193_wor = t_2193.loc[t_2193['rank_5050'].isna()]
t_2193_wor.rank_5050.unique()
#%%
t_2193_wor_u = t_2193_wor.uid.unique() # array of unique uids
t_2193_wor.uid.nunique() # 1,487 = all

#%% list of users with significant location, after comparing to user id's from significant locations
t_2193_wsl = set(t_2193_wr_u) & set(t_2193_wor_u) # len = 1140
# identify uid not in list
t_2193_wor_u_f = t_2193[~t_2193['uid'].isin(t_2193_wsl)] # keeps points not in list = removes points in list, removing points without signiifcant locations
t_2193_wor_u_f.rank_5050.unique()

#%%
t_2193_wor_u_f_id = t_2193_wor_u_f.uid.unique() # array of uids without significant locations
len(t_2193_wor_u_f_id) # 347 - uid with no significant locations, to be removed from df
#%% only keep users in df that have a significant location
t_2193_sig = t_2193[t_2193['uid'].isin(t_2193_wsl)] # keeps points not in list = removes points in list
t_2193_sig.uid.nunique() # 1,140
t_2193_sig.rank_5050.unique() # ranks from 0.5 to 5, also including nan


#%% comparing 
np.array_equal(t_2193_wr.uid.nunique(), t_2193_sig.uid.nunique()) # same users kept in df as by simply removin nan ranks 

#%%
print('Comparing df with ranks nan removed to new df', t_2193_wr.equals(t_2193_sig))
print('Number of points in df with ranks nan removed: ', t_2193_wr.shape[0])
print('Number of points in new df: ', t_2193_sig.shape[0])
print('difference in number of points more in new: ', t_2193_sig.shape[0] - t_2193_wr.shape[0])
print('Number of points in original df: ', t_2193.shape[0] )
print('difference to number of points in original df: ', t_2193.shape[0] - t_2193_sig.shape[0])
print('Number of points in df without significant locations: ', t_2193_wor_u_f.shape[0])
#%% write new df to csv
t_2193_sig.to_csv('Output/Filtering/t_2193_u_sig_A_20_28_04.csv', index=False)  

