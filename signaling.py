import asyncio
import json
import websockets
from aiortc import RTCSessionDescription, RTCIceCandidate

class SignalingClient:
    def __init__(self, signaling_url, pc):
        self.signaling_url = signaling_url
        self.pc = pc

    async def exchange_signaling(self):
        async with websockets.connect(self.signaling_url) as websocket:
            await websocket.send(json.dumps({"type": "identify", "name": "Turtlebot"}))
            print("📡 Sent: Identify message as 'Turtlebot'")

            while True:
                response = json.loads(await websocket.recv())
                print(f"📡 Received: {response}")
                
                if response["type"] == "ready":
                    break
            
            offer = await self.pc.createOffer()
            await self.pc.setLocalDescription(offer)
            await websocket.send(json.dumps({"type": "offer", "sdp": self.pc.localDescription.sdp}))
            print("📡 Sent WebRTC Offer:", self.pc.localDescription.sdp)

            while True:
                response = json.loads(await websocket.recv())
                print(f"📡 Received: {response}")

                if response["type"] == "answer":
                    answer = RTCSessionDescription(sdp=response["answer"]["sdp"], type="answer")
                    await self.pc.setRemoteDescription(answer)
                    print("✅ WebRTC Answer applied")
                    break

            while True:
                response = json.loads(await websocket.recv())
                print(response)
                
                if response["type"] == "candidate":
                    candidate = response["candidate"]
                    rtc_candidate = RTCIceCandidate(
                        ip=candidate['candidate'].split(' ')[4],  
                        port=candidate['candidate'].split(' ')[5],
                        protocol=candidate['candidate'].split(' ')[2],
                        priority=candidate['candidate'].split(' ')[3],
                        foundation=candidate['candidate'].split(' ')[0],
                        component=candidate['candidate'].split(' ')[1],
                        type=candidate['candidate'].split(' ')[7],
                        sdpMid=candidate['sdpMid'],
                        sdpMLineIndex=candidate['sdpMLineIndex']
                    )

                    await self.pc.addIceCandidate(rtc_candidate)
                    print("✅ ICE Candidate added")
                    break
