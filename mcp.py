
#%% minimum convex hull, chatgtp
import geopandas as gpd
import numpy as np
import matplotlib.pyplot as plt
from shapely.geometry import Point, Polygon
from scipy.spatial import ConvexHull

gdf = random_sigloc_4326.copy()

# Function to compute barycenter (mean of points' coordinates)
def compute_barycenter(gdf):
    coords = np.array([point.coords[0] for point in gdf.geometry])  # Get the (x, y) coordinates
    return np.mean(coords, axis=0)  # Compute the mean (barycenter) of all the points

# Function to compute convex hull from a subset of points
def compute_convex_hull(points):
    hull = ConvexHull(points)
    hull_points = np.array([points[vertex] for vertex in hull.vertices])
    return Polygon(hull_points)

# Step 1: Compute the centroid of all points
centroid = gdf.geometry.unary_union.centroid

# Step 2: Compute the barycenter of all points
barycenter_coords = compute_barycenter(gdf)
barycenter = Point(barycenter_coords[0], barycenter_coords[1])

# Step 3: Sort the points by distance from the barycenter
points = np.array([point.coords[0] for point in gdf.geometry])
distances = np.linalg.norm(points - barycenter_coords, axis=1)
sorted_indices = np.argsort(distances)

# Step 4: Select the closest 95% of points
n_total_points = len(points)
n_points_to_include = int(0.95 * n_total_points)  # 95% of the points
subset_points = points[sorted_indices[:n_points_to_include]]

# Step 5: Compute the convex hull of the subset points
hull_polygon = compute_convex_hull(subset_points)

# Step 6: Create a new GeoDataFrame with the convex hull polygon
hull_gdf = gpd.GeoDataFrame(geometry=[hull_polygon], crs=gdf.crs)

# Step 7: Plot the results
fig, ax = plt.subplots()

# Plot the original points
gdf.plot(ax=ax, color='blue', alpha=0.5, label="Original Points")

# Plot the 95% convex hull (as a polygon)
hull_gdf.plot(ax=ax, color='red', alpha=0.3, edgecolor='black', label="95% Convex Hull")

# Plot the full convex hull of all points (for comparison)
full_hull = compute_convex_hull(points)
full_hull_polygon = full_hull
gpd.GeoDataFrame(geometry=[full_hull_polygon], crs=gdf.crs).plot(ax=ax, color='green', alpha=0.3, edgecolor='black', linestyle='--', label="Full Convex Hull")

# Plot the barycenter (mean point)
ax.scatter(barycenter.x, barycenter.y, color='black', zorder=6, label="Barycenter", marker='x')

# Plot the centroid
ax.scatter(centroid.x, centroid.y, color='orange', zorder=5, label="Centroid", marker='o')

# Set plot labels and title
plt.xlabel('X')
plt.ylabel('Y')
plt.title('Convex Hull Covering 95% of Points (with Barycenter and Centroid)')
plt.legend()
plt.show()

# Output the GeoDataFrame with the 95% convex hull polygon
print(hull_gdf)

#%%
m= hull_gdf.explore(tiles='CartoDB Positron')
random_sigloc_4326.explore(m=m, color='red')