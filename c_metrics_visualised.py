#%% combine information of different cloaking methods
#########

#%% information loss
# cloaked_t_il # r10, range 100 to 150
# concat cloaked_t_il so that all 'cloaking methods' and repetition are in one df
t_cloaked_95mcp_r100150_il_repeated10 = pd.concat(cloaked_t_il)
#%% export
t_cloaked_95mcp_r100150_il_repeated10.to_parquet('E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/after10r/metrics/t_cloaked_95mcp_r100150_il_repeated10.parquet', engine='fastparquet')


#%% function for boxplot - one cloaking method
import seaborn as sns
import matplotlib.pyplot as plt


def get_boxplot_metrics(df_metrics, umetric, m_ylabel, saveplot = False, pltname = 'output', opath = 'E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/boxplots_metrics', routliers=False):
    ####
    # df: concated df of all cloaking methods
    # umetric: column of interest as str , i.e., 'percentage_pts_lst
    # m_ylabel: label for y axis , i.e. 'information loss (%) by user'
    ####

    # boxplot style
    plt.style.use('ggplot')
    sns.set(style='whitegrid')
    plt.figure(figsize=(8, 6)) 
    
    sns.boxplot(x='og_cloakingRange', y=umetric, hue= 'sigLoc_int', data=df_metrics)

    plt.xlabel('Cloaking radius (m)')
    plt.ylabel(m_ylabel)
    plt.legend(title = 'level of significance cloaked', bbox_to_anchor=(1.05, 1.0), loc='upper left')

    if routliers == True:
        plt.ylim(0,100)

    if saveplot == True:
        r = df_metrics['repetition'].max() + 1
        plt.savefig(f'{opath}/{pltname}.png', dpi=300, transparent=True, bbox_inches='tight')
    
    plt.show()

#%%
get_boxplot_metrics(t_cloaked_95mcp_r100150_il_repeated10, 'percentage_pts_lst', 'information loss (%) by user', True, 't_cloaked_95mcp_r100150_il_repeated10')
    

#%% load information loss for other cloaking methods - range 200 to 300
%%time
# Specify the directory containing the CSV files
folder_path = 'output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/after50r/metrics_50r_range200300/InformationLoss'



# List to store the DataFrames
t_cloaked_95mcp_r200300_il_repeated50_l = []

# Iterate over all files in the directory
for filename in os.listdir(folder_path):
    if filename.endswith('.parquet'):
        # Create the full file path
        file_path = os.path.join(folder_path, filename)
        # Load the Parquet file into a DataFrame and append to the list
        df = pd.read_parquet(file_path)
        t_cloaked_95mcp_r200300_il_repeated50_l.append(df)

print(len(t_cloaked_95mcp_r200300_il_repeated50_l))
t_cloaked_95mcp_r200300_il_repeated50 = pd.concat(t_cloaked_95mcp_r200300_il_repeated50_l)
t_cloaked_95mcp_r200300_il_repeated50.head() # no info on 'og_cloakingRange'
#%% split into separate columns based on _
t_cloaked_95mcp_r200300_il_repeated50[['sigLoc', 'og_cloakingRange']] = t_cloaked_95mcp_r200300_il_repeated50['cloaking_method'].str.split('_', expand=True)
t_cloaked_95mcp_r200300_il_repeated50['sigLoc_int'] = t_cloaked_95mcp_r200300_il_repeated50['sigLoc'].str.split('sigLoc').str[0].astype(int)
t_cloaked_95mcp_r200300_il_repeated50.reset_index(inplace=True, drop=True)
t_cloaked_95mcp_r200300_il_repeated50.head()

#%% concat df of different cloaking methods
print(t_cloaked_95mcp_r200300_il_repeated50.columns)
print(t_cloaked_95mcp_r100150_il_repeated10.columns)
t_cloaked_95mcp_r100150_il_repeated10.columns.equals(t_cloaked_95mcp_r200300_il_repeated50.columns)
il_t_cloaked_95mcp = pd.concat([t_cloaked_95mcp_r100150_il_repeated10, t_cloaked_95mcp_r200300_il_repeated50])

print(il_t_cloaked_95mcp.og_cloakingRange.unique())
il_t_cloaked_95mcp.head()

#%% boxplot
get_boxplot_metrics(il_t_cloaked_95mcp, 'percentage_pts_lst', 'information loss (%) by user', True, 'il_t_cloaked_95mcp_r100150_r200300')


#%% radius of gyration

def get_data_metrics(folder_path):
    
    # List to store the DataFrames
    metric_l = []
    
    # Iterate over all files in the directory
    for filename in os.listdir(folder_path):
        if filename.endswith('.parquet'):
            # Create the full file path
            file_path = os.path.join(folder_path, filename)
            # Load the Parquet file into a DataFrame and append to the list
            df = pd.read_parquet(file_path)
            metric_l.append(df)

    print(len(metric_l))
    metric_df = pd.concat(metric_l)
    # split into separate columns based on _
    metric_df[['sigLoc', 'og_cloakingRange']] = metric_df['cloaking_method'].str.split('_', expand=True)
    metric_df['sigLoc_int'] = metric_df['sigLoc'].str.split('sigLoc').str[0].astype(int)
    metric_df.reset_index(inplace=True, drop=True)
    return(metric_df) 

#%% get radius of gyration for cloaking at range 200 to 300
t_cloaked_95mcp_r200300_RoG_repeated50 = get_data_metrics('output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/after50r/metrics_50r_range200300/RoG')


#%% prep RoG df of cloaking range 100 to 150
t_cloaked_95mcp_r100150_RoG_repeated10 = pd.concat(cloaked_t_rog)
# split into separate columns based on _
t_cloaked_95mcp_r100150_RoG_repeated10[['sigLoc', 'og_cloakingRange']] = t_cloaked_95mcp_r100150_RoG_repeated10['cloaking_method'].str.split('_', expand=True)
t_cloaked_95mcp_r100150_RoG_repeated10['sigLoc_int'] = t_cloaked_95mcp_r100150_RoG_repeated10['sigLoc'].str.split('sigLoc').str[0].astype(int)
t_cloaked_95mcp_r100150_RoG_repeated10.reset_index(inplace=True, drop=True)

t_cloaked_95mcp_r100150_RoG_repeated10.head()
#%% concat info on radus of gyration
if t_cloaked_95mcp_r100150_RoG_repeated10.columns.equals(t_cloaked_95mcp_r200300_RoG_repeated50.columns):
    RoG_t_cloaked_95mcp = pd.concat([t_cloaked_95mcp_r100150_RoG_repeated10, t_cloaked_95mcp_r200300_RoG_repeated50])
else:
    print('column names are not the same')

print(RoG_t_cloaked_95mcp.og_cloakingRange.unique())
RoG_t_cloaked_95mcp.head()

#%% boxplot change in radius of gyration (rog)
get_boxplot_metrics(RoG_t_cloaked_95mcp, 'per_change_RoG', 'Change in Radius of Gyration (%) by user', True, 'RoG_t_cloaked_95mcp', routliers=True)

#%%
get_boxplot_metrics(RoG_t_cloaked_95mcp, 'per_change_RoG', 'Change in Radius of Gyration (%) by user', True, 'RoG_t_cloaked_95mcp_outliers')



#%%
##############
# change in trajectory length
##############
#%% prep RoG df of cloaking range 100 to 150
t_cloaked_95mcp_r100150_TrajLength_repeated10 = pd.concat(cloaked_t_trajLength)
# split into separate columns based on _
t_cloaked_95mcp_r100150_TrajLength_repeated10[['sigLoc', 'og_cloakingRange']] = t_cloaked_95mcp_r100150_TrajLength_repeated10['cloaking_method'].str.split('_', expand=True)
t_cloaked_95mcp_r100150_TrajLength_repeated10['sigLoc_int'] = t_cloaked_95mcp_r100150_TrajLength_repeated10['sigLoc'].str.split('sigLoc').str[0].astype(int)
t_cloaked_95mcp_r100150_TrajLength_repeated10.reset_index(inplace=True, drop=True)

t_cloaked_95mcp_r100150_TrajLength_repeated10.head()

#%% load info on change in traj length when cloaking at 200 to 300 m
t_cloaked_95mcp_r200300_TrajLength_repeated50 = get_data_metrics('output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/after50r/metrics_50r_range200300/ChangeTrajLength')
t_cloaked_95mcp_r200300_TrajLength_repeated50.head()

#%% concat info on change in traj length metric
def concat_metrics_df(df1, df2):
    if df1.columns.equals(df2.columns):
        metric_t_cloaked_95mcp = pd.concat([df1, df2])
    else:
        print('column names are not the same')
    print(metric_t_cloaked_95mcp.og_cloakingRange.unique())
    return(metric_t_cloaked_95mcp)
#%%
cTrajLength_metric_t_cloaked_95mcp = concat_metrics_df(t_cloaked_95mcp_r100150_TrajLength_repeated10, t_cloaked_95mcp_r200300_TrajLength_repeated50)
cTrajLength_metric_t_cloaked_95mcp.head()

#%% get boxplot for change in trajectory length
# ValueError: cannot reindex on an axis with duplicate labels
cTrajLength_metric_t_cloaked_95mcp.reset_index(inplace=True)
get_boxplot_metrics(cTrajLength_metric_t_cloaked_95mcp, 'per_change_tid', 'Change in trajectory length (%) by tid', True, 'cTrajLength_metric_t_cloaked_95mcp')


#%%
########################
# look at one user to understand how repetition of cloaking is shown in boxplot
random_user = il_t_cloaked_95mcp['uid'].sample(n=1).values[0]
print(random_user)
# subset data for this user
random_user_il_t_cloaked_95mcp = il_t_cloaked_95mcp[il_t_cloaked_95mcp['uid'] == random_user]
random_user_il_t_cloaked_95mcp
#%%
get_boxplot_metrics(random_user_il_t_cloaked_95mcp, 'percentage_pts_lst', 'information loss (%) by user')#, True, 'il_t_cloaked_95mcp_r100150_r200300')
#%% get std for user
random_user_il_t_cloaked_95mcp.groupby(['cloaking_method']).agg({'percentage_pts_lst': ['min', 'max', 'median', 'std']}).reset_index()
#%% median standard deviation
il_std_u = il_t_cloaked_95mcp.groupby(['cloaking_method', 'uid'])['percentage_pts_lst'].std().reset_index()
il_std_u.groupby(['cloaking_method'])['percentage_pts_lst'].median().reset_index().rename(columns={'percentage_pts_lst': 'median_std_il_user'}) # median standard deviation by user
