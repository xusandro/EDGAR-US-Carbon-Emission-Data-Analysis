# Griddata Output_Local_Monthly

import os
import netCDF4 as nc
import numpy as np
import pandas as pd
import logging

# Filepath
data_directory = r"D:\Research\Postdoc-Cornell\Dataset\Emission Data\EDGAR Data\Gridmap Data\Gridmap_monthly_data\bkl_POWER_INDUSTRY_emi_nc"
output_dir = r"D:\Research\Postdoc-Cornell\Dataset\Emission Data\EDGAR Data\Output\CSV_Output_NewYork"

# Sptial Scope - NY
NY_LAT_MIN = 40.2
NY_LAT_MAX = 45.0
NY_LON_MIN = -79.7
NY_LON_MAX = -72.2


# Configure logging to display information and error messages
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def get_folder_name_after_prefix(directory, prefix='bkl_'):
    # Extracts the word after 'bkl_' and before the next underscore '_'
    base_name = os.path.basename(directory.rstrip(os.sep))
    if base_name.startswith(prefix):
        remainder = base_name[len(prefix):]
        next_underscore_index = remainder.find('_')
        if next_underscore_index != -1:
            return remainder[:next_underscore_index]
        else:
            return remainder  # No further underscore, return the rest
    else:
        return base_name

def read_netcdf(file_path, variables=['lat', 'lon', 'emissions']):
    # Read the NetCDF file and extract specified variables
    if not os.path.exists(file_path):
        logging.error(f"File does not exist: {file_path}")
        raise FileNotFoundError(f"File does not exist: {file_path}")

    with nc.Dataset(file_path, mode='r') as dataset:
        logging.info(f"Opened NetCDF file: {file_path}")
        available_vars = dataset.variables.keys()
        logging.info(f"Available variables in the dataset: {list(available_vars)}")
        
        for var in variables:
            if var not in available_vars:
                logging.error(f"Variable '{var}' not found in the dataset.")
                raise KeyError(f"Variable '{var}' not found in the dataset.")
        
        data = {var: dataset.variables[var][:] for var in variables}
        
        # Check for time dimension
        if 'time' in dataset.dimensions:
            times = dataset.variables['time'][:]
            data['time'] = times
            logging.info(f"Detected time dimension with {len(times)} time steps.")
        else:
            logging.info("No time dimension detected in the dataset.")
        
        return data

def handle_fill_values(emissions_var, dataset, time_step=None):
    # Handle fill values and mask invalid data in the emission variable
    if '_FillValue' in dataset.variables['emissions'].ncattrs():
        fill_value = dataset.variables['emissions']._FillValue
        emi = np.ma.masked_where(emissions_var == fill_value, emissions_var)
        logging.info(f"Time step '{time_step}' - Fill value found and masked: {fill_value}")
    else:
        emi = np.ma.masked_invalid(emissions_var)
        logging.info(f"Time step '{time_step}' - No fill value found; invalid data masked.")
    return emi

def flatten_data(lat, lon, emissions, time_step=None):
    # Flatten 2D raster data into 1D arrays
    lat_flat = np.repeat(lat, len(lon))
    lon_flat = np.tile(lon, len(lat))
    flux_flat = emissions.flatten()
    
    additional_info = {}
    if time_step:
        time_flat = np.full_like(flux_flat, time_step, dtype=object)
        additional_info['Time'] = time_flat
    
    return lat_flat, lon_flat, flux_flat, additional_info

def create_dataframe(lat_flat, lon_flat, flux_flat, additional_info=None):
    # Create a Pandas DataFrame from flattened data and remove invalid entries
    data = {
        'Latitude': lat_flat,
        'Longitude': lon_flat,
        'Emission_Flux_ton': flux_flat  # Units: tons
    }
    if additional_info:
        data.update(additional_info)
    
    df = pd.DataFrame(data)
    initial_shape = df.shape
    df = df.dropna()
    final_shape = df.shape
    logging.info(f"Removed invalid data. DataFrame shape changed from {initial_shape} to {final_shape}.")
    return df

def process_all_files(data_directory, output_dir):
    # Main function to process all NetCDF files in the directory
    try:
        # Get the output file name based on the folder name
        folder_name = get_folder_name_after_prefix(data_directory, prefix='bkl_')
        output_file_name = f"{folder_name}_Monthly_NY_GridData.csv"
        ny_output_path = os.path.join(output_dir, output_file_name)
        logging.info(f"Output file will be: {ny_output_path}")

        all_dfs = []

        # List all NetCDF files in the directory
        netcdf_files = [os.path.join(data_directory, f) for f in os.listdir(data_directory) if f.endswith('.nc')]
        logging.info(f"Found {len(netcdf_files)} NetCDF files to process.")

        for file_idx, file_path in enumerate(netcdf_files, start=1):
            logging.info(f"Processing file {file_idx}/{len(netcdf_files)}: {file_path}")

            # Read NetCDF data
            data = read_netcdf(file_path)
            lat = data['lat']
            lon = data['lon']
            emissions_var = data['emissions']
            times = data.get('time', None)

            # Convert longitude from (-180, 180) to (0, 360) if necessary
            if np.any(lon < 0):
                lon = np.where(lon < 0, lon + 360, lon)
                logging.info("Converted longitudes from (-180, 180) to (0, 360) range.")

            # Convert longitudes to 0-360 range
            NY_LON_MIN_360 = NY_LON_MIN + 360 if NY_LON_MIN < 0 else NY_LON_MIN
            NY_LON_MAX_360 = NY_LON_MAX + 360 if NY_LON_MAX < 0 else NY_LON_MAX

            # Find latitude indices within spatial bounds
            lat_indices = np.where((lat >= NY_LAT_MIN) & (lat <= NY_LAT_MAX))[0]
            if len(lat_indices) == 0:
                logging.error("No latitude indices found within the specified New York State range.")
                raise ValueError("Latitude range for New York State does not match dataset.")
            logging.info(f"Found {len(lat_indices)} latitude indices within New York State bounds.")

            # Find longitude indices within spatial bounds
            lon_indices = np.where((lon >= NY_LON_MIN_360) & (lon <= NY_LON_MAX_360))[0]
            if len(lon_indices) == 0:
                logging.error("No longitude indices found within the specified New York State range.")
                raise ValueError("Longitude range for New York State does not match dataset.")
            logging.info(f"Found {len(lon_indices)} longitude indices within New York State bounds.")

            # Handle time dimension if present
            if times is not None:
                with nc.Dataset(file_path, mode='r') as dataset:
                    time_units = dataset.variables['time'].units
                    time_calendar = dataset.variables['time'].calendar if 'calendar' in dataset.variables['time'].ncattrs() else 'standard'
                    times_converted = nc.num2date(times, units=time_units, calendar=time_calendar)
                time_steps = [t.strftime('%Y-%m-%d') for t in times_converted]
                logging.info(f"List of time steps: {time_steps}")

                for idx, time_step in enumerate(time_steps):
                    logging.info(f"Processing time step: {time_step} ({idx+1}/{len(time_steps)})")
                    emissions_data = emissions_var[idx, :, :]  # Assuming 'time' is the first dimension

                    # Slice emissions data for target space
                    emissions_ny = emissions_data[np.ix_(lat_indices, lon_indices)]

                    # Handle fill values
                    with nc.Dataset(file_path, mode='r') as dataset:
                        emi = handle_fill_values(emissions_ny, dataset, time_step=time_step)

                    # Extract corresponding lat and lon values
                    lat_subset = lat[lat_indices]
                    lon_subset = lon[lon_indices]

                    # Flatten data
                    lat_flat, lon_flat, flux_flat, additional_info = flatten_data(
                        lat_subset, lon_subset, emi, time_step=time_step)

                    # Create DataFrame
                    df = create_dataframe(lat_flat, lon_flat, flux_flat, additional_info=additional_info)
                    all_dfs.append(df)
            else:
                # No time dimension
                logging.info("Processing emissions data without 'time' dimension.")

                # Slice emissions data for NY State
                emissions_ny = emissions_var[np.ix_(lat_indices, lon_indices)]

                # Handle fill values
                with nc.Dataset(file_path, mode='r') as dataset:
                    emi = handle_fill_values(emissions_ny, dataset)


                # Extract corresponding lat and lon values
                lat_subset = lat[lat_indices]
                lon_subset = lon[lon_indices]

                # Flatten data
                lat_flat, lon_flat, flux_flat, _ = flatten_data(lat_subset, lon_subset, emi)

                # Create DataFrame
                df = create_dataframe(lat_flat, lon_flat, flux_flat)
                all_dfs.append(df)

        # Concatenate all DataFrames
        if all_dfs:
            final_df = pd.concat(all_dfs, ignore_index=True)
            # Export the final DataFrame to CSV
            final_df.to_csv(ny_output_path, index=False)
            logging.info(f"Exported New York State emissions data to {ny_output_path}.")
            logging.info("Data export to CSV completed successfully.")
        else:
            logging.warning("No data to export after processing all files.")

    except Exception as e:
        logging.error(f"An error occurred during processing: {e}")
    finally:
        logging.info("Processing complete.")

if __name__ == "__main__":

    # Ensure the output directory exists
    os.makedirs(output_dir, exist_ok=True)
    logging.info(f"Output directory verified or created: {output_dir}")

    # Run the main processing function
    process_all_files(data_directory, output_dir)
