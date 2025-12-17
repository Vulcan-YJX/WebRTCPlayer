import asyncio
import requests
import subprocess

from aiortc import RTCPeerConnection, RTCSessionDescription

WHEP_URL = "http://ip:8889/stream/whep"

async def main():
    pc = RTCPeerConnection()
    pc.addTransceiver("video", direction="recvonly")

    @pc.on("track")
    def on_track(track):
        print("✅ track received:", track.kind)

        async def recv():
            ffmpeg = None
            while True:
                frame = await track.recv()

                if ffmpeg is None:
                    w = frame.width
                    h = frame.height
                    print(f"📐 Video size: {w}x{h}")

                    ffmpeg = subprocess.Popen(
                        [
                            "ffmpeg",
                            "-loglevel", "error",
                            "-f", "rawvideo",
                            "-pix_fmt", "yuv420p",
                            "-s", f"{w}x{h}",
                            "-i", "pipe:0",
                            "-f", "sdl",
                            "WHEP Player"
                        ],
                        stdin=subprocess.PIPE
                    )

                ffmpeg.stdin.write(
                    frame.to_ndarray(format="yuv420p").tobytes()
                )

        asyncio.create_task(recv())

    # ---------- SDP ----------
    offer = await pc.createOffer()
    await pc.setLocalDescription(offer)

    print("📤 Sending SDP offer (H264 supported)")

    r = requests.post(
        WHEP_URL,
        data=pc.localDescription.sdp,
        headers={
            "Content-Type": "application/sdp",
            "Accept": "application/sdp"
        }
    )
    r.raise_for_status()

    await pc.setRemoteDescription(
        RTCSessionDescription(sdp=r.text, type="answer")
    )

    print("🎬 WHEP playback started")

    await asyncio.Future()

asyncio.run(main())
