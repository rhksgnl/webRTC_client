import asyncio
import json
import websockets
from aiortc import RTCPeerConnection
from video import VideoStream
from signaling import SignalingClient
#from .teleopJoy import TeleopJoy

class WebRTCClient:
    def __init__(self, signaling_url):
        self.pc = RTCPeerConnection()
        self.signaling_url = signaling_url
        #self.teleop = TeleopJoy()
        self.signaling_client = SignalingClient(signaling_url, self.pc)

    async def send_ice_candidate(self, candidate):
        async with websockets.connect(self.signaling_url) as websocket:
            candidate_data = json.dumps({"type": "candidate", "candidate": candidate})
            await websocket.send(candidate_data)
            print("📡 Sent ICE Candidate:", candidate)

    async def setup_webrtc(self):
        print("📡 WebRTC Peer Connection initialized")

        # 비디오 스트리밍 추가
        video_stream = VideoStream()
        video_sender = self.pc.addTrack(video_stream.get_video_track())

        # ICE Candidate 처리
        @self.pc.on("icecandidate")
        async def on_ice_candidate(event):
            if event.candidate:
                await self.send_ice_candidate(event.candidate)
                
        @self.pc.on("iceconnectionstatechange")
        async def on_ice_connection_state_change():
            print(f"📶 ICE Connection State: {self.pc.iceConnectionState}")

        # P2P 메시지 송수신을 위한 DataChannel 생성
        data_channel = self.pc.createDataChannel("chat")
        print("📡 DataChannel Created!")

        @data_channel.on("message")
        def on_message(message):
            print("📩 Received P2P Message:", message)
            #self.teleop.publish_joy(message)

        @self.pc.on("datachannel")
        def on_datachannel(channel):
            print("📡 DataChannel Received from Peer!")

            @channel.on("message")
            def on_message(message):
                print("📩 Received P2P Message:", message)

        # 시그널링 서버와 통신
        await self.signaling_client.exchange_signaling()

        while True:
            await asyncio.sleep(1)
