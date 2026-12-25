// Adaptive resolution. Watches real frame time, moves the internal render scale in coarse steps, and as a last resort
// asks for a lower quality tier. Each failed attempt to go back up doubles the wait before the next, so it settles.
export const STEPS = [.55, .65, .75, .87, 1];
const DOWN = { ultra: 'high', high: 'medium', medium: 'low' };

export function createGovernor({ getQuality, setScale, setQuality, enabled = true }) {
  let i = STEPS.length - 1, ema = 0, hold = 2, over = 0, under = 0, starve = 0, last = 0, wait = 6, raisedAt = -1e9, clock = 0;
  let locked = false, demotions = 0, frames = 0, before = 0, flat = 0, capped = false, active = enabled, floor = 0, emaAtDemotion = 0;
  const apply = (n) => { i = n; hold = .8; over = under = 0; frames = 0; setScale(STEPS[i]); };
  const g = {
    get scale() { return STEPS[i]; }, get frameTime() { return ema; }, get demotions() { return demotions; }, get locked() { return locked; }, get capped() { return capped; },
    // The player chose a tier: never change it for them, and do not go below 0.75 scale.
    lock() { locked = true; floor = 2; if (i < floor) apply(floor); },
    setEnabled(b) { active = b; if (!b && i !== STEPS.length - 1) apply(STEPS.length - 1); },
    resetTimer() { last = 0; hold = Math.max(hold, 1); },
    tick(now) {
      if (!active) return;
      const d = now - last; const first = last === 0; last = now;
      if (first || d > 250 || d <= 0 || (typeof document !== 'undefined' && document.hidden)) { hold = Math.max(hold, .5); return; } // tab switch, load hitch
      const s = d / 1000; clock += s;
      if (hold > 0) { hold -= s; ema = 0; return; }
      ema = ema ? ema + (d - ema) * Math.min(1, s / .35) : d; frames++;
      if (frames < 12) return;
      over = ema > 19.5 ? over + s : Math.max(0, over - s * 2);
      under = ema < 17.6 ? under + s : 0;
      if (over > .7 && i > floor && !capped) {
        // If the last two drops bought nothing, resolution is not the bottleneck (CPU bound, or a capped display).
        if (before && ema > before * .94) flat++; else flat = 0;
        if (flat >= 2) { flat = 0; before = 0; capped = true; under = 0; apply(Math.min(STEPS.length - 1, i + 2)); return; }
        before = ema;
        if (clock - raisedAt < 5) wait = Math.min(120, wait * 2);
        apply(Math.max(floor, i - (ema > 30 ? 2 : 1)));
      } else if (under > wait && i < STEPS.length - 1) { raisedAt = clock; before = 0; apply(i + 1); }
      // Still slow with nothing left to give: one tier down, at most twice, never back up on its own.
      starve = ema > 25.5 && (i <= floor || capped) ? starve + s : Math.max(0, starve - s);
      if (starve > 4 && !locked && demotions < 2) {
        const next = DOWN[getQuality()]; starve = 0;
        if (demotions && ema > emaAtDemotion * .94) { demotions = 2; return; } // the last one did not help (30 Hz display, CPU bound)
        if (next) { emaAtDemotion = ema; demotions++; hold = 2.5; before = 0; capped = false; over = under = 0; frames = 0; setQuality(next); }
      }
    },
  };
  return g;
}
