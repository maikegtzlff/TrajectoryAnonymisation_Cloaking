#%%
import seaborn as sns

#%%
random_sigloc_4326 = random_sigloc.to_crs(4326)
random_sigloc_4326['x_4326'] = random_sigloc_4326['geometry'].apply(lambda point: point.x)
random_sigloc_4326['y_4326'] = random_sigloc_4326['geometry'].apply(lambda point: point.y)


# Create the KDE plot and capture the axes object
ax = sns.kdeplot(
    data=random_sigloc_4326, x="x_4326", y="y_4326", levels=[0.95]) # levels.... only 3 points in 95% KDE

# Access the contour collection from the plot
contours = ax.collections[0]

# List to store extracted polygons
polygons = []

# Extract paths (polygons) for each contour level
for path in contours.get_paths():
    # Convert each contour's vertices into a shapely Polygon
    polygon = Polygon(path.vertices)
    
    # Check if the polygon is valid (it can be useful for cleaning up any invalid geometries)
    if polygon.is_valid:
        polygons.append(polygon)

# Create a GeoDataFrame from the polygons list
gdf = gpd.GeoDataFrame(geometry=polygons)

# Optionally set a coordinate reference system (CRS), e.g., EPSG:4326 for lat/lon
gdf.set_crs("EPSG:4326", allow_override=True, inplace=True)

# Show the GeoDataFrame
print(gdf)

m = gdf.explore(tiles='CartoDB Positron')
random_sigloc_4326.explore(m=m, color='red') # all points in KDE when KDE is set to 0.05
m
#%% add geometry of KDE to gdf
random_sigloc_4326['geometry_KDE'] = gdf['geometry'].unique()[0]
random_sigloc_4326.head()

#%% get 95% KDE
import seaborn as sns
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
from scipy.stats import gaussian_kde

# Create the KDE plot (without any contours)
sns.kdeplot(data=random_sigloc_4326, x="x_4326", y="y_4326", fill=True)

# Compute the KDE using scipy's gaussian_kde for further analysis
kde = gaussian_kde([random_sigloc_4326['x_4326'], random_sigloc_4326['y_4326']]) # 4 points in 95% KDE
kde.set_bandwidth(bw_method='silverman')

# Get the maximum value of the density
x_grid = np.linspace(random_sigloc_4326['x_4326'].min(), random_sigloc_4326['x_4326'].max(), 100)
y_grid = np.linspace(random_sigloc_4326['y_4326'].min(), random_sigloc_4326['y_4326'].max(), 100)
x_mesh, y_mesh = np.meshgrid(x_grid, y_grid)
grid_points = np.vstack([x_mesh.ravel(), y_mesh.ravel()])
density = kde(grid_points)

# Find the maximum density value
max_density = np.max(density)

# Set the contour level as 95% of the maximum density (as a fraction)
contour_level = 0.95# 95% of the maximum density

# Now we can plot the contours with this normalized level
ax = sns.kdeplot(data=random_sigloc_4326, x="x_4326", y="y_4326", levels=[contour_level],  fill=False )

# Show the plot
plt.show()

# Access the contour collection from the plot
contours = ax.collections[0]

# List to store extracted polygons
polygons = []

# Extract paths (polygons) for each contour level
for path in contours.get_paths():
    # Convert each contour's vertices into a shapely Polygon
    polygon = Polygon(path.vertices)
    
    # Check if the polygon is valid (it can be useful for cleaning up any invalid geometries)
    if polygon.is_valid:
        polygons.append(polygon)

# Create a GeoDataFrame from the polygons list
gdf = gpd.GeoDataFrame(geometry=polygons)

# Optionally set a coordinate reference system (CRS), e.g., EPSG:4326 for lat/lon
gdf.set_crs("EPSG:4326", allow_override=True, inplace=True)

# Show the GeoDataFrame
print(gdf)

m = gdf.explore(tiles='CartoDB Positron')
random_sigloc_4326.explore(m=m, color='red') # all points in KDE when KDE is set to 0.05
m
#%% add geometry of KDE to gdf
random_sigloc_4326['geometry_KDE'] = gdf['geometry'].unique()[0]
random_sigloc_4326.head()


#%%
import seaborn as sns
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
from scipy.stats import gaussian_kde

# Compute the KDE using scipy's gaussian_kde for further analysis
kde = gaussian_kde([random_sigloc['x_38577'], random_sigloc['y_38577']])
kde.set_bandwidth(bw_method='silverman')

# Generate a grid of points to evaluate the KDE on
x_grid = np.linspace(random_sigloc['x_38577'].min(), random_sigloc['x_38577'].max(), 100)
y_grid = np.linspace(random_sigloc['y_38577'].min(), random_sigloc['y_38577'].max(), 100)
x_mesh, y_mesh = np.meshgrid(x_grid, y_grid)
grid_points = np.vstack([x_mesh.ravel(), y_mesh.ravel()])

# Evaluate the density at each grid point
density = kde(grid_points)

# Get the maximum density value
max_density = np.max(density)

# Calculate the contour level that corresponds to 95% of the total density
contour_level = 0.90 * max_density # all points in KDE

# Plot the KDE using seaborn, now with the calculated contour level
ax = sns.kdeplot(
    data=random_sigloc, 
    x="x_38577", 
    y="y_38577", 
    levels=[contour_level],  # This corresponds to the 95% density contour
    fill=False
)

# Show the plot
plt.show()

# Access the contour collection from the plot
contours = ax.collections[0]

# List to store extracted polygons
polygons = []

# Extract paths (polygons) for each contour level
for path in contours.get_paths():
    # Convert each contour's vertices into a shapely Polygon
    polygon = Polygon(path.vertices)
    
    # Check if the polygon is valid (it can be useful for cleaning up any invalid geometries)
    if polygon.is_valid:
        polygons.append(polygon)

# Create a GeoDataFrame from the polygons list
gdf = gpd.GeoDataFrame(geometry=polygons)

# Optionally set a coordinate reference system (CRS), e.g., EPSG:4326 for lat/lon
gdf.set_crs("EPSG:3857", allow_override=True, inplace=True) # 95% KDE is too large

# Show the GeoDataFrame
print(gdf)

m = gdf.explore(tiles='CartoDB Positron')
random_sigloc_4326.explore(m=m, color='red') # all points in KDE when KDE is set to 0.05
m



####
#%% also not working
#%% https://pyrolite.readthedocs.io/en/develop/examples/plotting/density.html
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from pyrolite.comp.codata import close
from pyrolite.plot import pyroplot
from pyrolite.plot.density import density


#%%
plt.close("all")  # let's save some memory..


#%% 
random_sigloc_4326 = random_sigloc.to_crs(4326)
random_sigloc_4326['x_4326'] = random_sigloc_4326['geometry'].apply(lambda point: point.x)
random_sigloc_4326['y_4326'] = random_sigloc_4326['geometry'].apply(lambda point: point.y)

random_sigloc_4326.explore(tiles='CartoDb Positron')


#################################
#%%
random_sigloc_4326.explore(tiles='CartoDb Positron')

#%%
#%% https://scikit-learn.org/stable/auto_examples/neighbors/plot_species_kde.html
# Author: Jake Vanderplas <jakevdp@cs.washington.edu>
# License: BSD 3 clause
# chatgtp to get 95% contours


import matplotlib.pyplot as plt
import numpy as np
from sklearn.datasets import fetch_species_distributions
from sklearn.neighbors import KernelDensity
import cartopy.crs as ccrs
import cartopy.feature as cfeature

def construct_grids(batch):
    """Construct the map grid from the batch object"""
    xmin = batch.x_left_lower_corner + batch.grid_size
    xmax = xmin + (batch.Nx * batch.grid_size)
    ymin = batch.y_left_lower_corner + batch.grid_size
    ymax = ymin + (batch.Ny * batch.grid_size)

    xgrid = np.arange(xmin, xmax, batch.grid_size)
    ygrid = np.arange(ymin, ymax, batch.grid_size)

    return xgrid, ygrid


# Get data
data = fetch_species_distributions()
species_name = "Bradypus Variegatus"
species_index = 0  # Adjust if necessary, or programmatically find the correct index

Xtrain = np.vstack([data["train"]["dd lat"], data["train"]["dd long"]]).T
ytrain = np.array(
    [d.decode("ascii").startswith("micro") for d in data["train"]["species"]],
    dtype="int",
)
Xtrain *= np.pi / 180.0  # Convert lat/long to radians

# Set up the grid
xgrid, ygrid = construct_grids(data)
X, Y = np.meshgrid(xgrid[::5], ygrid[::5][::-1])
land_reference = data.coverages[6][::5, ::5]
land_mask = (land_reference > -9999).ravel()

xy = np.vstack([Y.ravel(), X.ravel()]).T
xy = xy[land_mask]
xy *= np.pi / 180.0  # Convert grid to radians

# Plot the distribution
fig, ax = plt.subplots(figsize=(10, 7), subplot_kw={'projection': ccrs.PlateCarree()})

# Kernel Density Estimate
kde = KernelDensity(bandwidth=0.04, metric="haversine", kernel="gaussian", algorithm="ball_tree")
kde.fit(Xtrain[ytrain == species_index]) # 926 coordinates

# Evaluate the KDE
Z = np.full(land_mask.shape[0], -9999, dtype="int")
Z[land_mask] = np.exp(kde.score_samples(xy))
Z = Z.reshape(X.shape)

# 95th percentile contour
isopleth_level = 90
density_95th_percentile = np.percentile(Z[Z > -9999], isopleth_level)

# Contour plot
ax.contour(X, Y, Z, levels=[density_95th_percentile], colors="blue", linewidths=2)

# Add coastline and country borders
ax.add_feature(cfeature.COASTLINE)
ax.add_feature(cfeature.BORDERS, linestyle=':')

# Title
ax.set_title(f"Species Distribution for {species_name} ({isopleth_level}% Contour)")

plt.show()

###
# Access the contour collection from the plot
contours = ax.collections[0]

# List to store extracted polygons
polygons = []

# Extract paths (polygons) for each contour level
for path in contours.get_paths():
    # Convert each contour's vertices into a shapely Polygon
    polygon = Polygon(path.vertices)
    
    # Check if the polygon is valid (it can be useful for cleaning up any invalid geometries)
    if polygon.is_valid:
        polygons.append(polygon)

# Create a GeoDataFrame from the polygons list
gdf = gpd.GeoDataFrame(geometry=polygons)

# Optionally set a coordinate reference system (CRS), e.g., EPSG:4326 for lat/lon
gdf.set_crs("EPSG:4326", allow_override=True, inplace=True) # 95% KDE is too large

# Show the GeoDataFrame
print(gdf)

#m = gdf.explore(tiles='CartoDB Positron')
#random_sigloc_4326.explore(m=m, color='red') # all points in KDE when KDE is set to 0.05
#m



#%%
import geopandas as gpd
from sklearn.neighbors import KernelDensity
import numpy as np
import matplotlib.pyplot as plt

# Load your GeoDataFrame (example file)
gdf = random_sigloc_4326.copy()

# Extract the coordinates (longitude and latitude)
coordinates = np.array([[point.x, point.y] for point in gdf.geometry])

# Perform Kernel Density Estimation (KDE)
kde = KernelDensity(bandwidth=0.04, metric="haversine", kernel="gaussian", algorithm="ball_tree")
kde.fit(coordinates)


# Create a grid of points for visualization
x_min, y_min, x_max, y_max = coordinates[:, 0].min(), coordinates[:, 1].min(), coordinates[:, 0].max(), coordinates[:, 1].max()
x_grid, y_grid = np.meshgrid(np.linspace(x_min, x_max, 100), np.linspace(y_min, y_max, 100))
grid_points = np.vstack([x_grid.ravel(), y_grid.ravel()]).T

# Score samples on the grid
log_density = kde.score_samples(grid_points)

# Convert log-density to regular density
density = np.exp(log_density)

# Determine the 95th percentile density value
isopleth_level = 90
threshold = np.percentile(density, isopleth_level) # only one point is within 95% percentile

# Reshape the result for plotting
density_grid = density.reshape(x_grid.shape)

# Plot the 95% contour level
plt.figure(figsize=(8, 6))
plt.contourf(x_grid, y_grid, density_grid, levels=[threshold, density_grid.max()], cmap='Blues')  # 95% contour
plt.scatter(coordinates[:, 0], coordinates[:, 1], c='r', s=10, edgecolor='k')  # plot data points
plt.title(f"Kernel Density Estimation with {isopleth_level}% Contour")
plt.xlabel('Longitude')
plt.ylabel('Latitude')
plt.colorbar(label="Density")
plt.show()




#### convex hull approach (mcp?)


#%%
import geopandas as gpd
import numpy as np
import matplotlib.pyplot as plt
from shapely.geometry import Point, Polygon
from scipy.spatial import ConvexHull

# Create a sample GeoDataFrame with random points
#np.random.seed(42)
#n_points = 100
#points = np.random.rand(n_points, 2)

# Convert the points into a GeoDataFrame (each point is a Shapely Point object)
#gdf = gpd.GeoDataFrame(geometry=[Point(x, y) for x, y in points])
#gdf = random_sigloc_4326.copy()
#gdf = random_sigloc_4326.sample(n=4)
# Function to compute centroid of the points
def compute_centroid(gdf):
    return gdf.geometry.unary_union.centroid

# Function to compute convex hull from a subset of points
def compute_convex_hull(points):
    hull = ConvexHull(points)
    hull_points = np.array([points[vertex] for vertex in hull.vertices])
    return Polygon(hull_points)

# Step 1: Compute the centroid of all points
centroid = compute_centroid(gdf)

# Step 2: Sort the points by distance from the centroid
points = np.array([point.coords[0] for point in gdf.geometry])
distances = np.linalg.norm(points - np.array([centroid.x, centroid.y]), axis=1)
sorted_indices = np.argsort(distances)

# Step 3: Select the closest 95% of points
n_total_points = len(points)
n_points_to_include = int(0.90 * n_total_points)
subset_points = points[sorted_indices[:n_points_to_include]]

# Step 4: Compute the convex hull of the subset points
hull_polygon = compute_convex_hull(subset_points)

# Step 5: Create a new GeoDataFrame with the convex hull polygon
hull_gdf = gpd.GeoDataFrame(geometry=[hull_polygon], crs=gdf.crs)

# Step 6: Plot the results
fig, ax = plt.subplots()

# Plot the original points
gdf.plot(ax=ax, color='blue', alpha=0.5, label="Original Points")

# Plot the 95% convex hull (as a polygon)
hull_gdf.plot(ax=ax, color='red', alpha=0.3, edgecolor='black', label="95% Convex Hull")

# Plot the full convex hull of all points (for comparison)
full_hull = compute_convex_hull(points)
full_hull_polygon = full_hull
gpd.GeoDataFrame(geometry=[full_hull_polygon], crs=gdf.crs).plot(ax=ax, color='green', alpha=0.3, edgecolor='black', linestyle='--', label="Full Convex Hull")

# Set plot labels and title
plt.xlabel('X')
plt.ylabel('Y')
plt.title('Convex Hull Covering 90% of Points')
plt.legend()
plt.show()

# Output the GeoDataFrame with the 95% convex hull polygon
print(hull_gdf)

#%%
m = hull_gdf.explore(tiles = 'CartoDB Positron')
gdf.explore(m=m, color='red')
#random_sigloc_4326.explore(m=m, color='red')


#####
#%% chatgtp
import geopandas as gpd
import numpy as np
import matplotlib.pyplot as plt
from shapely.geometry import Point, Polygon
from scipy.spatial import ConvexHull

gdf = random_sigloc_4326.copy()

# Function to compute centroid of the points
def compute_centroid(gdf):
    return gdf.geometry.unary_union.centroid

# Function to compute convex hull from a subset of points
def compute_convex_hull(points):
    hull = ConvexHull(points)
    hull_points = np.array([points[vertex] for vertex in hull.vertices])
    return Polygon(hull_points)

# Step 1: Compute the centroid of all points
centroid = compute_centroid(gdf)

# Step 2: Sort the points by distance from the centroid
points = np.array([point.coords[0] for point in gdf.geometry])
distances = np.linalg.norm(points - np.array([centroid.x, centroid.y]), axis=1)
sorted_indices = np.argsort(distances)

# Step 3: Select the closest 95% of points (change from 90% to 95%)
n_total_points = len(points)
n_points_to_include = int(0.95 * n_total_points)  # 95% of the points
subset_points = points[sorted_indices[:n_points_to_include]]

# Step 4: Compute the convex hull of the subset points
hull_polygon = compute_convex_hull(subset_points)

# Step 5: Create a new GeoDataFrame with the convex hull polygon
hull_gdf = gpd.GeoDataFrame(geometry=[hull_polygon], crs=gdf.crs)

# Step 6: Plot the results
fig, ax = plt.subplots()

# Plot the original points
gdf.plot(ax=ax, color='blue', alpha=0.5, label="Original Points")

# Plot the 95% convex hull (as a polygon)
hull_gdf.plot(ax=ax, color='red', alpha=0.3, edgecolor='black', label="95% Convex Hull")

# Plot the full convex hull of all points (for comparison)
full_hull = compute_convex_hull(points)
full_hull_polygon = full_hull
gpd.GeoDataFrame(geometry=[full_hull_polygon], crs=gdf.crs).plot(ax=ax, color='green', alpha=0.3, edgecolor='black', linestyle='--', label="Full Convex Hull")

# Set plot labels and title
plt.xlabel('X')
plt.ylabel('Y')
plt.title('Convex Hull Covering 95% of Points')  # Update title to match the 95% subset
plt.legend()
plt.show()

# Output the GeoDataFrame with the 95% convex hull polygon
print(hull_gdf)
#%%
m = hull_gdf.explore(tiles = 'CartoDB Positron')
gdf.explore(m=m, color='red')

#%% barycenter instead of centroid
import geopandas as gpd
import numpy as np
import matplotlib.pyplot as plt
from shapely.geometry import Point, Polygon
from scipy.spatial import ConvexHull


# Function to compute barycenter (mean of points' coordinates)
def compute_barycenter(gdf):
    coords = np.array([point.coords[0] for point in gdf.geometry])  # Get the (x, y) coordinates
    return np.mean(coords, axis=0)  # Compute the mean (barycenter) of all the points

# Function to compute convex hull from a subset of points
def compute_convex_hull(points):
    hull = ConvexHull(points)
    hull_points = np.array([points[vertex] for vertex in hull.vertices])
    return Polygon(hull_points)

# Step 1: Compute the barycenter of all points
barycenter_coords = compute_barycenter(gdf)
barycenter = Point(barycenter_coords[0], barycenter_coords[1])

# Step 2: Sort the points by distance from the barycenter
points = np.array([point.coords[0] for point in gdf.geometry])
distances = np.linalg.norm(points - barycenter_coords, axis=1)
sorted_indices = np.argsort(distances)

# Step 3: Select the closest 95% of points
n_total_points = len(points)
n_points_to_include = int(0.95 * n_total_points)  # 95% of the points
subset_points = points[sorted_indices[:n_points_to_include]]

# Step 4: Compute the convex hull of the subset points
hull_polygon = compute_convex_hull(subset_points)

# Step 5: Create a new GeoDataFrame with the convex hull polygon
hull_gdf = gpd.GeoDataFrame(geometry=[hull_polygon], crs=gdf.crs)

# Step 6: Plot the results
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
ax.scatter(barycenter.x, barycenter.y, color='black', zorder=5, label="Barycenter", marker='x')

# Set plot labels and title
plt.xlabel('X')
plt.ylabel('Y')
plt.title('Convex Hull Covering 95% of Points (with Barycenter)')
plt.legend()
plt.show()

# Output the GeoDataFrame with the 95% convex hull polygon
print(hull_gdf)

#%%
m = hull_gdf.explore(tiles = 'CartoDB Positron')
gdf.explore(m=m, color='red')

#%%
import geopandas as gpd
import numpy as np
import matplotlib.pyplot as plt
from shapely.geometry import Point, Polygon
from scipy.spatial import ConvexHull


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

