#%% load libraries and data
library(adehabitatHR)
library(sp)

setwd("E:/DataProcessing/CloakingTrajectories/output/UberNear/cloaking/cloaking_traj_points/cloaked_traj/")
t_nf <- read.csv("D:/DataProcessing/CloakingTrajectories/output/UberNear/preprocessing/280824_230524_150524_maike_test_all_noisefiltered_droppedDuplicatesUidLatLngUnix.csv", header = TRUE)
head(t_nf)
summary(t_nf)

#%% create SpatialPointDataset
# define the coordinates
coordinates(t_nf) <- ~ lng + lat
# set the crs
proj4string(t_nf) <- CRS("+proj=longlat +datum=WGS84")
#%% transform to 2193
t_nf_2193 <- spTransform(t_nf, CRS("EPSG:2193"))
#%% remove t_nf in WGS84 from environment to save RAM
rm(t_nf)

#%% get column of coordinates
head(t_nf_2193) # [,1]

#%% remove NZL column so that uid is next to coordinates as id
t_nf_2193$nzl <- NULL 
head(t_nf_2193)

#%% estimate MCP
mcp_95_t_nf <- mcp(t_nf_2193[,1], percent=95, unin = "m", unout = "m2")
as.data.frame(mcp_95_t_nf) # very large areas -makes sense, is for movement data of all time


#%% MCP in km2
mcp_95_u_km2 <- mcp(t_nf_2193[,1], percent = 95, unin = "m", unout = "km2")
as.data.frame(mcp_95_u_km2)







