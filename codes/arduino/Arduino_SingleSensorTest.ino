// Constants
int numChannels = 8;  //10                                                 // Number of sensors connected (change based on configuration)
int sensorPins[] = {A0, A1, A2, A3, A4, A5, A6, A9};   //  {A5, A6, A9}         // Analog sensor pins list
void setup() {
  // Begin serial communication at 115200 baud rate (!has to match with GUI baudrate!)
  Serial.begin(115200);                                                    // Serial communication initialization: the Teensy is ready to send data

  // Configure pins as inputs
  pinMode(A0, INPUT);
  pinMode(A1, INPUT);
  pinMode(A2, INPUT);
  pinMode(A3, INPUT);
  pinMode(A4, INPUT);
  pinMode(A5, INPUT);
  pinMode(A6, INPUT);
  // pinMode(A7, INPUT);
  // pinMode(A8, INPUT);
  pinMode(A9, INPUT);
}

void loop() {
  if (Serial.available() > 0) {                     // Check if python has sent a command
    // Read the incoming byte from Python
    char command = Serial.read();
    
    // Get the number of channels
    if (command == 'N') {
      Serial.println(numChannels);
    }

    // Command to start streaming sensor data
    if (command == 'S') {
      startStream();
    }

    // Command to stop streaming
    if (command == 'E') {
      stopStream();
    }
  }
}

// Functions
void startStream() {
    // Start of data packet: "framing protocol" to increase robustness.
    Serial.print("<");  
    // Reading sensors data
    for (int i = 0; i < numChannels; i++) {
      // Read analog value from ADC
      int sensorValue = analogRead(sensorPins[i]);
      // Convert analog readings (0-1023) to voltages (0-3.3V)
      float voltageValue = sensorValue * (3.3 / 1023.0); 
      Serial.print(voltageValue);
      // Comma-separated values
      if (i < numChannels - 1) {
                Serial.print(",");  
    }
    }
    // End of data packet: "framing protocol" to increase robustness.
    Serial.print(">");
    Serial.println();                                 // Newline after all channels are printed
}

void stopStream() {
  // Stop the data stream
  Serial.println("Stream Stopped");
}
