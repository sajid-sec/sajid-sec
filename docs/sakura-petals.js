/**
 * SakuraPetalEngine — Multi-layer natural cherry blossom petal animation engine.
 * Designed for Soft Pastel Sakura preview: layered depth, organic flutter/tumbling,
 * smooth wind + periodic gusts, sprite caching, object pooling, DPR cap <= 2,
 * visibility/IntersectionObserver pausing, and prefers-reduced-motion support.
 */
(function (global) {
  'use strict';

  const LAYER_PRESETS = {
    bg: {
      ratio: 0.45,
      sizeMin: 4.5,
      sizeMax: 7.5,
      vyMin: 16,
      vyMax: 28,
      vxDrift: 8,
      alphaMin: 0.14,
      alphaMax: 0.26,
      swayAmpMin: 8,
      swayAmpMax: 18,
      flutterMin: 1.0,
      flutterMax: 2.0,
      soft: true,
    },
    mid: {
      ratio: 0.40,
      sizeMin: 7.5,
      sizeMax: 11.5,
      vyMin: 28,
      vyMax: 46,
      vxDrift: 14,
      alphaMin: 0.28,
      alphaMax: 0.46,
      swayAmpMin: 14,
      swayAmpMax: 30,
      flutterMin: 1.8,
      flutterMax: 3.4,
      soft: false,
    },
    fg: {
      ratio: 0.15,
      sizeMin: 11.5,
      sizeMax: 16.0,
      vyMin: 44,
      vyMax: 68,
      vxDrift: 20,
      alphaMin: 0.36,
      alphaMax: 0.56,
      swayAmpMin: 20,
      swayAmpMax: 42,
      flutterMin: 2.6,
      flutterMax: 4.6,
      soft: false,
    },
  };

  const PALETTES = {
    dark: [
      { fill: '#ff9ebb', shade: '#f472a1' },
      { fill: '#ffe5ec', shade: '#ffc2d4' },
      { fill: '#ffb8d0', shade: '#ff85b3' },
      { fill: '#7ee8fa', shade: '#56cfe1' },
    ],
    light: [
      { fill: '#e05780', shade: '#be3b63' },
      { fill: '#fbcfe8', shade: '#f472b6' },
      { fill: '#f9a8d4', shade: '#ec4899' },
      { fill: '#0ea5e9', shade: '#0284c7' },
    ],
  };

  function rand(min, max) {
    return min + Math.random() * (max - min);
  }

  function clamp(v, lo, hi) {
    return v < lo ? lo : v > hi ? hi : v;
  }

  /**
   * Draws an organic sakura petal with characteristic tip notch onto an offscreen canvas.
   */
  function createPetalSprite(paletteColor, soft) {
    const size = 48;
    const off = document.createElement('canvas');
    off.width = size;
    off.height = size;
    const c = off.getContext('2d');
    if (!c) return off;

    c.translate(size / 2, size / 2);

    if (soft) {
      c.shadowColor = paletteColor.fill;
      c.shadowBlur = 4;
    }

    const grad = c.createRadialGradient(-3, -2, 2, 0, 0, 18);
    grad.addColorStop(0, paletteColor.fill);
    grad.addColorStop(1, paletteColor.shade);
    c.fillStyle = grad;

    // Classic sakura silhouette: rounded base tapering into a split/notched outer tip
    c.beginPath();
    c.moveTo(0, 14);
    c.bezierCurveTo(-11, 10, -14, -4, -6, -13);
    c.quadraticCurveTo(-2, -14, 0, -9);
    c.quadraticCurveTo(2, -14, 6, -13);
    c.bezierCurveTo(14, -4, 11, 10, 0, 14);
    c.closePath();
    c.fill();

    // Delicate inner vein highlight
    c.strokeStyle = 'rgba(255, 255, 255, 0.24)';
    c.lineWidth = 0.8;
    c.beginPath();
    c.moveTo(0, 11);
    c.quadraticCurveTo(0.8, 0, 0, -7);
    c.stroke();

    return off;
  }

  class SakuraPetalEngine {
    constructor(canvas, options) {
      this.canvas = canvas;
      this.ctx = canvas && canvas.getContext ? canvas.getContext('2d') : null;
      this.opts = Object.assign(
        {
          count: 34,
          burstPool: 28,
          theme: 'dark',
          observeElement: null,
          reducedMotionQuery:
            typeof global.matchMedia === 'function'
              ? global.matchMedia('(prefers-reduced-motion: reduce)')
              : { matches: false },
          centerClearance: 0, // 0..0.4 reduces alpha subtly over central reading band on bg/mid/fg
        },
        options || {}
      );

      this.width = 0;
      this.height = 0;
      this.dpr = 1;
      this.theme = this.opts.theme === 'light' ? 'light' : 'dark';
      this.sprites = { dark: [], light: [] };

      this.ambientPool = [];
      this.burstPool = [];
      this.rafId = 0;
      this.running = false;
      this.hiddenPaused = false;
      this.offscreenPaused = false;
      this.lastTs = 0;
      this.elapsed = 0;

      // Smooth wind & periodic gust state
      this.windBase = 10;
      this.gustTimer = rand(5, 9);
      this.gustAge = 0;
      this.gustDuration = 0;
      this.gustPeak = 0;
      this.gustDir = 1;
      this.currentWind = 10;

      this.frameCount = 0;

      if (!this.ctx) return;

      this._buildSpriteCache();
      this.resize();
      this._initPools();
      this._bindEvents();

      if (!this.isReducedMotion()) {
        this.start();
      } else {
        this.clear();
      }
    }

    _buildSpriteCache() {
      ['dark', 'light'].forEach((mode) => {
        this.sprites[mode] = PALETTES[mode].map((col) => ({
          sharp: createPetalSprite(col, false),
          soft: createPetalSprite(col, true),
        }));
      });
    }

    isReducedMotion() {
      return Boolean(this.opts.reducedMotionQuery && this.opts.reducedMotionQuery.matches);
    }

    _bindEvents() {
      this._onResize = () => this.resize();
      global.addEventListener('resize', this._onResize, { passive: true });

      this._onVisibility = () => {
        this.hiddenPaused = document.hidden;
        if (this.hiddenPaused) {
          this._stopLoop();
        } else {
          this._syncRunState();
        }
      };
      document.addEventListener('visibilitychange', this._onVisibility);

      const mq = this.opts.reducedMotionQuery;
      this._onMotionChange = () => {
        if (this.isReducedMotion()) {
          this.clear();
          this._stopLoop();
        } else {
          this._syncRunState();
        }
      };
      if (mq && typeof mq.addEventListener === 'function') {
        mq.addEventListener('change', this._onMotionChange);
      } else if (mq && typeof mq.addListener === 'function') {
        mq.addListener(this._onMotionChange);
      }

      if (this.opts.observeElement && typeof IntersectionObserver !== 'undefined') {
        this._io = new IntersectionObserver(
          (entries) => {
            for (const entry of entries) {
              this.offscreenPaused = !entry.isIntersecting;
            }
            if (this.offscreenPaused) {
              this._stopLoop();
            } else {
              this._syncRunState();
            }
          },
          { threshold: 0.02 }
        );
        this._io.observe(this.opts.observeElement);
      }
    }

    resize() {
      if (!this.canvas || !this.ctx) return;
      const rect = this.opts.observeElement
        ? this.opts.observeElement.getBoundingClientRect()
        : { width: global.innerWidth, height: global.innerHeight };

      this.width = Math.max(1, Math.round(rect.width || global.innerWidth));
      this.height = Math.max(1, Math.round(rect.height || global.innerHeight));
      this.dpr = Math.min(global.devicePixelRatio || 1, 2);
      // Scale active petal density down cleanly on narrow mobile screens for smooth performance
      const densityScale = global.innerWidth < 640 ? 0.6 : 1;
      this.activeAmbientLimit = Math.max(6, Math.round(this.opts.count * densityScale));

      this.canvas.width = Math.round(this.width * this.dpr);
      this.canvas.height = Math.round(this.height * this.dpr);
      this.ctx.setTransform(this.dpr, 0, 0, this.dpr, 0, 0);
    }

    _pickLayer(index) {
      // Interleave depth tiers so partial mobile slices retain balanced bg/mid/fg depth
      const slot = index % 20;
      if (slot === 2 || slot === 9 || slot === 16) return 'fg';
      if (slot % 2 === 0) return 'bg';
      return 'mid';
    }

    _spawnAmbientPetal(p, initialScatter) {
      const preset = LAYER_PRESETS[p.layer];
      p.size = rand(preset.sizeMin, preset.sizeMax);
      p.vy = rand(preset.vyMin, preset.vyMax);
      p.vx = rand(-preset.vxDrift, preset.vxDrift);
      p.alpha = rand(preset.alphaMin, preset.alphaMax);
      p.swayAmp = rand(preset.swayAmpMin, preset.swayAmpMax);
      p.swayFreq = rand(0.6, 1.45);
      p.swayPhase = rand(0, Math.PI * 2);
      p.rot = rand(0, Math.PI * 2);
      p.vRot = rand(-1.3, 1.3);
      p.flutterFreq = rand(preset.flutterMin, preset.flutterMax);
      p.flutterPhase = rand(0, Math.PI * 2);
      p.soft = preset.soft;
      // Pick predominantly pink/petal hues; sky blue subtly (~18%)
      p.colorIdx = Math.random() < 0.18 ? 3 : Math.floor(Math.random() * 3);

      const margin = p.size + 18;
      if (initialScatter) {
        p.x = rand(-margin, this.width + margin);
        p.y = rand(-margin, this.height);
      } else {
        // Spawn cleanly along top edge (and slight upwind offset) so entry fades in organically
        p.x = rand(-margin, this.width + margin);
        p.y = -margin - rand(0, 36);
      }
      return p;
    }

    _initPools() {
      const total = this.opts.count;
      this.ambientPool = [];
      for (let i = 0; i < total; i++) {
        const layer = this._pickLayer(i);
        this.ambientPool.push(this._spawnAmbientPetal({ layer }, true));
      }

      this.burstPool = [];
      for (let i = 0; i < this.opts.burstPool; i++) {
        this.burstPool.push({
          active: false,
          x: 0,
          y: 0,
          vx: 0,
          vy: 0,
          size: 8,
          rot: 0,
          vRot: 0,
          flutterPhase: 0,
          flutterFreq: 4,
          alpha: 0,
          life: 0,
          maxLife: 1,
          colorIdx: 0,
        });
      }
    }

    setTheme(mode) {
      this.theme = mode === 'light' ? 'light' : 'dark';
    }

    triggerGust(strength, duration) {
      if (this.isReducedMotion()) return;
      this.gustDir = Math.random() < 0.72 ? 1 : -1;
      this.gustPeak = clamp(strength || 58, 20, 110);
      this.gustDuration = clamp(duration || 2.8, 1.2, 5.0);
      this.gustAge = 0;
    }

    spawnBurst(x, y, count) {
      if (this.isReducedMotion() || !this.ctx) return;
      const n = clamp(count || 5, 1, 10);
      let spawned = 0;
      for (let i = 0; i < this.burstPool.length && spawned < n; i++) {
        const b = this.burstPool[i];
        if (!b.active) {
          const angle = rand(-Math.PI * 0.9, -Math.PI * 0.1) + rand(-0.4, 0.4);
          const speed = rand(36, 95);
          b.active = true;
          b.x = x + rand(-8, 8);
          b.y = y + rand(-6, 6);
          b.vx = Math.cos(angle) * speed + 16;
          b.vy = Math.sin(angle) * speed;
          b.size = rand(6.5, 10.5);
          b.rot = rand(0, Math.PI * 2);
          b.vRot = rand(-4.0, 4.0);
          b.flutterPhase = rand(0, Math.PI * 2);
          b.flutterFreq = rand(3.5, 6.2);
          b.alpha = rand(0.45, 0.72);
          b.life = 0;
          b.maxLife = rand(0.9, 1.55);
          b.colorIdx = Math.random() < 0.25 ? 3 : Math.floor(Math.random() * 3);
          spawned++;
        }
      }
    }

    clear() {
      if (!this.ctx) return;
      this.ctx.clearRect(0, 0, this.width, this.height);
    }

    start() {
      if (this.isReducedMotion() || !this.ctx) return;
      this._syncRunState();
    }

    pause() {
      this.hiddenPaused = true;
      this._stopLoop();
    }

    resume() {
      this.hiddenPaused = false;
      this._syncRunState();
    }

    _syncRunState() {
      if (this.isReducedMotion() || this.hiddenPaused || this.offscreenPaused || !this.ctx) {
        return;
      }
      if (!this.running) {
        this.running = true;
        this.lastTs = performance.now();
        this.rafId = requestAnimationFrame((ts) => this._tick(ts));
      }
    }

    _stopLoop() {
      this.running = false;
      if (this.rafId) {
        cancelAnimationFrame(this.rafId);
        this.rafId = 0;
      }
    }

    _updateWind(dt) {
      this.elapsed += dt;
      // Gentle multi-harmonic background wind oscillation
      const wave =
        Math.sin(this.elapsed * 0.28) * 14 +
        Math.sin(this.elapsed * 0.71 + 1.3) * 7 +
        9;

      // Occasional organic wind gusts every ~7-13s
      this.gustTimer -= dt;
      if (this.gustTimer <= 0 && this.gustDuration <= 0) {
        this.triggerGust(rand(32, 62), rand(2.4, 4.0));
        this.gustTimer = rand(7.5, 13.5);
      }

      let gustOffset = 0;
      if (this.gustDuration > 0) {
        this.gustAge += dt;
        const p = this.gustAge / this.gustDuration;
        if (p >= 1) {
          this.gustDuration = 0;
        } else {
          // Smooth bell curve (sin^2 envelope)
          const env = Math.sin(p * Math.PI);
          gustOffset = env * env * this.gustPeak * this.gustDir;
        }
      }

      this.currentWind = wave + gustOffset;
    }

    _tick(ts) {
      if (!this.running) return;
      if (this.isReducedMotion()) {
        this.clear();
        this._stopLoop();
        return;
      }

      const dt = clamp((ts - this.lastTs) / 1000, 0.001, 0.05);
      this.lastTs = ts;
      this.frameCount++;

      this._updateWind(dt);
      this.ctx.clearRect(0, 0, this.width, this.height);

      const paletteSprites = this.sprites[this.theme];
      const depthWindFactor = { bg: 0.45, mid: 0.85, fg: 1.25 };
      const centerClr = this.opts.centerClearance;
      const dpr = this.dpr;
      const limit = Math.min(this.ambientPool.length, this.activeAmbientLimit || this.ambientPool.length);

      for (let i = 0; i < limit; i++) {
        const p = this.ambientPool[i];
        p.swayPhase += p.swayFreq * dt;
        p.flutterPhase += p.flutterFreq * dt;

        const swayVx = Math.cos(p.swayPhase) * p.swayAmp;
        const windForce = this.currentWind * depthWindFactor[p.layer];

        // Gentle flutter lift subtly slows descent when petal faces flat to air
        const tilt = Math.cos(p.flutterPhase);
        const flutterDrag = 0.84 + 0.16 * Math.abs(tilt);

        p.x += (p.vx + swayVx + windForce) * dt;
        p.y += p.vy * flutterDrag * dt;
        p.rot += (p.vRot + windForce * 0.012) * dt;

        const margin = p.size + 24;
        if (p.y > this.height + margin) {
          this._spawnAmbientPetal(p, false);
        } else if (p.x > this.width + margin) {
          p.x = -margin;
        } else if (p.x < -margin) {
          p.x = this.width + margin;
        }

        // Smooth edge fade-in at top and fade-out near bottom
        const topFade = clamp((p.y + 18) / 42, 0, 1);
        const bottomFade = clamp((this.height + 8 - p.y) / 48, 0, 1);
        let alpha = p.alpha * topFade * bottomFade;

        if (centerClr > 0 && this.width > 560) {
          const cx = Math.abs(p.x - this.width * 0.5) / (this.width * 0.5);
          if (cx < 0.68) {
            alpha *= 1 - centerClr * (1 - cx / 0.68);
          }
        }

        if (alpha <= 0.01) continue;

        const spriteSet = paletteSprites[p.colorIdx] || paletteSprites[0];
        const img = p.soft ? spriteSet.soft : spriteSet.sharp;
        const scale = p.size / 14;
        const scaleY = scale * (0.42 + 0.58 * Math.abs(tilt));
        const cos = Math.cos(p.rot);
        const sin = Math.sin(p.rot);

        this.ctx.globalAlpha = alpha;
        this.ctx.setTransform(
          dpr * cos * scale,
          dpr * sin * scale,
          dpr * -sin * scaleY,
          dpr * cos * scaleY,
          dpr * p.x,
          dpr * p.y
        );
        this.ctx.drawImage(img, -24, -24, 48, 48);
      }

      // Draw optional pooled burst petals (e.g. subtle card hover corners & link impacts)
      for (let i = 0; i < this.burstPool.length; i++) {
        const b = this.burstPool[i];
        if (!b.active) continue;
        b.life += dt;
        if (b.life >= b.maxLife) {
          b.active = false;
          continue;
        }
        const prog = b.life / b.maxLife;
        b.vy += 68 * dt; // gentle gravity settle
        b.vx *= Math.pow(0.28, dt);
        b.x += (b.vx + this.currentWind * 0.45) * dt;
        b.y += b.vy * dt;
        b.rot += b.vRot * dt;
        b.flutterPhase += b.flutterFreq * dt;

        const alpha = b.alpha * (1 - prog * prog);
        if (alpha <= 0.01) continue;

        const spriteSet = paletteSprites[b.colorIdx] || paletteSprites[0];
        const scale = b.size / 14;
        const scaleY = scale * (0.45 + 0.55 * Math.abs(Math.cos(b.flutterPhase)));
        const cos = Math.cos(b.rot);
        const sin = Math.sin(b.rot);

        this.ctx.globalAlpha = alpha;
        this.ctx.setTransform(
          dpr * cos * scale,
          dpr * sin * scale,
          dpr * -sin * scaleY,
          dpr * cos * scaleY,
          dpr * b.x,
          dpr * b.y
        );
        this.ctx.drawImage(spriteSet.sharp, -24, -24, 48, 48);
      }

      this.ctx.globalAlpha = 1;
      this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

      this.rafId = requestAnimationFrame((nextTs) => this._tick(nextTs));
    }

    getStats() {
      return {
        running: this.running,
        frameCount: this.frameCount,
        ambientCount: this.ambientPool.length,
        activeAmbientCount: Math.min(this.ambientPool.length, this.activeAmbientLimit || this.ambientPool.length),
        activeBurst: this.burstPool.filter((b) => b.active).length,
        theme: this.theme,
        dpr: this.dpr,
        hiddenPaused: this.hiddenPaused,
        offscreenPaused: this.offscreenPaused,
        reducedMotion: this.isReducedMotion(),
      };
    }

    destroy() {
      this._stopLoop();
      if (this._onResize) global.removeEventListener('resize', this._onResize);
      if (this._onVisibility) document.removeEventListener('visibilitychange', this._onVisibility);
      const mq = this.opts.reducedMotionQuery;
      if (mq && this._onMotionChange) {
        if (typeof mq.removeEventListener === 'function') mq.removeEventListener('change', this._onMotionChange);
        else if (typeof mq.removeListener === 'function') mq.removeListener(this._onMotionChange);
      }
      if (this._io) this._io.disconnect();
      this.clear();
    }
  }

  global.SakuraPetalEngine = SakuraPetalEngine;
})(window);
