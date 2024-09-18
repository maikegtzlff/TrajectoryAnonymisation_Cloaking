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


def get_boxplot_metrics(df_metrics, umetric, saveplot = False, pltname = 'output', opath = 'E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/boxplots_metrics'):
    ####
    # df: concated df of all cloaking methods
    # umetric: column of interest as str , i.e., 'percentage_pts_lst
    ####

    # split into separate columns based on _
    df_metrics[['sigLoc', 'og_cloakingRange']] = df_metrics['cloaking_method'].str.split('_', expand=True)
    df_metrics['sigLoc_int'] = df_metrics['sigLoc'].str.split('sigLoc').str[0].astype(int)

    # boxplot style
    plt.style.use('ggplot')
    sns.set(style='whitegrid')
    plt.figure(figsize=(8, 6)) 
    
    sns.boxplot(x='og_cloakingRange', y=umetric, hue= 'sigLoc_int', data=df_metrics)

    #plt.gca().invert_yaxis()
    #plt.title('Information loss after repeating cloaking 100 times')
    plt.xlabel('Cloaking radius (m)')
    plt.ylabel('information loss (%) by user')
    plt.legend(title = 'level of significance cloaked', bbox_to_anchor=(1.05, 1.0), loc='upper left')

    if saveplot == True:
        r = df_metrics['repetition'].max() + 1
        plt.savefig(f'{opath}/{pltname}.png', dpi=300, transparent=True, bbox_inches='tight')
    
    plt.show()

#%%
get_boxplot_metrics(t_cloaked_95mcp_r100150_il_repeated10, 'percentage_pts_lst', True, 't_cloaked_95mcp_r100150_il_repeated10')
    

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
get_boxplot_metrics(il_t_cloaked_95mcp, 'percentage_pts_lst', True, 'il_t_cloaked_95mcp_r100150_r200300')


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
