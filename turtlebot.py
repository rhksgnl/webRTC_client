import asyncio
import json
import cv2
import numpy as np
from aiortc import RTCPeerConnection, MediaStreamTrack, RTCSessionDescription,RTCIceCandidate
import websockets
from av import VideoFrame
import time
from .teleopJoy import TeleopJoy
from aiortc.contrib.media import MediaPlayer


teleop=TeleopJoy()
# ✅ 2️⃣ WebRTC 시그널링 서버와 연결
async def signaling_exchange(pc, signaling_url):
    async with websockets.connect(signaling_url) as websocket:
        #  2-1. Turtlebot으로 식별 정보 전송
        await websocket.send(json.dumps({"type": "identify", "name": "Turtlebot"}))
        print("📡 Sent: Identify message as 'Turtlebot'")

        #  2-2. 'ready' 메시지를 기다림
        while True:
            response_data = await websocket.recv()
            response = json.loads(response_data)
            print(f"📡 Received: {response}")
            
            if response["type"] == "ready":
                break
            
        #  2-4. ICE 상태 변경 감지 핸들러 추가
        @pc.on("icegatheringstatechange")
        async def on_ice_gathering_state_change():
            print(f"🔄 ICE Gathering State Changed: {pc.iceGatheringState}")
        
        offer = await pc.createOffer()
        #  2-5. WebRTC Offer 생성 및 전송
        await pc.setLocalDescription(offer)
        await websocket.send(json.dumps({"type": "offer", "sdp": pc.localDescription.sdp}))

        print("📡 Sent WebRTC Offer:", pc.localDescription.sdp)
        
        #  2-6. Answer 수신 및 처리
        while True:     
            
            response_data = await websocket.recv()
            response = json.loads(response_data)
            print(f"📡 Received: {response}")

            if response["type"] == "answer":
                answer = RTCSessionDescription(sdp=response["answer"]["sdp"],type="answer")
                await pc.setRemoteDescription(answer)
                print(" 답변 저장 완료")
                break  # 🔹 answer 설정 후 루프 종료
        while True:
            response_data = await websocket.recv()
            response = json.loads(response_data)
            print(response)
            if response["type"]=="candidate" :
                candidate=response['candidate']
                localIp = candidate['candidate'].split(' ')[4]
                print(localIp)
                ip="192.168.127.248"
                port = candidate['candidate'].split(' ')[5]
                protocol = candidate['candidate'].split(' ')[2]
                priority = candidate['candidate'].split(' ')[3]
                foundation = candidate['candidate'].split(' ')[0]
                component=candidate['candidate'].split(' ')[1]
                type = candidate['candidate'].split(' ')[7]
                
                rtc_candidate = RTCIceCandidate(
                    ip=ip,
                    port=port,
                    protocol=protocol,
                    priority=priority,
                    foundation=foundation,
                    component=component,
                    type=type,
                    sdpMid=candidate['sdpMid'],
                    sdpMLineIndex=candidate['sdpMLineIndex']
                )

                #  WebRTC 피어 연결에 ICE 후보 추가
                await pc.addIceCandidate(rtc_candidate)
                print(" ICE Candidate added")
                break
                

#  3️⃣ WebRTC 피어 연결 설정
async def run_webrtc():
    # STUN 서버가 필요 없을 경우 (로컬 네트워크 전용)
    
    pc = RTCPeerConnection()  #  STUN 서버 없이 설정
    print("비디오 보내유~")
    player = MediaPlayer('/dev/video0', format='v4l2', options={
    'video_size': '640x360','framerate':'15'})
    video=player.video
    video_sender = pc.addTrack(video)
    # ✅ ICE Candidate를 WebSocket으로 전송
    
    async def send_ice_candidate(candidate):
        async with websockets.connect(signaling_url) as websocket:
            candidate_data = json.dumps({"type": "candidate", "candidate": candidate})
            await websocket.send(candidate_data)
            print("📡 Sent ICE Candidate:", candidate)

    #  `onicecandidate` 이벤트 핸들러 설정
    @pc.on("icecandidate")
    async def on_ice_candidate(event):
        if event.candidate:
            await send_ice_candidate(event.candidate)
            
    @pc.on("iceconnectionstatechange")
    async def on_ice_connection_state_change():
        print(f"📶 ICE Connection State: {pc.iceConnectionState}")        

    #  비디오 트랙 추가

    signaling_url = "ws://192.168.127.248:8080"  # 🛰 WebSocket 시그널링 서버
    # P2P 메시지 송수신을 위한 DataChannel 생성
    data_channel = pc.createDataChannel("chat")
    print("📡 DataChannel Created!")

    # DataChannel에서 메시지를 받을 때 실행되는 함수
    @data_channel.on("message")
    def on_message(message):
        print("📩 Received P2P Message:", message)
        teleop.publish_joy(message)
        

    # `ondatachannel` 이벤트 설정 (상대방이 DataChannel을 만들었을 경우)
    @pc.on("datachannel")
    def on_datachannel(channel):
        print("📡 DataChannel Received from Peer!")

        @channel.on("message")
        def on_message(message):
            print("📩 Received P2P Message:", message)
    
    await signaling_exchange(pc, signaling_url)
    while True:
        await asyncio.sleep(1)
        
# ✅ 4️⃣ WebRTC 서버 실행

def main():
    asyncio.run(run_webrtc())
if __name__ == "__main__":
    main()
    
#v4l2-ctl --all
#fuser /dev/video0
#sudo kill -9 <PID>
