# load data
akl <- read.csv("H:/DataProcessing/MovementAnonymisation/Output/Clustering/StopDetection/trajectory_stops_A_20_28_04.csv")

# data columns and class
head(akl)
sapply(akl, class)
any(is.na(akl))

# date
library(lubridate)

akl$datetime_sftdf_nz <- (lubridate::as_datetime(akl$datetime, tz = "Pacific/Auckland"))
akl$leaving_datetime_sftdf_nz <- (lubridate::as_datetime(akl$leaving_datetime, tz = "Pacific/Auckland"))

head(akl)

# save
write.csv(akl, "H:/DataProcessing/MovementAnonymisation/Output/Clustering/StopDetection/trajectory_stops_tz_A_20_28_04.csv", row.names=FALSE)
