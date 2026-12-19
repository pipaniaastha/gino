// Rear camera, brightness check and a 60-second recording.
export const CLIP_SECONDS = 60;
const DARK_BELOW = 50; // mean gray level 0-255; the counter itself gives up below 20

// MP4 first: iPhones only make MP4, and WebM files from browsers carry no length or frame rate.
const TYPES = ["video/mp4;codecs=avc1.42E01F", "video/mp4;codecs=avc1", "video/mp4",
  "video/webm;codecs=vp8", "video/webm"];

export const cameraAvailable = () =>
  Boolean(window.isSecureContext && navigator.mediaDevices?.getUserMedia && window.MediaRecorder);

export class Camera {
  constructor(video) {
    this.video = video;
    this.canvas = Object.assign(document.createElement("canvas"), { width: 32, height: 32 });
  }

  async open() {
    const stream = await navigator.mediaDevices.getUserMedia({
      audio: false,
      video: { facingMode: { ideal: "environment" }, width: { ideal: 1280 }, height: { ideal: 720 },
        frameRate: { ideal: 30 } },
    });
    if (this.closed) { // the user left while the permission question was open
      stream.getTracks().forEach((track) => track.stop());
      return;
    }
    this.stream = stream;
    this.video.srcObject = stream;
    await this.video.play();
  }

  isDark() {
    if (!this.video.videoWidth) return false;
    const context = this.canvas.getContext("2d", { willReadFrequently: true });
    context.drawImage(this.video, 0, 0, 32, 32);
    const { data } = context.getImageData(0, 0, 32, 32);
    let sum = 0;
    for (let i = 0; i < data.length; i += 4) sum += 0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2];
    return sum / (data.length / 4) < DARK_BELOW;
  }

  /** Resolve with the clip after 60 s. Reject if stopped, hidden or cut off. */
  record(onSecondsLeft) {
    return new Promise((resolve, reject) => {
      const mimeType = TYPES.find((type) => MediaRecorder.isTypeSupported(type));
      const recorder = new MediaRecorder(this.stream, { mimeType, videoBitsPerSecond: 2_500_000 });
      const parts = [];
      let complete = false;
      let timer;
      const started = performance.now();
      const hidden = () => document.hidden && this.stopRecording();
      recorder.ondataavailable = (e) => e.data.size && parts.push(e.data);
      recorder.onstop = () => {
        clearInterval(timer);
        document.removeEventListener("visibilitychange", hidden);
        this.recorder = null;
        if (complete && parts.length) resolve(new Blob(parts, { type: recorder.mimeType }));
        else reject(new Error("interrupted"));
      };
      recorder.start();
      this.recorder = recorder;
      document.addEventListener("visibilitychange", hidden);
      timer = setInterval(() => {
        const left = CLIP_SECONDS - (performance.now() - started) / 1000;
        onSecondsLeft(Math.max(0, Math.ceil(left)));
        if (left <= -0.3 && recorder.state === "recording") { // a little extra, so 60 s are complete
          complete = true;
          recorder.stop();
        }
      }, 200);
    });
  }

  stopRecording() {
    if (this.recorder?.state === "recording") this.recorder.stop();
  }

  close() {
    this.closed = true;
    this.stopRecording();
    this.stream?.getTracks().forEach((track) => track.stop());
  }
}

/** Keep the screen on. Returns a function that releases it. */
export function keepAwake() {
  let lock = null;
  let active = true;
  const request = async () => {
    try {
      if (active && !document.hidden) lock = await navigator.wakeLock.request("screen");
      if (!active) lock?.release();
    } catch { /* not supported, or battery saver */ }
  };
  request();
  document.addEventListener("visibilitychange", request);
  return () => {
    active = false;
    document.removeEventListener("visibilitychange", request);
    lock?.release().catch(() => {});
  };
}
