from profiles import PROFILES

from tkinter import *
from tkinter import messagebox
from PIL import Image, ImageTk

import threading

import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

class Root():
    def __init__(self, serial, data):
        """
        Initializes the main GUI root window.
        """
        self.ser = serial
        self.data = data

        # Setup main Tkinter window
        self.root = Tk()
        self.root.title("Multi-Tactile Sensor Tracking Experiment")
        self.root.geometry("1400x700")
        self.root.config(bg="white")

        # Set the window icon
        icon = PhotoImage(file="codes/images/bear.png")
        self.root.iconphoto(True, icon)

        # Callback to handle window close
        self.root.protocol("WM_DELETE_WINDOW", self.close_window)

    def close_window(self):
        """
        Handle actions when the window is closed.
        """
        print("Closing the window.")
        try:
            if self.data.save_check:
                export = messagebox.askyesno("Export Data", "Do you want to export the saved data before exiting?")
                if export:
                    self.data.export_csv()
            self.ser.serial_close()
        except:
            pass
        self.ser.threading = False
        self.root.destroy()

class Connection():
    def __init__(self, root, serial, data):
        """
        Handles the connection interface between GUI and Teensy.
        """
        self.root = root
        self.ser = serial
        self.data = data

        # Baudrate options
        self.bds = ["-", "115200"]

        # Frame for connection interface
        self.frame = LabelFrame(root, text="Teensy 4.1 connection", padx=5, pady=5, bg="white")

        # Labels and dropdown menus for ports and baudrates
        self.label_port = Label(self.frame, text="Available Port(s):", bg="white", width=15, anchor="w")
        self.portsMenu()
        self.label_baudrate = Label(self.frame, text="Baudrate:", bg="white", width=15, anchor="w")
        self.baudrateMenu()

        # Buttons for connection and refresh
        self.btn_connect = Button(self.frame, text="Connect", width=10, state="disabled", command=self.serial_connect)
        self.btn_refresh = Button(self.frame, text="Refresh", width=10, command=self.serial_refresh)

        # Display the connection interface
        self.display_connection()

    def portsMenu(self):
        """
        Setup the dropdown menu for selecting available ports.
        """
        self.ser.serial_ports()
        self.clicked_port = StringVar()
        self.clicked_port.set(self.ser.ports_list[0])
        self.drop_ports = OptionMenu(
            self.frame, self.clicked_port, *self.ser.ports_list, command=lambda _: self.enable_connect()
        )
        self.drop_ports.config(width=10)

    def baudrateMenu(self):
        """
        Setup the dropdown menu for selecting baud rates.
        """
        self.clicked_baudrate = StringVar()
        self.clicked_baudrate.set(self.bds[0])
        self.drop_baudrate = OptionMenu(
            self.frame, self.clicked_baudrate, *self.bds, command=lambda _: self.enable_connect()
        )
        self.drop_baudrate.config(width=10)
    
    def display_connection(self):
        """
        Display the connection interface elements.
        """
        self.frame.grid(row=0, column=0, sticky="nw", padx=10, pady=10)
        self.label_port.grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.drop_ports.grid(row=0, column=1, padx=5, pady=5)
        self.label_baudrate.grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.drop_baudrate.grid(row=1, column=1, padx=5, pady=5)
        self.btn_refresh.grid(row=2, column=1, padx=5, pady=5)
        self.btn_connect.grid(row=2, column=0, padx=5, pady=5)

    def enable_connect(self):
        """
        Enable the connect button if valid port and baudrate are selected.
        """
        if "-" in [self.clicked_port.get(), self.clicked_baudrate.get()]:
            self.btn_connect["state"] = "disabled"
        else:
            self.btn_connect["state"] = "active"

    def serial_connect(self):
        """
        Handle connect/disconnect actions.
        """
        if self.btn_connect["text"] == "Connect":
            self.ser.serial_open(self)

            if self.ser.status:
                self.btn_connect["text"] = "Disconnect"
                self.btn_refresh["state"] = "disable"
                self.drop_ports["state"] = "disable"
                self.drop_baudrate["state"] = "disable"

                print("Successful serial connection.")
                ConnectMsg = f"Successful serial connection using {self.clicked_port.get()} at baudrate {self.clicked_baudrate.get()}"
                messagebox.showinfo("Connection Successful", ConnectMsg)

                self.set = Set(self.root, self.ser, self.data)
            else:
                ErrorMsg = f"Failed to establish communication with {self.clicked_port.get()}"
                messagebox.showerror("Connection Failed", ErrorMsg)

        else:
            self.ser.threading = False
            self.ser.serial_close()
            self.data.clear_data(self)
            self.set.undisplay_settings()
            self.data.export_csv()

            self.btn_connect["text"] = "Connect"
            self.btn_refresh["state"] = "active"
            self.drop_ports["state"] = "active"
            self.drop_baudrate["state"] = "active"

    def serial_refresh(self):
        """
        Refresh the available ports.
        """
        print("Refreshing...")
        self.clicked_baudrate.set(self.bds[0])
        self.drop_ports.destroy()
        self.portsMenu()
        self.drop_ports.grid(column=2, row=2, padx=20, pady=5)

class Set:
    """
    Class to manage experiment settings, including sensor selection and calibration.
    """

    def __init__(self, root, serial, data):
        """
        Initialize the settings interface and related components.
        """
        self.root = root
        self.ser = serial
        self.data = data
        self.save = False  # Save data flag

        # Nested classes for calibration and experiment management
        self.calibration = self.Calibration(self)
        self.experiment = self.Experiment(self)

        # Create the settings frame
        self.frame = LabelFrame(root, text="Settings", padx=5, pady=5, bg="white", width=60)

        self.label_sensor = Label(self.frame, text="Sensor:", bg="white", width=15, anchor="w")
        self.sensorsMenu()

        self.save = IntVar()
        self.save_check = Checkbutton(self.frame, text="Save data", variable=self.save,
                                      onvalue=1, offvalue=0, bg="white", state="disabled",
                                      command=self.save_data)

        # Synchronize serial connection
        self.ser.serial_sync()

        # Display settings, calibration, and experiment controls
        self.display_settings()
        self.calibration.display_calibration(self.frame)
        self.experiment.display_experiment(self.frame)
    
    def sensorsMenu(self):
        """
        Set up the sensor selection OptionMenu.
        """
        self.clicked_sensors = StringVar()
        sensors = ["-"] + [str(i) for i in range(1, 11)]  # Sensor options from 1 to 10
        self.clicked_sensors.set(sensors[0])  # Default selection
        self.drop_sensor = OptionMenu(
            self.frame, self.clicked_sensors, *sensors, command=lambda _: self.enable_experiment())
        self.drop_sensor.config(width=10)

    def display_settings(self):
        """
        Display widgets for selecting sensor, enabling save, and other settings.
        """
        self.frame.grid(row=1, column=0, sticky="nw", padx=10, pady=10)

        self.label_sensor.grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.drop_sensor.grid(row=0, column=0, padx=5, pady=5)

        self.selected_profile = StringVar()
        self.selected_profile.set("-")
        self.profiles_menu = OptionMenu(
            self.frame, self.selected_profile, *PROFILES.keys(), command=lambda _: self.enable_experiment())
        self.profiles_menu.config(width=10)
        self.profiles_menu.grid(row=0, column=1, padx=5, pady=5)

        self.save_check.grid(row=0, column=2)

    def undisplay_settings(self):
        """
        Remove all widgets and clean up the settings frame.
        """
        for widget in self.frame.winfo_children():
            widget.destroy()
        self.frame.destroy()
        self.experiment.disp.display_destroy()

    def enable_experiment(self):
        """
        Enable the experiment start button if calibration is done and valid sensor/profile is selected.
        """
        if self.clicked_sensors.get() == "-" or self.selected_profile.get() == "-":
            self.calibration.btn_start["state"] = "disabled"
            self.save_check["state"] = "disabled"
        else:
            self.calibration.btn_start["state"] = "active"
            self.save_check["state"] = "active"

        if self.save.get():
            self.data.save_experiment(self)
            self.update_last_saved_sensor()
            self.update_last_saved_profile()

    def save_data(self):
        """
        Start or stop saving experiment data.
        """
        if self.save.get() == 1:
            print("Saving data started.")
            self.data.save_check = True
            self.experiment.btn_clear["text"] = "Save Experiment"
        else:
            print("Saving data stopped.")
            self.data.save_check = False
            self.data.save_experiment(self)
            self.data.export_csv()

    def update_last_saved_sensor(self):
        """
        Update the last saved sensor when the clicked sensor changes.
        """
        try:
            self.data.saved_sensor = int(self.clicked_sensors.get()) - 1
        except ValueError:
            self.data.saved_sensor = None
            print("No valid sensor selected.")

    def update_last_saved_profile(self):
        """
        Update the last saved profile when the selected profile changes.
        """
        try:
            self.data.saved_profile = self.selected_profile.get()
        except ValueError:
            self.data.saved_profile = None
            print("No valid profile selected.")

    class Calibration(): # Nested Class
        def __init__(self, parent):
            """
            Handles calibration-related functionality.
            """
            self.parent = parent
            self.ser = parent.ser
            self.data = parent.data
            self.calibrated_sensors = []
            self.threading = False

        def display_calibration(self, parent_frame):
            """
            Create Calibration controls within the given frame.
            """
            self.frame = LabelFrame(parent_frame, text="Calibration", padx=5, pady=5, bg="white")
            self.frame.grid(row=2, column=0, padx=5, pady=5, sticky="w")

            self.btn_start = Button(self.frame, text="Start", state="disabled", command=self.start)
            self.btn_start.grid(row=0, column=0, padx=5, pady=5)
            self.btn_stop = Button(self.frame, text="Stop", state="disabled", command=self.stop)
            self.btn_stop.grid(row=0, column=1, padx=5, pady=5)

        def start(self):
            """
            Start the calibration process for the selected sensor.
            """
            if self.parent.clicked_sensors.get() == "-":
                print("Select a sensor for calibration.")
                CalibrationMsg = f"Select a sensor!"
                messagebox.showinfo("showinfo", CalibrationMsg)
                return

            self.threading = True
            self.ThreadCalibration = threading.Thread(
                target=self.ser.serial_start, args=(self.parent,), daemon=True)
            self.ThreadCalibration.start()

            self.btn_start["state"] = "disabled"
            self.btn_stop["state"] = "active"

        def stop(self):
            """
            Stop the calibration process.
            """
            self.ser.serial_stop(self.parent)
            self.btn_start["state"] = "active"
            self.btn_stop["state"] = "disabled"

            self.calibrated_sensors.append(int(self.parent.clicked_sensors.get()))
            
            if int(self.parent.clicked_sensors.get()) in self.calibrated_sensors:
                self.parent.experiment.btn_start["state"] = "active"
                self.parent.experiment.btn_clear["state"] = "active"

    class Experiment: # Nested Class
        """
        Manages experiment-related settings and functionality.
        """
        def __init__(self, parent):
            """
            Initialize experiment-related controls and variables.
            """
            self.parent = parent
            self.ser = parent.ser
            self.data = parent.data
            self.threading = False  # Experiment threading flag

            self.amplitude = DoubleVar(value=50.0)
            self.frequency = DoubleVar(value=0.1)
            self.offset = DoubleVar(value=25)

            self.disp = Display(self.parent.root, self.ser, self.data)  # Visualization instance

        def display_experiment(self, parent_frame):
            """
            Create experiment controls in the parent frame.
            """
            self.frame = LabelFrame(parent_frame, text="Experiment", padx=5, pady=5, bg="white")
            self.frame.grid(row=3, column=0, padx=5, pady=5, sticky="w")

            self.btn_start = Button(self.frame, text="Start", state="disabled", command=self.start)
            self.btn_start.grid(row=0, column=0, padx=5, pady=5)
            self.btn_stop = Button(self.frame, text="Stop", state="disabled", command=self.stop)
            self.btn_stop.grid(row=0, column=1, padx=5, pady=5)
            self.btn_clear = Button(self.frame, text="Clear", state="disabled", command=self.clear)
            self.btn_clear.grid(row=0, column=2, padx=5, pady=5)

            Label(self.frame, text="Amplitude:").grid(row=1, column=0, padx=5, pady=5)
            Entry(self.frame, textvariable=self.amplitude).grid(row=1, column=1, padx=5, pady=5)

            Label(self.frame, text="Frequency:").grid(row=2, column=0, padx=5, pady=5)
            Entry(self.frame, textvariable=self.frequency).grid(row=2, column=1, padx=5, pady=5)

            Label(self.frame, text="Offset:").grid(row=3, column=0, padx=5, pady=5)
            Entry(self.frame, textvariable=self.offset).grid(row=3, column=1, padx=5, pady=5)

            # Display experiment image
            img = Image.open("codes/images/hand.png")
            img = img.resize((150, 150), Image.Resampling.LANCZOS)
            self.img_photo = ImageTk.PhotoImage(img)
            self.image_label = Label(self.frame, image=self.img_photo, bg="white")
            self.image_label.grid(row=4, column=0, columnspan=4, pady=10)

        def start(self):
            """
            Start the experiment and data streaming.
            """
            self.threading = True
            self.ser.ThreadStream = threading.Thread(
                target=self.ser.serial_start, args=(self.parent,), daemon=True)
            self.ser.ThreadStream.start()

            self.update_chart()
            self.btn_start["state"] = "disabled"
            self.btn_stop["state"] = "active"

        def stop(self):
            """
            Stop the experiment and data streaming.
            """
            self.ser.serial_stop(self.parent)
            self.btn_start["state"] = "active"
            self.btn_start["text"] = "Proceed"
            self.btn_stop["state"] = "disabled"

        def clear(self):
            """
            Clear data and reset the experiment.
            """
            self.stop()
            if self.parent.save.get():
                self.data.save_experiment(self.parent)

            self.data.set_values(self.parent.ser)
            self.disp.line.set_xdata([])
            self.disp.line.set_ydata([])
            self.disp.profile.set_xdata([])
            self.disp.profile.set_ydata([])

            self.disp.plot.set_xlim(0, self.data.time_range)
            self.disp.plot.set_ylim(0, 100)
            self.disp.canvas.draw()

            self.btn_start["text"] = "Start"

        def update_chart(self):
            """
            Dynamically update the experiment chart.
            """
            try:
                if self.threading:
                    index = int(self.parent.clicked_sensors.get()) - 1
                    profile = PROFILES.get(self.parent.selected_profile.get())

                    self.disp.line.set_xdata(self.data.time)
                    self.disp.line.set_ydata(
                        self.data.sensor_values[index, :] / self.data.sensor_value_max[0, index] * 100
                    )
                    self.disp.profile.set_xdata(self.data.time)
                    self.disp.profile.set_ydata(
                        profile(t=self.data.time, amplitude=self.amplitude.get(),
                                frequency=self.frequency.get(), offset=self.offset.get())
                    )

                    self.disp.plot.set_ylim([0, 100])
                    self.disp.plot.set_autoscalex_on(True)
                    self.disp.plot.set_autoscaley_on(False)

                    self.disp.plot.relim()
                    self.disp.plot.autoscale_view()
                    self.disp.canvas.draw()

            except Exception as e:
                print(f"Error updating chart: {e}")
            
            self.parent.root.after(100, self.update_chart)  # Update every 100 ms


class Display:
    """
    Class to handle the visualization of real-time sensor data and tracking references.
    """
    def __init__(self, root, serial, data):
        """
        Initialize the plotting area and related components.
        """
        self.root = root
        self.ser = serial
        self.data = data

        # Create a frame for the plot
        self.frame = LabelFrame(self.root, text="Plot", padx=5, pady=5, bg="white")
        self.frame.grid(row=0, column=1, rowspan=5, sticky="nsew", padx=10, pady=10)  # Positioned on the right side

        # Create a matplotlib figure and add it to the frame
        self.fig = plt.Figure(figsize=(8, 6), dpi=100)  # 8x6 inches, 100 DPI
        self.plot = self.fig.add_subplot(111)  # Add a single subplot to the figure

        # Embed the matplotlib figure into Tkinter using FigureCanvasTkAgg
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.frame)
        self.canvas.get_tk_widget().grid(row=0, column=0, padx=5, pady=5)

        # Initialize variables for dynamic plotting
        self.line, = self.plot.plot([], [], color="blue", label="Sensor Data")  # Line for sensor data
        self.profile, = self.plot.plot([], [], color="red", label="Tracking Reference")  # Line for tracking reference

        # Configure plot appearance
        self.plot.set_xlim(0, 10)  # X-axis range (0 to 10 seconds)
        self.plot.set_ylim(0, 100)  # Y-axis range (0% to 100% MVC)
        self.plot.set_title("Real-Time Data")
        self.plot.set_xlabel("Time (s)")
        self.plot.set_ylabel("MVC (%)")
        self.plot.legend()  # Add legend to differentiate lines

    def display_destroy(self):
        """
        Destroy the plot and its associated GUI elements.
        """
        self.fig.clear()  # Clear the matplotlib figure
        self.canvas.get_tk_widget().destroy()  # Remove the canvas widget from Tkinter
        self.frame.destroy()  # Destroy the frame containing the plot

# These classes will only be instantiated automatically if the file is executed directly
if __name__ == "__main__":                                                                          
    Root()
    Connection()
    Set()
    Display()