// The breathing wave as stacked 10-second strips, like a paper trace, so that even
// 60 breaths a minute leave marks far enough apart to tap on a phone.
const STRIP_SECONDS = 10;
const STRIP_HEIGHT = 80;
const GAP = 8;
const PAD = 8; // px left and right of the trace, so edge marks are not cut off

export class BreathChart {
  /** onToggle(time, existingMark or null) is called in edit mode. */
  constructor(canvas, record, { editable, onToggle }) {
    this.canvas = canvas;
    this.wave = record.waveform.values;
    this.hz = record.waveform.hz;
    this.flagged = record.flagged_segments ?? [];
    this.seconds = this.wave.length / this.hz;
    this.strips = Math.max(1, Math.ceil(this.seconds / STRIP_SECONDS - 0.05));
    this.peak = Math.max(...this.wave.map(Math.abs), 0.1);
    this.original = new Set(record.breath_times);
    this.marks = [...record.breath_times];
    this.cursor = null;
    this.onToggle = onToggle;
    canvas.style.height = `${this.strips * (STRIP_HEIGHT + GAP) - GAP}px`;
    this.observer = new ResizeObserver(() => this.draw());
    this.observer.observe(canvas);
    if (editable) {
      canvas.classList.add("editable");
      canvas.addEventListener("click", (e) => this.tap(e));
      canvas.addEventListener("keydown", (e) => this.key(e));
    }
  }

  destroy() { this.observer.disconnect(); }

  setMarks(marks) { this.marks = marks; this.draw(); }

  valueAt(time) {
    const at = Math.min(this.wave.length - 1, Math.max(0, time * this.hz));
    const i = Math.floor(at);
    return this.wave[i] + ((this.wave[i + 1] ?? this.wave[i]) - this.wave[i]) * (at - i);
  }

  isFlagged(time) { return this.flagged.some(([from, to]) => time >= from && time <= to); }

  place(time) {
    const strip = Math.min(this.strips - 1, Math.floor(time / STRIP_SECONDS));
    return {
      x: PAD + ((time - strip * STRIP_SECONDS) / STRIP_SECONDS) * (this.width - 2 * PAD),
      y: strip * (STRIP_HEIGHT + GAP) + 50 - (this.valueAt(time) / this.peak) * 22,
    };
  }

  /** Highest point of the wave within 0.4 s of a tap. */
  snap(time) {
    const from = Math.max(0, Math.ceil((time - 0.4) * this.hz));
    const to = Math.min(this.wave.length - 1, Math.floor((time + 0.4) * this.hz));
    let best = Math.min(to, Math.max(from, Math.round(time * this.hz)));
    for (let i = from; i <= to; i++) if (this.wave[i] > this.wave[best]) best = i;
    return best / this.hz;
  }

  toggle(time) {
    const nearest = this.marks.reduce((a, b) => (a === null || Math.abs(b - time) < Math.abs(a - time) ? b : a), null);
    if (nearest !== null && Math.abs(nearest - time) <= 0.35) return this.onToggle(nearest, nearest);
    const peak = this.snap(time);
    // A tap on the flank of a marked peak means that peak, not a second breath on it.
    const same = this.marks.find((mark) => Math.abs(mark - peak) <= 0.25);
    return same === undefined ? this.onToggle(peak, null) : this.onToggle(same, same);
  }

  tap(event) {
    const box = this.canvas.getBoundingClientRect();
    const strip = Math.min(this.strips - 1, Math.max(0, Math.floor((event.clientY - box.top) / (STRIP_HEIGHT + GAP))));
    const share = (event.clientX - box.left - PAD) / (box.width - 2 * PAD);
    const time = (strip + Math.min(1, Math.max(0, share))) * STRIP_SECONDS;
    this.cursor = null;
    if (time <= this.seconds) this.toggle(time);
  }

  key(event) {
    const move = { ArrowLeft: -0.2, ArrowRight: 0.2, ArrowUp: -STRIP_SECONDS, ArrowDown: STRIP_SECONDS }[event.key];
    if (move) this.cursor = Math.min(this.seconds, Math.max(0, (this.cursor ?? -move) + move));
    else if ((event.key === "Enter" || event.key === " ") && this.cursor !== null) this.toggle(this.cursor);
    else return;
    event.preventDefault();
    this.draw();
  }

  draw() {
    const ratio = window.devicePixelRatio || 1;
    this.width = this.canvas.clientWidth;
    const height = this.canvas.clientHeight;
    if (!this.width) return;
    this.canvas.width = this.width * ratio;
    this.canvas.height = height * ratio;
    const c = this.canvas.getContext("2d");
    c.scale(ratio, ratio);
    const css = getComputedStyle(document.documentElement);
    const color = (name) => css.getPropertyValue(`--${name}`).trim();
    const px = (seconds) => PAD + (seconds / STRIP_SECONDS) * (this.width - 2 * PAD);

    for (let strip = 0; strip < this.strips; strip++) this.drawStrip(c, strip, px, color);

    for (const mark of this.marks) {
      const { x, y } = this.place(mark);
      const own = !this.original.has(mark);
      c.beginPath();
      if (own) {
        c.moveTo(x, y - 8);
        for (const [dx, dy] of [[8, 0], [0, 8], [-8, 0]]) c.lineTo(x + dx, y + dy);
        c.closePath();
      } else c.arc(x, y, 5, 0, 7);
      c.fillStyle = color(own ? "added" : "ink");
      c.fill();
      c.strokeStyle = color("card");
      c.lineWidth = 2;
      c.stroke();
    }

    c.font = `14px ${css.getPropertyValue("--font")}`;
    c.fillStyle = color("muted");
    for (let strip = 0; strip < this.strips; strip++) {
      c.fillText(`0:${String(strip * STRIP_SECONDS).padStart(2, "0")}`, PAD, strip * (STRIP_HEIGHT + GAP) + 16);
    }
    if (this.cursor !== null) {
      const top = Math.min(this.strips - 1, Math.floor(this.cursor / STRIP_SECONDS)) * (STRIP_HEIGHT + GAP);
      c.strokeStyle = color("ink");
      c.lineWidth = 2;
      c.strokeRect(this.place(this.cursor).x - 5, top + 2, 10, STRIP_HEIGHT - 4);
    }
  }

  drawStrip(c, strip, px, color) {
    const top = strip * (STRIP_HEIGHT + GAP);
    const from = strip * STRIP_SECONDS;
    c.save();
    c.beginPath();
    c.rect(0, top, this.width, STRIP_HEIGHT);
    c.clip();
    c.fillStyle = color("card");
    c.fillRect(0, top, this.width, STRIP_HEIGHT);
    c.fillStyle = color("flagged");
    for (const [start, end] of this.flagged) {
      const a = Math.max(start, from) - from;
      const b = Math.min(end, from + STRIP_SECONDS) - from;
      if (b > a) c.fillRect(px(a), top, px(b) - px(a), STRIP_HEIGHT);
    }
    c.strokeStyle = color("line");
    c.lineWidth = 1;
    c.beginPath();
    for (let s = 2; s < STRIP_SECONDS; s += 2) {
      c.moveTo(Math.round(px(s)) + 0.5, top);
      c.lineTo(Math.round(px(s)) + 0.5, top + STRIP_HEIGHT);
    }
    c.stroke();
    c.strokeStyle = color("primary");
    c.lineWidth = 2;
    c.lineJoin = "round";
    c.beginPath();
    const end = Math.min(this.seconds - 1 / this.hz, from + STRIP_SECONDS - 0.001);
    for (let time = from; time <= end; time += 0.1) {
      const { x, y } = this.place(time);
      c.lineTo(x, y);
    }
    c.stroke();
    c.restore();
  }
}
