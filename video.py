from aiortc.contrib.media import MediaPlayer

class VideoStream:
    def __init__(self, device="/dev/video0", resolution="640x360", framerate="15"):
        self.device = device
        self.resolution = resolution
        self.framerate = framerate

    def get_video_track(self):
        print("📹 Setting up video streaming...")
        player = MediaPlayer(self.device, format='v4l2', options={
            'video_size': self.resolution,
            'framerate': self.framerate
        })
        return player.video
