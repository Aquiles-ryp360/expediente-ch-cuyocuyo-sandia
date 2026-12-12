This repository contains the PISCO_HyM_GR2M (version 1.1) product
#===============================================================================

Monthly data for the variables of: precipitation (PR - mm/month), actual evapotranspiration (AE - mm/month), soil moisture (SM - mm/month), runoff (RU - mm/month), and discharge (QR m3/s); are generated for the period between January 1981 to March 2020.

The data are associated with a COMID for each sub-basin (PR, AE, SM, RU) and river stream (QR). To identify a COMID of interest you can review the shapefiles' attribute table provided in the file named 'shapefile.rar'. Also you can find an specific COMID in the following map: https://hllauca.github.io/PISCO_HyM_GR2M_map/

The data is available in text format ('data.rar' file) and netCDF ('netcdf.rar' file).

The data in text format is stored by variable and by date: 'Variable_PISCO_HyM_GR2M_v1.1_YearMonth.txt'. For instance, the file 'QR_PISCO_HyM_GR2M_v1.1_202003.txt' corresponds to the discharge data (QR) for March 2020 (202003) and contains discharge values ​​for all COMIDs.

The data in netCDF format is stored in an array for each variable, where each matrix (variable) has the format of COMID (rows) x time (columns). A file called 'How_read_netcdf.R ' is provided for reading the netCDF file.

Queries and suggestions contact to: hllauca@senamhi.gob.pe / hllauca@gmail.com