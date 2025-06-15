#%% load metric df
import pandas as pd
cloaked_metrics = pd.read_parquet('D:/output_final/cloaking_metrics/combined/threeSamples_cloaking_metrics.parquet')
#%% want a correlation matrix for each data sample and cloaking parameter setting
print(cloaked_metrics.cloaking_method_sample.nunique())
print(cloaked_metrics.cloaking_method_sample.unique())
#check positive and negative values are as expected
cloaked_metrics['u_dist_km_chng_per'] = cloaked_metrics['u_dist_km_chng_per']*-1
cloaked_metrics['uid_n_point_id_chng_per'] = cloaked_metrics['uid_n_point_id_chng_per']*-1
#%%
print("u_dist_km_chng_per")
print(cloaked_metrics['u_dist_km_chng_per'].min())
print(cloaked_metrics['u_dist_km_chng_per'].max())
print("uid_n_point_id_chng_per")
print(cloaked_metrics['uid_n_point_id_chng_per'].min())
print(cloaked_metrics['uid_n_point_id_chng_per'].max()) # all positive as expected
cloaked_metrics.head()

#%%
cloaked_metrics_dfs = {cat: sub_df for cat, sub_df in cloaked_metrics.groupby('cloaking_method_sample')}



#%%
corr_matrices = []  # To store all ordered correlation matrices
titles = []         # To store titles for plotting

label_mapping = {
    'uid_n_point_id_chng_per': 'Information loss',
    'u_dist_km_chng_per': 'Decrease in distance recorded',
    'rog_km_raw_chng_per': 'Change in RoG (%)',
    'u_mcp_area_m2_chng_per': 'Change in MCP (%)',
    'LocNum_jsd': 'JSD of LocNum',
    'duration_jsd': 'JSD of duration',
    'irank_jsd': 'JSD of i-rank'
}

ordered_labels = [
    'Information loss',
    'Decrease in distance recorded',
    'Change in RoG (%)',
    'Change in MCP (%)',
    'JSD of LocNum',
    'JSD of duration',
    'JSD of i-rank'
]

columns_to_drop = [
    'iteration', 'u_mcp_level', 'siglvl', 'u_dist_km_raw', 'u_dist_km',
    'u_mcp_area_m2_raw', 'u_mcp_area_m2', 'uid_n_point_id_raw',
    'uid_n_point_id', 'rog_km_raw', 'rog_km'
]

# Loop over all items in cloaked_metrics_dfs
for name, df in cloaked_metrics_dfs.items():
    df = df.copy()

    # Keep only numeric columns
    df_num = df.select_dtypes(include=['int', 'float'])

    # Drop unnecessary columns if they exist
    cols_to_drop_present = [col for col in columns_to_drop if col in df_num.columns]
    df_num.drop(columns=cols_to_drop_present, inplace=True)

    # Compute correlation
    corr = df_num.corr()

    # Rename and reorder
    corr_renamed = corr.rename(index=label_mapping, columns=label_mapping)
    corr_ordered = corr_renamed.reindex(index=ordered_labels, columns=ordered_labels)

    # Append to list
    corr_matrices.append(corr_ordered)
    titles.append(name)





#%% look up which matrix in the list belongs to which data sample
for i, title in enumerate(titles):
    print(f"{i}: {title}")


#%%
''' matrices of interest
5: range(100, 151)_sigloc_2_UberMedia       vs  20: range(400, 501)_sigloc_10_UberMedia
3: range(100, 151)_sigloc_2_Geolife_Beijing vs  18: range(400, 501)_sigloc_10_Geolife_Beijing
4: range(100, 151)_sigloc_2_Geolife_all     vs  19: range(400, 501)_sigloc_10_Geolife_all
'''

corr_matrices_sel = [corr_matrices[5], corr_matrices[20], corr_matrices[3], corr_matrices[18], corr_matrices[4], corr_matrices[19]]  # Replace with your actual corr dataframes

print(corr_matrices_sel[0].equals(corr_matrices[5]))



#%%
import seaborn as sns
import numpy as np
import matplotlib.pyplot as plt

titles = [
    "irregular city level\n(2 significant locations\ncloaked at 100 to 150m)",
    "irregular city level\n(10 significant locations\ncloaked at 400 to 500m)",
    "regular city level\n(2 significant locations\ncloaked at 100 to 150m)",
    "regular city level\n(10 significant locations\ncloaked at 400 to 500m)",
    "regular intercity level\n(2 significant locations\ncloaked at 100 to 150m)",
    "regular intercity level\n(10 significant locations\ncloaked at 400 to 500m)"
]

subplot_labels = ['A', 'B', 'C', 'D', 'E', 'F']

fig, axes = plt.subplots(3, 2, figsize=(20, 25))  # 3 rows, 2 cols

for ax, corr, title, label in zip(axes.flatten(), corr_matrices_sel, titles, subplot_labels):
    mask = np.triu(np.ones_like(corr, dtype=bool))
    sns.heatmap(
        corr,
        annot=True,
        mask=mask,
        cmap='bwr_r',
        center=0,
        linewidths=.5,
        fmt=".2f",
        annot_kws={"size": 18},
        ax=ax
    )

    ax.tick_params(axis='x', labelrotation=90, labelsize=16)
    ax.tick_params(axis='y', labelrotation=0, labelsize=16)

    # Subplot label (A–F) in upper-left corner
    ax.text(
        -0.05, 1.05, label,
        transform=ax.transAxes,
        fontsize=18,
        fontweight='bold',
        va='top',
        ha='left'
    )

    # Title as annotation in upper-right corner
    ax.text(
        1.0, 1.05, title,
        transform=ax.transAxes,
        fontsize=18,
        fontweight='bold',      
        va='top',
        ha='right'
    )

plt.tight_layout()
plt.show()

