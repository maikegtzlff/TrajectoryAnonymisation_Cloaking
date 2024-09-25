#%% load libraries and data
library(adehabitatHR)
library(sp)
#install.packages("arrow")
library(arrow)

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
mcp_95_u_km2$cloaking_method <- "nf"
as.data.frame(mcp_95_u_km2)


#%% save to parquet
write_parquet(as.data.frame(mcp_95_u_km2), "mcp_metric/mcp_95_t_nf_km2.parquet")


#%% function to get mcp
get_mcp_t <- function(path_to_folder, mcp_per=95, areaunit="km2") {
  
  # read data
  file_list <- list.files(path_to_folder, pattern = "*.csv", full.names = TRUE)
  for (file in file_list) {
    # Read the CSV file
    t <- read.csv(file, header = TRUE)
  
    #create SpatialPointDataset
    # define the coordinates
    coordinates(t) <- ~ lng + lat
    # set the crs
    proj4string(t) <- CRS("+proj=longlat +datum=WGS84")
    # transform to 2193
    t_2193 <- spTransform(t, CRS("EPSG:2193"))
    # remove t in WGS84 from environment to save RAM
    rm(t)
  
    #remove NZL column so that uid is next to coordinates as id
    t_2193$nzl <- NULL 
  
    # SPLIT DF BY CLOAKING METHOD
    cloaking_parameters <- unique(t_2193$cloaking_method)
  
    mcp_list = list()
  
    for (cp in cloaking_parameters) {
      #subset df
      subset_df <- t_2193[t_2193$cloaking_method == cp, ]
      print(paste("processing cloaking method:", cp))
    
      # get MCP
      mcp_95_u_km2 <- mcp(t_nf_2193[,1], percent = mcp_per, unin = "m", unout = areaunit)
      mcp_95_u_km2_df <- as.data.frame(mcp_95_u_km2)
      rm(mcp_95_u_km2)
      # add cloaking method to df
      mcp_95_u_km2_df$cloaking_method <- cp
      
      mcp_list[[cp]] <- mcp_95_u_km2
    }
  }

  return(mcp_list)  
}



#%%
mcp_95_u_km2_r100150 <- get_mcp_t("after10r/range100150/CloakedTrajectories_cr100150_r10/")



#write_parquet(as.data.frame(mcp_95_u_km2_r100150), "mcp_metric/mcp_95_u_km2_r100150.parquet")


