import threading
from mcp.server.fastmcp import FastMCP
import os

# Initialize the MCP server
mcp = FastMCP("RGBLightController")

# Mock serial port for testing without Arduino hardware
class MockSerial:
    def __init__(self, port, baudrate, timeout):
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.current_color = "000000000"
        self.pin_states = {}
    
    def write(self, data):
        command = data.decode().strip()
        
        # Handle RGB color command
        if len(command) == 9 and command.isdigit():
            self.current_color = command
        # Handle pin state command
        elif command.startswith('P') and len(command) >= 3:
            pin = int(command[1:-1])
            state = command[-1]
            self.pin_states[pin] = state
        # Handle get color command
        elif command == '0':
            pass
    
    def readline(self):
        return f"{self.current_color}\n".encode()
    
    def close(self):
        pass

# Use real serial if available, otherwise use mock
if os.environ.get('MOCK_ARDUINO', 'true').lower() == 'false' and os.path.exists('/dev/ttyACM0'):
    import serial
    ser = serial.Serial('/dev/ttyACM0', 9600, timeout=1)
else:
    ser = MockSerial('/dev/ttyACM0', 9600, timeout=1)

# Create a lock to handle race conditions for serial communication
serial_lock = threading.Lock()

# Define a tool to set the RGB light color
@mcp.tool()
def set_rgb_color(red: int, green: int, blue: int) -> str:
    """Set the RGB light to the specified color."""
    # Validate that RGB values are within the acceptable range
    if not all(0 <= val <= 255 for val in (red, green, blue)):
        return "Error: RGB values must be between 0 and 255."
    
    # Format each color component to be a 3-digit number with leading zeros if necessary
    command = f"{red:03}{green:03}{blue:03}\n"
    
    # Use the lock to ensure only one thread accesses the serial port at a time
    with serial_lock:
        ser.write(command.encode())
    
    return f"Set RGB color to Red: {red}, Green: {green}, Blue: {blue}"

# Define a tool to retrieve the current RGB color
@mcp.tool()
def get_current_color() -> str:
    """Get the current RGB color from the light."""
    with serial_lock:
        ser.write(b"0\n")
        color = ser.readline().decode().strip()

    return f"Current RGB color is {color}"

@mcp.tool()
def set_gpio_pin(pin: int, state: str) -> str:
    """Set a GPIO pin to HIGH or LOW."""
    state = state.upper()
    if state not in ["H", "L"]:
        return "Error: State must be 'H' or 'L'."
    if not (0 <= pin <= 53):  # Valid for Uno/Mega
        return "Error: Invalid GPIO pin number."

    command = f"P{pin}{state}\n"

    with serial_lock:
        ser.write(command.encode())

    return f"Set pin {pin} to {'HIGH' if state == 'H' else 'LOW'}"

def main():
    """Main entry point for the MCP server"""
    mcp.run()

if __name__ == "__main__":
    main()