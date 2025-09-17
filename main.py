import asyncio
from webrtc import WebRTCClient

SIGNALING_URL = "ws://192.168.127.248:8080"

def main():
    client = WebRTCClient(SIGNALING_URL)
    asyncio.run(client.setup_webrtc())

if __name__ == "__main__":
    main()
