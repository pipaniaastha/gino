// Sound and vibration for the family screen.
const REPEAT_MS = 2000;
const STOP_AFTER_MS = 60000;

export class Alarm {
  /** Must be called from a tap: phones block sound until the user asks for it. */
  async enable() {
    this.audio ??= new (window.AudioContext || window.webkitAudioContext)();
    await this.audio.resume();
    this.beep(660, 0, 0.15);
  }

  get enabled() { return this.audio?.state === "running"; }

  beep(pitch, delay, length) {
    const at = this.audio.currentTime + delay;
    const tone = this.audio.createOscillator();
    const volume = this.audio.createGain();
    tone.frequency.value = pitch;
    volume.gain.setValueAtTime(0.0001, at);
    volume.gain.exponentialRampToValueAtTime(0.5, at + 0.02);
    volume.gain.exponentialRampToValueAtTime(0.0001, at + length);
    tone.connect(volume).connect(this.audio.destination);
    tone.start(at);
    tone.stop(at + length);
  }

  start() {
    this.stop();
    const ring = () => {
      if (this.enabled) [0, 0.3, 0.6].forEach((delay) => this.beep(880, delay, 0.25));
      navigator.vibrate?.([300, 150, 300, 150, 300]);
    };
    ring();
    this.timer = setInterval(ring, REPEAT_MS);
    this.limit = setTimeout(() => this.stop(), STOP_AFTER_MS);
  }

  stop() {
    if (!this.timer) return;
    clearInterval(this.timer);
    this.timer = null;
    clearTimeout(this.limit);
    navigator.vibrate?.(0);
  }
}
