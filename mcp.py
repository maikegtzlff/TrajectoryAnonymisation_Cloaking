
#%%
import geopandas as gpd
import numpy as np
import matplotlib.pyplot as plt
from shapely.geometry import Point, Polygon

#%% function to get mcp
def get_mcp(gdf, mcp_level, projected_crs = 3395):

    cluster_id = gdf.cluster_id.unique()[0]
    print(f'getting MCP of significant location: {cluster_id}')

    # ensure crs is projected so that measurements are in meters
    if gdf.crs.is_geographic:
        print(f'Reprojecting to EPSG:{projected_crs}')
        gdf_projected = gdf.to_crs(epsg=projected_crs )  
    else:
        gdf_projected = gdf  


    # MCP is the convex hull of those cluster points closest to the centroid
    # get centroid of cluster
    sigloc_centroid = gdf_projected.geometry.union_all().centroid  # union_all() to create a single MultiPoint geometry
    # get distances to centroid
    stp_points = np.array([point.coords[0] for point in gdf_projected.geometry])
    dist_to_centroid = np.linalg.norm(stp_points - np.array([sigloc_centroid.x, sigloc_centroid.y]), axis=1)
    sorted_indices = np.argsort(dist_to_centroid)
    # subset points within MCP level
    n_stp_points = len(stp_points)
    n_stp_points_mcp = int(mcp_level * n_stp_points)  # MCP% of the points
    mcp_stp_points_gdf = gdf_projected.iloc[sorted_indices[:n_stp_points_mcp]] 

    # get convex hull for subset of points
    mcp = mcp_stp_points_gdf.geometry.union_all().convex_hull
    mcp_gdf = gpd.GeoDataFrame(geometry=[mcp], crs=gdf_projected.crs)

    # add info on cluster to mcp
    mcp_gdf['cluster_id'] = cluster_id
    mcp_gdf['rank'] = gdf_projected['rank'].unique()[0]
    mcp_gdf['mcp_level'] = mcp_level

    # calculate area of mcp
    mcp_gdf['mcp_area_m2'] = mcp_gdf.geometry.area # in units of crs

    return(mcp_gdf)


#%% function to get mcp for each significant location of a user
def get_mcp_u(gdf_u, mcp_level, projected_crs = 3395, cluster_id = 'cluster_id'):
    grouped = gdf_u.groupby(cluster_id)
    mcp_l = []
    n_sigloc = gdf_u.cluster_id.nunique()
    n = 0

    for cluster_id, group in grouped:
        n = n + 1
        print(f'processing ignificant location {cluster_id}, {n}/{n_sigloc}')

        mcp_sigloc = get_mcp(group, mcp_level, projected_crs)
        mcp_l.append(mcp_sigloc)
    mcp_u = pd.concat(mcp_l)
    return(mcp_u)

#%% testing function
get_mcp_u(rank_clustered_stppts_red, 90, 27700)


#%% code for figures
# Step 6: Plot the results
fig, ax = plt.subplots()

# Plot the original points
gdf.plot(ax=ax, color='blue', alpha=0.5, label="Original Points")

# Plot the 95% convex hull (as a polygon)
hull_gdf.plot(ax=ax, color='red', alpha=0.3, edgecolor='black', label="95% Convex Hull")

# Plot the full convex hull of all points (for comparison)
full_hull = gdf.geometry.union_all().convex_hull
full_hull_polygon = full_hull
gpd.GeoDataFrame(geometry=[full_hull_polygon], crs=gdf.crs).plot(ax=ax, color='green', alpha=0.3, edgecolor='black', linestyle='--', label="Full Convex Hull")

# Plot the centroid
ax.scatter(sigloc_centroid.x, sigloc_centroid.y, color='orange', zorder=5, label="Centroid", marker='o')

# Set plot labels and title
plt.xlabel('X')
plt.ylabel('Y')
plt.title('Convex Hull Covering 95% of Points (with Centroid)')
plt.legend()
plt.show()

# Output the GeoDataFrame with the 95% convex hull polygon
print(hull_gdf) # add cluster_id, rank, and level of MCP to returned gdf

#%%
m = hull_gdf.explore(tiles='CartoDB Positron')
random_sigloc_4326.explore(m=m, color='red')


