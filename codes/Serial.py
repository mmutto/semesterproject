import threading
import serial.tools.list_ports
import time
import numpy as np


class Serial:
    """
    Class for managing serial communication with Teensy 4.1.
    """
    
    def __init__(self, data):
        """
        Initialize the Serial class with main variables.
        """
        self.data = data
        self.status = None
        self.channels = None
        self.threading = None
        self.ThreadStream = None
        self.sensor_values = None

    def serial_ports(self):
        """
        Retrieve the list of available serial ports.
        """
        ports = serial.tools.list_ports.comports()
        self.ports_list = [port.device for port in ports]
        self.ports_list.insert(0, "-")  # Add a default "-" option.

    def serial_open(self, connection):
        """
        Establish a serial communication channel with the Teensy 4.1.
        """
        port = connection.clicked_port.get()
        baud = connection.clicked_baudrate.get()

        try:
            if not hasattr(self, 'ser') or not self.ser.is_open:
                self.ser = serial.Serial(port=port, baudrate=baud, timeout=0.1)
                self.status = True
                print("Serial connection opened successfully.")
            else:
                print("Serial connection already open.")
                self.status = True
        except Exception as e:
            print(f"Failed to open serial connection: {e}")
            self.status = False

    def serial_close(self):
        """
        Close the serial communication channel with the Teensy 4.1.
        """
        try:
            if hasattr(self, 'ser') and self.ser.is_open:
                self.ser.close()
                self.status = False
                print("Serial connection closed successfully.")
            else:
                print("Serial connection was already closed or not initialized.")
        except Exception as e:
            print(f"Error closing serial connection: {e}")
            self.status = False

    def serial_channels(self):
        """
        Retrieve the number of channels from Teensy.
        """
        try:
            self.ser.write(b'N')  # Command 'N' retrieves channel count.
            self.channels = int(self.ser.readline().decode('utf-8').strip())
        except Exception as e:
            print(f"Error retrieving number of channels: {e}")

    def serial_sync(self):
        """
        Synchronize data structures with the Teensy device.
        """
        try:
            self.serial_channels()
            self.data.set_calibration(self)
            self.data.set_values(self)
        except Exception as e:
            print(f"Error during synchronization: {e}")

    def serial_decode(self):
        """
        Decode a single line of data received from Teensy.
        """
        if self.ser.in_waiting > 0:
            line = self.ser.readline().decode('utf-8').strip()
            if line.startswith("<") and line.endswith(">"):
                data_str = line[1:-1]  # Remove markers '<' and '>'.
                data_values = data_str.split(",")  # Split values by comma.
                try:
                    self.sensor_values = np.array([[float(value) for value in data_values]])
                except ValueError:
                    print("Malformed data received:", data_str)
            else:
                print("Unexpected data received:", line)
        else:
            print("No data available.")

    def serial_start(self, setting):
        """
        Start streaming data from Teensy.
        """
        try:
            while setting.experiment.threading or setting.calibration.threading:
                try:
                    self.ser.write(b'S')  # Command 'S' starts streaming.
                    time.sleep(0.01)
                    self.serial_decode()

                    if setting.experiment.threading:
                        self.data.add_time()
                        self.data.add_values(self)
                        self.data.data_shift()

                    elif setting.calibration.threading:
                        index = int(setting.clicked_sensors.get()) - 1
                        self.data.sensor_value_max[0, index] = max(
                            self.data.sensor_value_max[0, index],
                            self.sensor_values[0, index]
                        )
                except Exception as e:
                    print(f"Error during data streaming: {e}")
                    break
        except Exception as e:
            print(f"Failed to start streaming: {e}")

    def serial_stop(self, setting):
        """
        Stop data streaming from Teensy.
        """
        setting.calibration.threading = False
        setting.experiment.threading = False

        try:
            self.ser.write(b'E')  # Command 'E' stops streaming.
            print("Stop command sent.")
        except Exception as e:
            print(f"Failed to send stop command: {e}")
