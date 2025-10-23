import time
import numpy as np
import csv
import os

class Data:
    """
    Class for managing data for plotting and exporting.
    """
    
    def __init__(self):
        """
        Initialize the main variables for the Data class.
        """
        self.sensor_values = None                                       # Current sensor values used for plotting
        self.time = None                                                # Current time vector for plotting
        self.time_range = 10                                            # Time window for plotting purposes (TUNABLE)

        self.full_time = None                                           # Complete time vector for saving
        self.full_sensor_values = None                                  # Complete sensor values for saving

        self.saved_data = []                                            # List to store saved experiment states
        self.saved_sensor = None                                        # Last saved sensor
        self.saved_profile = None                                       # Last saved profile
        self.sensor_value_max = None                                    # Max values for each sensor

    def set_values(self, serial):
        """
        Initialize data array for sensor values and time.
        """
        # Initialize time array and set reference time for relative timestamps
        self.time = np.zeros(1)
        self.time_reference = None                                      
        self.sensor_values = np.zeros([serial.channels, 1])
        # Initilaize data array according to the number of channels defined on the Teensy 4.1 code
        self.full_time = np.zeros(1)
        self.full_sensor_values = np.zeros([serial.channels, 1])

    def set_calibration(self, serial):
        """
        Initialize the maximum value array for calibration.
        """
        # Initialize array for maximal sensor values according to the number of channels defined on the Teensy 4.1 code
        self.sensor_value_max = np.zeros([1, serial.channels])

    def add_time(self):
        """
        Add a timestamp to the time array.
        """
        # Check if the reference time has already been set
        if self.time_reference is None:
            self.time_reference = time.perf_counter()
        # Add time value to both (plotting and storing) time arrays
        current_time = time.perf_counter() - self.time_reference
        self.time = np.hstack((self.time, current_time)) 
        self.full_time = np.hstack((self.full_time, current_time))

    def add_values(self, serial):
        """
        Add the latest sensor values to the data array.
        """
        # Add time value to both (plotting and storing) sensor values arrays
        self.sensor_values = np.hstack((self.sensor_values, serial.sensor_values.T))
        self.full_sensor_values = np.hstack((self.full_sensor_values, serial.sensor_values.T)) 

    def data_shift(self):
        """
        Keep only the most recent data within the defined time range for plotting.
        """
        # Remove first elements from time and data arrays to keep constant plotting window
        if (self.time[-1] - self.time[0]) > self.time_range:
            self.time = self.time[1:] 
            self.sensor_values = self.sensor_values[:, 1:]

    def clear_data(self, serial):
        """
        Clear the current experiment data and time arrays.
        """
        # Empty both time and data arrays for plotting
        self.time = []
        self.sensor_values = np.empty((serial.ser.channels, 0))

    def save_experiment(self, setting):
        """
        Save the current experiment state, including selected sensor data and settings in a format ready to be exported in a .csv file.
        """
        try:
            # Get setting state.
            if self.saved_sensor is None or self.saved_profile is None:
                self.saved_sensor = int(setting.clicked_sensors.get()) - 1
                self.saved_profile = setting.selected_profile.get()

            index = self.saved_sensor
            sensor_data = self.full_sensor_values[index, :].tolist()
            max_value = self.sensor_value_max[0, index]
            profile = self.saved_profile

            # Append experiment time, data and settings
            self.saved_data.append({
                "clicked_sensor": index + 1,
                "max_value": max_value,
                "profile": profile,
                "amplitude": setting.experiment.amplitude.get(), 
                "frequency": setting.experiment.frequency.get(), 
                "offset": setting.experiment.offset.get(),
                "time": self.full_time.tolist(),  
                "sensor_values": sensor_data, 
            })
            print(f"Experiment state saved: Sensor {index + 1}, Profile: {profile}")

        except ValueError:
            print("Invalid sensor selection.")
        except IndexError as e:
            print(f"IndexError in save_experiment: {e}. Possibly clicked_sensors index is out of range.")
        except Exception as e:
            print(f"Error saving experiment: {e}")

    def export_csv(self):
        """
        Export all saved experiment data to a .csv file in the `experiments` folder.
        """
        if not self.saved_data:
            print("No data to export.")
            return
        
        try:
            # Ensure the `experiments` folder exists
            export_folder = os.path.join(os.getcwd(), "experiments")
            os.makedirs(export_folder, exist_ok=True)

            # Create a unique filename based on the current timestamp
            filename = os.path.join(export_folder, f"experiment_{int(time.time())}.csv")

            # Write data to the CSV file
            with open(filename, mode='w', newline='') as file:
                writer = csv.DictWriter(file, fieldnames=self.saved_data[0].keys())
                writer.writeheader()
                writer.writerows(self.saved_data)

            print(f"Experiment data exported to {filename}.")
        except Exception as e:
            print(f"Failed to export data: {e}")
