"""
SolidWorks Integration Bridge Script.
This script links to an active SolidWorks application instance via COM APIs 
and reconstructs parametric 3D parts from WebSocket updates.
"""
import sys
import json
import asyncio
import logging
import websockets

logging.basicConfig(level=logging.INFO, format="%(asctime)s - SolidWorks-Bridge - %(levelname)s - %(message)s")
logger = logging.getLogger("solidworks-bridge")

try:
    import win32com.client
    SOLIDWORKS_AVAILABLE = True
except ImportError:
    logger.warning("pywin32 (win32com) not installed. Run: pip install pywin32")
    SOLIDWORKS_AVAILABLE = False

class SolidWorksConnector:
    def __init__(self, server_url="ws://localhost:8000/api/plugins/ws"):
        self.server_url = server_url
        self.sw = None
        self.model = None

    def connect_to_solidworks(self) -> bool:
        """Connect to active SolidWorks instance."""
        if not SOLIDWORKS_AVAILABLE:
            return False
            
        try:
            # Bind to SolidWorks Application (SldWorks.Application)
            self.sw = win32com.client.Dispatch("SldWorks.Application")
            self.sw.Visible = True
            
            # Get or create a Part document
            self.model = self.sw.ActiveDoc
            if not self.model:
                # Create a new default part template
                default_template = self.sw.GetUserPreferenceStringValue(8) # 8 is swDefaultTemplatePart
                self.model = self.sw.NewDocument(default_template, 0, 0, 0)
                
            logger.info("Successfully connected to SolidWorks workspace.")
            return True
        except Exception as e:
            logger.error(f"Could not link to SolidWorks. Ensure SolidWorks is running. Error: {str(e)}")
            return False

    def build_extruded_block(self, width: float, height: float, depth: float):
        """Reconstruct 3D parametric extruded boss feature in SolidWorks."""
        if not self.model:
            return
            
        try:
            # Select Front Plane
            self.model.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, False, 0, None, 0)
            
            # Start Sketch
            self.model.InsertSketch2(True)
            
            # Draw Center Rectangle (width, height in meters in SolidWorks API)
            # CreateRectangle(x1, y1, z1, x2, y2, z2)
            # Dividing by 1000 to convert mm to meters
            w_m = width / 1000.0
            h_m = height / 1000.0
            self.model.SketchManager.CreateCenterRectangle(0, 0, 0, w_m/2, h_m/2, 0)
            
            # Exit Sketch & Extrude Boss
            # FeatureCut / FeatureBossExtrude3(sd, flip, dir, t1, t2, d1, d2, draft1, draft2, ...)
            d_m = depth / 1000.0
            self.model.FeatureManager.FeatureBossExtrude3(
                True, False, False, 0, 0, d_m, 0, False, False, False, False, 0, 0, False, False, False, False, True, True, True, 0, 0, False
            )
            logger.info(f"Parametric Extrusion built: {width}x{height}x{depth} mm.")
        except Exception as e:
            logger.error(f"Error during extrusion in SolidWorks: {str(e)}")

    async def listen_updates(self):
        """Connect to WebSocket and execute incoming features sequence."""
        async with websockets.connect(self.server_url) as ws:
            logger.info("Connected to CAD Agent server. Listening for commands...")
            async for message in ws:
                data = json.loads(message)
                if data.get("event") == "model_update":
                    model_data = data.get("data", {})
                    features = model_data.get("features", [])
                    
                    if not self.model:
                        self.connect_to_solidworks()
                        
                    # Process operations
                    for f in features:
                        f_type = f.get("type", "").lower()
                        params = f.get("parameters", {})
                        
                        if "sketch" in f_type:
                            w = params.get("width", 100)
                            h = params.get("height", 80)
                            d = params.get("depth", 30)
                            self.build_extruded_block(w, h, d)

async def main():
    connector = SolidWorksConnector()
    connector.connect_to_solidworks()
    await connector.listen_updates()

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--demo":
        connector = SolidWorksConnector()
        if connector.connect_to_solidworks():
            connector.build_extruded_block(120.0, 90.0, 35.0)
    else:
        try:
            asyncio.run(main())
        except KeyboardInterrupt:
            pass
