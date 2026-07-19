"""
AutoCAD Integration Bridge Script.
This script runs locally on the machine hosting AutoCAD. It establishes a WebSocket 
connection to the CAD Agent backend and uses AutoCAD COM API to construct geometry.
"""
import os
import sys
import json
import asyncio
import logging
import websockets

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - AutoCAD-Bridge - %(levelname)s - %(message)s")
logger = logging.getLogger("autocad-bridge")

# Try importing pywin32 to bind AutoCAD COM interface
try:
    import win32com.client
    AUTOCAD_AVAILABLE = True
except ImportError:
    logger.warning("pywin32 (win32com) not installed. Run: pip install pywin32")
    AUTOCAD_AVAILABLE = False

class AutoCADConnector:
    def __init__(self, server_url="ws://localhost:8000/api/plugins/ws"):
        self.server_url = server_url
        self.acad = None
        self.doc = None
        self.ms = None
        
    def connect_to_autocad(self) -> bool:
        """Bind to a running AutoCAD desktop instance via COM."""
        if not AUTOCAD_AVAILABLE:
            logger.error("COM bindings not available. Install pywin32.")
            return False
            
        try:
            # Bind to AutoCAD active application object
            self.acad = win32com.client.Dispatch("AutoCAD.Application")
            self.acad.Visible = True
            self.doc = self.acad.ActiveDocument
            self.ms = self.doc.ModelSpace
            logger.info("Successfully connected to active AutoCAD Application.")
            return True
        except Exception as e:
            logger.error(f"Could not connect to AutoCAD. Ensure AutoCAD is running. Error: {str(e)}")
            return False

    def draw_box(self, width: float, height: float, depth: float, cx: float = 0, cy: float = 0):
        """Draw 3D solid Box in AutoCAD workspace."""
        if not self.ms:
            logger.error("AutoCAD ModelSpace is not active.")
            return
            
        try:
            # AutoCAD Solid Box expects: origin center point, length, width, height
            # Center coordinates
            import pythoncom
            origin = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [cx, cy, 0])
            
            # AddBox(OriginPoint, LengthX, WidthY, HeightZ)
            box = self.ms.AddBox(origin, width, height, depth)
            self.doc.Regen(True)
            logger.info(f"Drew Solid Box: {width} x {height} x {depth} in AutoCAD.")
        except Exception as e:
            logger.error(f"Error drawing box in AutoCAD: {str(e)}")

    def draw_cylinder(self, cx: float, cy: float, radius: float, height: float):
        """Draw 3D solid Cylinder in AutoCAD workspace."""
        if not self.ms:
            return
            
        try:
            import pythoncom
            origin = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [cx, cy, 0])
            
            # AddCylinder(OriginPoint, Radius, Height)
            cylinder = self.ms.AddCylinder(origin, radius, height)
            self.doc.Regen(True)
            logger.info(f"Drew Solid Cylinder: R{radius} x H{height} in AutoCAD.")
        except Exception as e:
            logger.error(f"Error drawing cylinder in AutoCAD: {str(e)}")

    async def listen_for_model_updates(self):
        """Connect to CAD Agent WebSocket and process model updates."""
        logger.info(f"Connecting to CAD Agent server: {self.server_url}...")
        
        async with websockets.connect(self.server_url) as ws:
            logger.info("Connected to CAD Agent WebSocket.")
            
            # Send initial identification
            await ws.send(json.dumps({"client_type": "autocad_bridge", "status": "ping"}))
            
            # Keep listening for messages
            async for message in ws:
                data = json.loads(message)
                
                # Check for model update events
                if data.get("event") == "model_update":
                    model_data = data.get("data", {})
                    logger.info("Received model update event! Processing geometries...")
                    
                    features = model_data.get("features", [])
                    
                    # Connect to CAD instance if needed
                    if not self.ms:
                        self.connect_to_autocad()
                        
                    # Recreate operations in AutoCAD
                    for f in features:
                        f_type = f.get("type", "").lower()
                        params = f.get("parameters", {})
                        
                        if "sketch" in f_type:
                            width = params.get("width", 100.0)
                            height = params.get("height", 100.0)
                            # Draw base boundary
                            self.draw_box(width, height, 5.0) # Draw base plate
                            
                        elif "hole" in f_type:
                            hx = params.get("x", 0.0)
                            hy = params.get("y", 0.0)
                            dia = params.get("diameter", 10.0)
                            h_depth = params.get("depth", 5.0)
                            # Draw holes cylinders
                            self.draw_cylinder(hx, hy, dia / 2.0, h_depth)

async def main():
    connector = AutoCADConnector()
    connector.connect_to_autocad()
    await connector.listen_for_model_updates()

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--demo":
        # Simulating drawing demo locally
        connector = AutoCADConnector()
        if connector.connect_to_autocad():
            connector.draw_box(100.0, 80.0, 40.0)
            connector.draw_cylinder(0, 0, 10.0, 40.0)
    else:
        try:
            asyncio.run(main())
        except KeyboardInterrupt:
            logger.info("AutoCAD bridge client stopped.")
