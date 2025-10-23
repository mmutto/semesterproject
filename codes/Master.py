from Interface import Root, Connection
from Serial import Serial
from Data import Data

# Initialize classes: Data, Serial and Root
data = Data()
serial = Serial(data)
root = Root(serial, data)

# Initialize Graphic User Interface by connecting everything together
gui = Connection(root.root, serial, data)

# Start the Graphic User Interface loop
root.root.mainloop()