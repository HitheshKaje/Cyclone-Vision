"""
CycloSafe - Digital Lighthouse WebSocket Connection & Siren Dispatch Manager.
Manages persistent bidirectional WebSocket links between CycloSafe and mobile Digital Lighthouse units.
Enforces:
1. Device registration (e.g. LIGHTHOUSE_001).
2. Direct command dispatch (ACTIVATE / STOP).
3. Two-way acknowledgement tracking (verified delivery before confirmation).
4. Real-time connection status reporting.
"""

import asyncio
import json
from datetime import datetime
from typing import Dict, Any, List, Optional
from fastapi import WebSocket

class LighthouseConnectionManager:
    def __init__(self):
        # Map of device_id -> WebSocket
        self.active_connections: Dict[str, WebSocket] = {}
        # Device metadata & last known status
        self.device_status: Dict[str, Dict[str, Any]] = {}
        # Recent command history & acknowledgements
        self.last_acknowledgements: Dict[str, Dict[str, Any]] = {}

    async def connect(self, websocket: WebSocket, device_id: str = "LIGHTHOUSE_001"):
        """Accepts and registers an incoming lighthouse device connection."""
        await websocket.accept()
        self.active_connections[device_id] = websocket
        self.device_status[device_id] = {
            "device_id": device_id,
            "connected_at": datetime.utcnow().isoformat(),
            "last_heartbeat": datetime.utcnow().isoformat(),
            "status": "NORMAL",
            "siren_active": False,
            "current_siren": None,
            "remote_ip": websocket.client.host if websocket.client else "unknown"
        }
        print(f"[Lighthouse WS] Device '{device_id}' registered successfully from {self.device_status[device_id]['remote_ip']}.")

    def disconnect(self, websocket: WebSocket):
        """Removes a disconnected websocket from active registries."""
        disconnected_id = None
        for device_id, ws in list(self.active_connections.items()):
            if ws == websocket:
                disconnected_id = device_id
                del self.active_connections[device_id]
                if device_id in self.device_status:
                    self.device_status[device_id]["status"] = "DISCONNECTED"
                    self.device_status[device_id]["disconnected_at"] = datetime.utcnow().isoformat()
                break
        if disconnected_id:
            print(f"[Lighthouse WS] Device '{disconnected_id}' disconnected.")

    async def send_command(self, device_id: str, command: Dict[str, Any]) -> bool:
        """Sends an action command to a specific registered lighthouse."""
        ws = self.active_connections.get(device_id)
        if not ws:
            print(f"[Lighthouse WS] Cannot send command: Device '{device_id}' is not connected.")
            return False

        try:
            payload = json.dumps(command)
            await ws.send_text(payload)
            print(f"[Lighthouse WS] Command sent to {device_id}: {command}")
            return True
        except Exception as e:
            print(f"[Lighthouse WS] Error transmitting command to {device_id}: {e}")
            self.disconnect(ws)
            return False

    async def broadcast_command(self, command: Dict[str, Any]) -> int:
        """Broadcasts an activation or stop command to all connected lighthouses."""
        if not self.active_connections:
            print(f"[Lighthouse WS] Warning: No active lighthouse devices connected to receive command {command.get('action')}.")
            return 0

        delivered_count = 0
        for device_id in list(self.active_connections.keys()):
            success = await self.send_command(device_id, command)
            if success:
                delivered_count += 1
        return delivered_count

    def record_ack(self, device_id: str, data: Dict[str, Any]):
        """Records command receipt and execution acknowledgement from device."""
        action = data.get("action")
        status = data.get("status", "NORMAL")
        siren_type = data.get("siren_type")

        self.last_acknowledgements[device_id] = {
            "device_id": device_id,
            "action": action,
            "status": status,
            "siren_type": siren_type,
            "ack_timestamp": datetime.utcnow().isoformat()
        }

        if device_id in self.device_status:
            self.device_status[device_id]["status"] = status
            self.device_status[device_id]["siren_active"] = (status == "SIREN_ACTIVE")
            self.device_status[device_id]["current_siren"] = siren_type if status == "SIREN_ACTIVE" else None
            self.device_status[device_id]["last_heartbeat"] = datetime.utcnow().isoformat()

        print(f"[Lighthouse WS] ACK from {device_id}: action={action}, status={status}, siren={siren_type}")

    def update_heartbeat(self, device_id: str):
        """Updates last received heartbeat timestamp."""
        if device_id in self.device_status:
            self.device_status[device_id]["last_heartbeat"] = datetime.utcnow().isoformat()

    def get_device_info(self, device_id: str = "LIGHTHOUSE_001") -> Dict[str, Any]:
        """Returns live connection and siren operational state for a lighthouse."""
        is_connected = device_id in self.active_connections
        info = self.device_status.get(device_id, {
            "device_id": device_id,
            "status": "DISCONNECTED",
            "siren_active": False,
            "current_siren": None
        })
        info["is_connected"] = is_connected
        info["last_ack"] = self.last_acknowledgements.get(device_id)
        return info

    def get_all_devices(self) -> List[Dict[str, Any]]:
        """Returns info for all known lighthouse units."""
        devices = []
        for dev_id in set(list(self.active_connections.keys()) + list(self.device_status.keys())):
            devices.append(self.get_device_info(dev_id))
        return devices

# Singleton instance
lighthouse_manager = LighthouseConnectionManager()
