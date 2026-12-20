"use strict";

class Synth {
  unlock() {
    try {
      const Audio = window.AudioContext || window.webkitAudioContext;
      if (!Audio) return;
      if (!this.context) this.context = new Audio();
      if (this.context.state === "suspended") this.context.resume().catch(() => {});
    } catch {
      // An unavailable audio device must not stop a match.
    }
  }

  play(name) {
    if (!this.context) return;
    const ctx = this.context;
    const [frequencies, ms] = Pinpon.TONES[name];
    const duration = ms / 1000;
    frequencies.forEach((frequency, i) => {
      const at = ctx.currentTime + i * duration;
      const oscillator = ctx.createOscillator();
      const gain = ctx.createGain();
      oscillator.type = "triangle";
      oscillator.frequency.value = frequency;
      gain.gain.setValueAtTime(0, at);
      gain.gain.linearRampToValueAtTime(0.18, at + 0.004);
      gain.gain.exponentialRampToValueAtTime(0.001, at + duration);
      oscillator.connect(gain).connect(ctx.destination);
      oscillator.start(at);
      oscillator.stop(at + duration);
    });
  }
}

class BrowserPlayer {
  constructor() {
    this.canvas = document.querySelector("canvas");
    this.ctx = this.canvas.getContext("2d");
    this.actions = document.getElementById("actions");
    this.status = document.getElementById("status");
    this.audio = new Synth();
    this.pointers = new Map();
    this.storageKey = "pinpon.preferences.v1";
    let saved;
    try {
      saved = JSON.parse(localStorage.getItem(this.storageKey));
    } catch { /* Private browsing can disable storage. */ }
    const record = Number.isSafeInteger(saved?.record) ? Math.max(0, saved.record) : 0;
    this.session = new Pinpon.Session(record, saved?.muted === true, 1 + Math.floor(Math.random() * 2147483646));
    this.view = new Pinpon.View(this.session, this);
    this.reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
    this.bind();
    this.layout();
    this.last = performance.now();
    requestAnimationFrame(time => this.frame(time));
  }

  box(x, y, width, height, color) {
    this.ctx.fillStyle = color;
    this.ctx.fillRect(x, y, width, height);
  }

  save() {
    const { record, muted } = this.session;
    try {
      localStorage.setItem(this.storageKey, JSON.stringify({ record, muted }));
    } catch { /* Keep settings in memory when localStorage is unavailable. */ }
  }

  layout() {
    const v = this.view;
    const s = this.session;
    v.full = Boolean(document.fullscreenElement);
    v.resize(this.canvas.clientWidth, this.canvas.clientHeight);
    this.canvas.width = v.w;
    this.canvas.height = v.h;
    document.body.classList.toggle("dim", s.screen !== "home");
    this.actions.replaceChildren();
    for (const b of v.buttons) {
      if (b.action === "full" && !document.fullscreenEnabled) continue;
      const el = document.createElement("button");
      el.type = "button";
      el.dataset.action = b.action;
      el.setAttribute("aria-label", b.label);
      el.title = b.label;
      Object.assign(el.style, {
        left: b.x / v.w * 100 + "%", top: b.y / v.h * 100 + "%",
        width: b.w / v.w * 100 + "%", height: b.h / v.h * 100 + "%"
      });
      el.addEventListener("click", () => this.activate(b.action));
      el.addEventListener("pointerenter", event => {
        if (event.pointerType === "mouse") s.focus = b.action;
      });
      el.addEventListener("pointerleave", () => { if (s.focus === b.action) s.focus = ""; });
      el.addEventListener("focus", () => { s.focus = b.action; });
      el.addEventListener("blur", () => { s.focus = ""; });
      this.actions.append(el);
    }
    if (!document.fullscreenEnabled) v.buttons = v.buttons.filter(b => b.action !== "full");
    const labels = { home: "Ana menü", solo: "Zorluk seç", help: "Nasıl oynanır?",
      play: "Maç", paused: "Duraklatıldı", over: "Maç bitti" };
    this.status.textContent = labels[s.screen];
    this.lastPaint = "";
    this.paint();
  }

  paint() {
    this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
    this.view.paint();
  }

  sound() {
    const s = this.session;
    if (!s.muted) for (const event of s.sounds) this.audio.play(event);
    s.sounds = [];
  }

  activate(action) {
    if (!action) return;
    if (action === "full") {
      if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
      else document.documentElement.requestFullscreen?.().catch(() => {});
      return;
    }
    this.audio.unlock();
    const before = this.session.screen;
    this.session.activate(action, this.view.portrait);
    if (before !== this.session.screen) this.pointers.clear();
    if (action === "sound") this.save();
    this.sound();
    this.layout();
  }

  point(event) {
    const rect = this.canvas.getBoundingClientRect();
    const x = (event.clientX - rect.left) * this.view.w / rect.width - this.view.left;
    const y = (event.clientY - rect.top) * this.view.h / rect.height - this.view.top;
    return { x: Math.max(0, x), y };
  }

  bind() {
    const s = this.session;
    const keys = { KeyA: "a", KeyD: "d", ArrowLeft: "left", ArrowRight: "right",
      ArrowUp: "up", ArrowDown: "down", Escape: "escape", Space: "space", Enter: "enter" };
    window.addEventListener("keydown", e => {
      if (e.altKey || e.metaKey || e.ctrlKey) return;
      const key = keys[e.code];
      if (!key && !["KeyM", "KeyF"].includes(e.code)) return;
      if (e.target.tagName === "BUTTON" && ["space", "enter"].includes(key)
          && e.target.matches(":focus-visible") && e.target.dataset.action === s.focus) return;
      e.preventDefault();
      if (e.repeat) return;
      if (key) s.keys[key] = true;
      const action = e.code === "KeyM" ? "sound" : e.code === "KeyF" ? "full" : this.view.navigate(key);
      this.activate(action);
    });
    window.addEventListener("keyup", e => {
      if (keys[e.code]) s.keys[keys[e.code]] = false;
    });
    this.canvas.addEventListener("pointerdown", e => {
      if (s.screen !== "play" || e.button !== 0) return;
      this.audio.unlock();
      const { x, y } = this.point(e);
      const key = !s.match.rival && y < s.match.height / 2 ? "top_target" : "bottom_target";
      if ([...this.pointers.values()].includes(key)) return;
      this.canvas.setPointerCapture(e.pointerId);
      this.pointers.set(e.pointerId, key);
      s[key] = x;
    });
    this.canvas.addEventListener("pointermove", e => {
      const key = this.pointers.get(e.pointerId);
      if (key) s[key] = this.point(e).x;
    });
    const release = e => {
      const key = this.pointers.get(e.pointerId);
      if (key) s[key] = -1;
      this.pointers.delete(e.pointerId);
    };
    for (const event of ["pointercancel", "lostpointercapture", "pointerup"]) {
      this.canvas.addEventListener(event, release);
    }
    const pause = () => {
      this.pointers.clear();
      s.blur();
      this.last = performance.now();
      this.layout();
    };
    window.addEventListener("blur", pause);
    document.addEventListener("visibilitychange", () => { if (document.hidden) pause(); });
    document.addEventListener("fullscreenchange", () => this.layout());
    window.addEventListener("resize", () => this.layout());
  }

  frame(time) {
    const s = this.session;
    const before = s.screen;
    const record = s.record;
    const dt = Math.max(0, (time - this.last) / 1000);
    this.last = time;
    if (!this.reduceMotion || s.screen === "play") s.advance(dt);
    if (s.record !== record) this.save();
    this.sound();
    if (before !== s.screen) {
      this.pointers.clear();
      this.layout();
    }
    // Repaint a stationary menu only for focus changes or twinkling stars.
    const phase = s.screen === "home" ? Math.floor(s.time * 2) : 0;
    const stamp = s.screen + s.focus + phase;
    if (stamp !== this.lastPaint || s.screen === "play") this.paint();
    this.lastPaint = stamp;
    requestAnimationFrame(next => this.frame(next));
  }
}

const player = new BrowserPlayer();
