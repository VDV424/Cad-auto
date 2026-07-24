import logging
from typing import List, Dict, Any
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.config import settings

logger = logging.getLogger("cad-automation.plugins")

# Create a FastAPI router for integration plugins
router = APIRouter(prefix="/api/plugins", tags=["Plugins Integration"])

class PluginConnectionManager:
    """Manages active WebSocket connections from CAD desktop plugins (e.g. AutoCAD, SolidWorks)."""

    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        if len(self.active_connections) >= settings.MAX_WEBSOCKET_CONNECTIONS:
            await websocket.close(code=1008)
            raise WebSocketDisconnect()
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info("CAD plugin connected. Active plugins: %s", len(self.active_connections))

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        logger.info("CAD plugin disconnected. Active plugins: %s", len(self.active_connections))

    async def broadcast_model(self, model_data: Dict[str, Any]):
        """Broadcast updated feature scripts or steps to all connected CAD software clients."""
        logger.info("Broadcasting CAD model updates to %s plugins...", len(self.active_connections))
        dead_connections = []
        for connection in self.active_connections:
            try:
                await connection.send_json({
                    "event": "model_update",
                    "data": model_data
                })
            except Exception:
                logger.warning("Removing dead plugin connection during broadcast")
                dead_connections.append(connection)
        for connection in dead_connections:
            self.disconnect(connection)

plugin_manager = PluginConnectionManager()

@router.websocket("/ws")
async def plugin_websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint that desktop CAD macros/add-ins connect to."""
    await plugin_manager.connect(websocket)
    try:
        while True:
            # Maintain connection, handle incoming control commands from the CAD software
            data = await websocket.receive_text()
            logger.info("Received message from desktop CAD plugin: %s", data)
            
            # Respond to ping or diagnostic queries
            await websocket.send_json({"status": "acknowledged", "msg": "Ready to stream CAD parametric models."})
    except WebSocketDisconnect:
        plugin_manager.disconnect(websocket)
    except Exception as e:
        logger.error("Plugin socket error: %s", e)
        plugin_manager.disconnect(websocket)


# Integration helper to map REST model retrieval
latest_active_model: Dict[str, Any] = {}


def set_latest_active_model(model_data: Dict[str, Any]) -> None:
    """Update the model exposed to desktop integrations after a successful job."""
    latest_active_model.clear()
    latest_active_model.update(model_data)

@router.get("/active-model")
def get_latest_model():
    """Retrieve the latest reconstructed CAD model script for AutoCAD/Fusion360 macros."""
    if not latest_active_model:
        return {"status": "empty", "cad_code": "", "features": []}
    return latest_active_model

@router.post("/autocad/connect")
def connect_autocad():
    """Verify and initialize direct connection to active local AutoCAD instance via COM."""
    try:
        import win32com.client
        import pythoncom
        pythoncom.CoInitialize()
        
        # Dispatch connection
        acad = win32com.client.Dispatch("AutoCAD.Application")
        acad.Visible = True
        doc = acad.ActiveDocument
        
        logger.info("Successfully bound to AutoCAD from API server.")
        return {"status": "success", "message": f"Connected to active drawing: {doc.Name}"}
    except Exception as e:
        logger.error("Direct AutoCAD connection failed: %s", e)
        return {"status": "error", "message": f"Ensure AutoCAD is running. COM Error: {e}"}

@router.post("/autocad/sync")
def sync_model_to_autocad(model_data: Dict[str, Any] = None):
    """Draw the current CAD features directly in the active AutoCAD workspace."""
    if not model_data:
        model_data = latest_active_model
        
    features = model_data.get("features", [])
    if not features:
        return {"status": "error", "message": "No model geometry features to sync."}
        
    try:
        import win32com.client
        import pythoncom
        pythoncom.CoInitialize()
        
        # Connect to AutoCAD
        acad = win32com.client.Dispatch("AutoCAD.Application")
        acad.Visible = True
        doc = acad.ActiveDocument
        ms = doc.ModelSpace
        
        # Track drawing status
        drawn_count = 0
        
        # Calculate bounds center
        cx, cy = 0.0, 0.0
        width, height, depth = 100.0, 100.0, 50.0
        
        # First find base block dimensions
        for f in features:
            if "sketch" in f.get("type", "").lower():
                width = f.get("parameters", {}).get("width", 100.0)
                height = f.get("parameters", {}).get("height", 80.0)
            elif "extrude" in f.get("type", "").lower():
                depth = f.get("parameters", {}).get("depth", 50.0)

        # Draw base Box
        origin_pt = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [0.0, 0.0, 0.0])
        ms.AddBox(origin_pt, width, height, depth)
        drawn_count += 1
        
        # Draw nested features (e.g. holes)
        for f in features:
            f_type = f.get("type", "").lower()
            params = f.get("parameters", {})
            
            if "hole" in f_type:
                hx = params.get("x", 0.0)
                hy = params.get("y", 0.0)
                radius = params.get("diameter", params.get("radius", 10.0) * 2) / 2.0
                
                # Draw cylinder
                cyl_origin = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, [hx, hy, 0.0])
                ms.AddCylinder(cyl_origin, radius, depth)
                drawn_count += 1
                
        doc.Regen(True)
        return {"status": "success", "message": f"Successfully synchronized {drawn_count} features into AutoCAD."}
    except Exception as e:
        logger.error("Error synchronizing to AutoCAD: %s", e)
        return {"status": "error", "message": f"Synchronization failed: {str(e)}"}
