import os
import netCDF4 as nc
import numpy as np
import pandas as pd
import logging

# Fix directory paths to match Jupyter environment
data_directory = os.path.join(os.getcwd(), "bkl_FUEL_EXPLOITATION_emi_nc") ## NC数据来源
output_dir = os.path.join(os.getcwd(), "CSV_Output_36_Cities")  ## 数据输出的文件夹

# Debugging: Check file existence
print("Current Jupyter Notebook Directory:", os.getcwd())

if not os.path.exists(data_directory):
    print("ERROR: NetCDF data directory NOT found:", data_directory)
else:
    print("NetCDF directory found:", data_directory)

# Ensure output directory exists
os.makedirs(output_dir, exist_ok=True)

# Check if any NetCDF files exist
netcdf_files = [os.path.join(data_directory, f) for f in os.listdir(data_directory) if f.endswith('.nc')]
if not netcdf_files:
    print("ERROR: No NetCDF files found in:", data_directory)
else:
    print(f"Found {len(netcdf_files)} NetCDF files in {data_directory}.")

# Load predefined latitude-longitude points (your cities' grid)
grid_file = "all_cities_grid.csv"  # Path to your generated grid data
df_points = pd.read_csv(grid_file)

# Ensure longitude values match NetCDF format (-180 to 180 instead of 0-360)
df_points["longitude"] = df_points["longitude"].apply(lambda x: x - 360 if x > 180 else x)

# Configure logging to display information and error messages
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def read_netcdf(file_path, variables=['lat', 'lon', 'emissions']):
    """Read a NetCDF file and extract specified variables."""
    if not os.path.exists(file_path):
        logging.error(f"File does not exist: {file_path}")
        raise FileNotFoundError(f"File does not exist: {file_path}")

    with nc.Dataset(file_path, mode='r') as dataset:
        logging.info(f"Opened NetCDF file: {file_path}")
        
        available_vars = dataset.variables.keys()
        for var in variables:
            if var not in available_vars:
                logging.error(f"Variable '{var}' not found in dataset.")
                raise KeyError(f"Variable '{var}' not found in dataset.")
        
        # Extract data
        data = {var: dataset.variables[var][:] for var in variables}
        
        # Convert time if available
        if 'time' in dataset.dimensions:
            times = dataset.variables['time'][:]
            data['time'] = times
            logging.info(f"Detected {len(times)} time steps.")
        
        return data

def handle_fill_values(emissions_var, dataset):
    """Mask missing or invalid emissions data using fill values."""
    if '_FillValue' in dataset.variables['emissions'].ncattrs():
        fill_value = dataset.variables['emissions']._FillValue
        emissions_var = np.where(emissions_var == fill_value, np.nan, emissions_var)  # Replace fill values with NaN
        logging.info(f"Masked fill values: {fill_value}")
    else:
        emissions_var = np.where(np.isnan(emissions_var), np.nan, emissions_var)  # Handle NaNs
    return emissions_var

def find_nearest_index(array, value):
    """Find the nearest index in an array for a given value."""
    idx = np.abs(array - value).argmin()
    logging.info(f"Nearest index for {value}: {idx} (grid value: {array[idx]})")
    return idx

def extract_emissions_at_points(netcdf_file, df_points):
    """Extract full time-series emission data for all grid points."""
    data = read_netcdf(netcdf_file)
    lat_vals = data['lat']
    lon_vals = data['lon']
    emissions = data['emissions']
    
    results = []
    
    # Handle time if available
    times = data.get("time", None)
    if times is not None:
        with nc.Dataset(netcdf_file, mode='r') as dataset:
            time_units = dataset.variables['time'].units
            time_calendar = dataset.variables['time'].calendar if 'calendar' in dataset.variables['time'].ncattrs() else 'standard'
            times_converted = nc.num2date(times, units=time_units, calendar=time_calendar)
        time_steps = [t.strftime('%Y-%m-%d') for t in times_converted]
    else:
        time_steps = [None]
    
    # Iterate over time steps if applicable
    for time_idx, time_step in enumerate(time_steps):
        logging.info(f"Processing time step: {time_step if time_step else 'No time'}")

        if times is not None:
            emissions_t = emissions[time_idx, :, :]  # Assuming 'time' is the first dimension
        else:
            emissions_t = emissions  # No time dimension

        # Handle fill values before extracting data
        with nc.Dataset(netcdf_file, mode='r') as dataset:
            emissions_t = handle_fill_values(emissions_t, dataset)

        # Iterate over each point in df_points
        for _, row in df_points.iterrows():
            lat_idx = find_nearest_index(lat_vals, row["latitude"])
            lon_idx = find_nearest_index(lon_vals, row["longitude"])

            emission_value = emissions_t[lat_idx, lon_idx]

            results.append({
                "city": row["city"],
                "latitude": row["latitude"],
                "longitude": row["longitude"],
                "time": time_step,
                "emission_flux_ton": emission_value
            })
    
    return pd.DataFrame(results)

def process_all_files(data_directory, output_dir, df_points):
    """Extract full time-series emissions for all NetCDF files in a directory."""
    try:
        os.makedirs(output_dir, exist_ok=True)
        all_dfs = []

        netcdf_files = [os.path.join(data_directory, f) for f in os.listdir(data_directory) if f.endswith('.nc')]
        logging.info(f"Found {len(netcdf_files)} NetCDF files to process.")

        for file_idx, file_path in enumerate(netcdf_files, start=1):
            logging.info(f"Processing file {file_idx}/{len(netcdf_files)}: {file_path}")
            df = extract_emissions_at_points(file_path, df_points)
            all_dfs.append(df)

        # Combine and save results
        if all_dfs:
            final_df = pd.concat(all_dfs, ignore_index=True)
            output_file = os.path.join(output_dir, "Fuel.csv")  ##输出文件
            final_df.to_csv(output_file, index=False)
            logging.info(f"Exported extracted emissions data to {output_file}.")
        else:
            logging.warning("No data extracted.")

    except Exception as e:
        logging.error(f"Error occurred: {e}")

if __name__ == "__main__":
    logging.info("Starting extraction process...")
    process_all_files(data_directory, output_dir, df_points)
