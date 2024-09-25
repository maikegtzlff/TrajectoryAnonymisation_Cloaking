#%% load packages
import os
os.chdir('E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/')

import pandas as pd



#%% load data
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

#%%
import seaborn as sns
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

def get_boxplot_metrics(df_metrics, umetric, m_ylabel, soutliers= True, redoutliers=False, alpha_value=0.7, saveplot = False, pltname = 'output', opath = 'E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/boxplots_metrics'):
    ####
    # df: concated df of all cloaking methods
    # umetric: column of interest as str , i.e., 'percentage_pts_lst
    # m_ylabel: label for y axis , i.e. 'information loss (%) by user'
    ####

    # boxplot style
    plt.style.use('ggplot')
    sns.set(style='whitegrid')
    plt.figure(figsize=(8, 6)) 

    if soutliers == False: 
        boxplot = sns.boxplot(x='og_cloakingRange', y=umetric, showfliers=False, hue= 'sigLoc_int', palette='viridis', data=df_metrics)

    else:
        boxplot = sns.boxplot(x='og_cloakingRange', y=umetric, hue= 'sigLoc_int', palette='viridis', data=df_metrics)

    # adjust transperncy viridis colour pallette
    alpha_value = alpha_value
    for box in boxplot.patches:
        box.set_alpha(alpha_value)
  

    plt.legend( title='level of significance cloaked', bbox_to_anchor=(1.05, 1.0), loc='upper left')
    plt.xlabel('Cloaking radius (m)')
    plt.ylabel(m_ylabel)

    if redoutliers == True:
        plt.ylim(0,100)

    if saveplot == True:
        r = df_metrics['repetition'].max() + 1
        plt.savefig(f'{opath}/{pltname}.png', dpi=300, transparent=True, bbox_inches='tight')
    
    plt.show()


#%% decrease trajectory length
%%time
tlength_r100150 = get_data_metrics('after10r/range100150/metrics/ChangeTrajLength') 
tlength_r200300 = get_data_metrics('after50r/metrics_50r_range200300/ChangeTrajLength')
tlength_r400500 = get_data_metrics('after10r/range400500/metrics/r10_cloaked_t_trajLength_2024-09-20-11-21-37')
t_length = pd.concat([tlength_r100150, tlength_r200300, tlength_r400500])
# ValueError: cannot reindex on an axis with duplicate labels
t_length.reset_index(drop=True, inplace=True)
t_length.head()
#%% boxplot trajectroy length
get_boxplot_metrics(t_length, 'per_change_tid', 'Decrease in trajectory length (%) by user', soutliers=False, saveplot=True, pltname = 't_cloaked_95mcp_trajLength')

#%% table of min, median, max
median_t_length = t_length.groupby(['cloaking_method'])['per_change_tid'].agg(['min', 'median', 'max']).round(2).reset_index()
median_t_length

#%% INFORMATION LOSS
il_r100150 = get_data_metrics('after10r/range100150/metrics/InformationLoss') 
il_r200300 = get_data_metrics('after50r/metrics_50r_range200300/InformationLoss')
il_r400500 = get_data_metrics('after10r/range400500/metrics/r10_cloaked_t_il_2024-09-20-11-21-36')
u_il = pd.concat([il_r100150, il_r200300, il_r400500])
# ValueError: cannot reindex on an axis with duplicate labels
u_il.reset_index(drop=True, inplace=True)
u_il.head()


#%% boxplot trajectroy length
get_boxplot_metrics(u_il, 'percentage_pts_lst', 'Information loss (%) by user', soutliers=True, saveplot=True, pltname = 't_cloaked_95mcp_il')
#%% table of min, median, max
median_u_il = u_il.groupby(['cloaking_method'])['percentage_pts_lst'].agg(['min', 'median', 'max']).round(2).reset_index()
median_u_il
#%%



