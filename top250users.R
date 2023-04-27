# load data
akl <- read.csv("C:/Users/mgat650/OneDrive - The University of Auckland/Desktop/data/raw_data/A_20_28_04_rachel.csv")

# data columns and class
head(akl)
sapply(akl, class)
any(is.na(akl))

# check character limit
max(nchar(akl$nzl)) 
max(nchar(akl$hashed_id)) 
max(nchar(akl$hashed_id)) 
max(nchar(akl$unix_timestamp)) 
max(nchar(akl$geom)) 
# latitude
max(nchar(akl$latitude)) 

# https://stackoverflow.com/questions/42122215/fast-way-to-get-numeric-precision-and-scale-n-o-decimal-points-for-a-numeric-v
# Nejc Galof Feb 8 2017
max(nchar(sub(".", "", akl$latitude, fixed=TRUE))) # precision
max(nchar(sub("\\d+\\.?(.*)$", "\\1", akl$latitude))) # scale
# longitude
max(nchar(akl$longitude))
max(nchar(sub(".", "", akl$longitude, fixed=TRUE))) # precision
max(nchar(sub("\\d+\\.?(.*)$", "\\1", akl$longitude))) # scale

# number of unique users
length(unique(akl$hashed_id))
length(akl$longitude)


# date
library(lubridate)
akl$datetime <- (lubridate::as_datetime(akl$unix_timestamp))
head(akl)

akl$datetime_nz <- (lubridate::as_datetime(akl$unix_timestamp, tz = "Pacific/Auckland"))
head(akl)
unique(akl$datetime_nz)

min(akl$datetime_nz)
max(akl$datetime_nz)



# count points by user
library(tidyverse)
akl_usercount <- akl %>% count(hashed_id, sort = TRUE)

mean(akl_usercount$n)
median(akl_usercount$n)
min(akl_usercount$n)
max(akl_usercount$n)
sum(akl_usercount$n)

head(akl_usercount)

# only keep top 250 users
top_akl <- head(akl_usercount, 250)

mean(top_akl$n)
median(top_akl$n)
min(top_akl$n)
max(top_akl$n)
sum(top_akl$n)

head(top_akl)

library(dplyr)
top_akl_mob <- akl %>% filter(hashed_id %in% top_akl$hashed_id)
head(top_akl_mob)

write.csv(top_akl_mob, "C:/Users/mgat650/OneDrive - The University of Auckland/Desktop/data/raw_data/top250users/A_20_28_04_top250.csv", row.names=FALSE)


###### GLOVE
## data
# positioning information in latitude and longitude PAIR, corresponding to antenna location or a random point within the Voronoi cell
# mapped latitude and longitude to a bi-dimensional coordinate system using the Lambert aziimutal equal-area projection
# discretize the resulting positions on a 100 m regular grid

## dataset 1
# 50,000 random users, re-drawn every 2 weeks

# filtering out users with less than 1 sample per day

# merge remaining trajectories from all periods into a single 2-week databse of around 82,000 records (d4d-civ)


## dataset 2
# 320,000 users over a rolling 2-week period

# users are already guaranteed to be active for more than 75% of the 14 day timespan
# filter out users who do not appear in each and every day

# outcome: 287,000 users (d4d-sen)

 