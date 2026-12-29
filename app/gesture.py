"""Pure elapsed-time controller. Positive pitch = chin down. No I/O here."""
from dataclasses import dataclass
from math import exp, isfinite
from statistics import median


@dataclass(frozen=True, slots=True)
class Pose:
    pitch: float
    yaw: float
    roll: float


@dataclass(frozen=True, slots=True)
class Reading:
    state: str
    delta: float = 0.0
    progress: float = 0.0
    steps: int = 0


@dataclass(slots=True)
class Options:
    threshold: float = 6.0
    interval: float = 0.34
    single: bool = False
    reverse: bool = False
    tilt: bool = True


class Controller:
    CAL_TIME = 1.35
    MAX_GAP = 0.32
    HOLD = 0.26
    REST = 0.22
    SIDE_HOLD = 1.0
    MAX_RUN = 10.0

    def __init__(self, options=None):
        self.options = options or Options()
        self.calibrate()

    def calibrate(self):
        self.base = None
        self.last_t = None
        self.samples = []
        self.paused = False
        self.side_locked = False
        self.side_start = None
        self.reset_movement()

    def reset_movement(self):
        self.filtered = None
        self.center_time = None
        self.armed = False
        self.start = None
        self.direction = 0
        self.running = False
        self.due = 0.0

    def _cancel(self):
        self.direction = 0
        self.start = None
        self.running = False

    def toggle(self):
        self.paused = not self.paused
        self.side_locked = True
        self.side_start = None
        self.samples.clear()
        self.reset_movement()

    def _lost(self, reason):
        self.samples.clear()
        self.side_start = None
        self.reset_movement()
        return Reading('paused' if self.paused else reason)

    def _calibration(self, t, p):
        if self.paused:
            return Reading('paused')
        if abs(p.yaw) > 30 or abs(p.pitch) > 42 or abs(p.roll) > 45:
            return self._lost('align')
        self.samples.append((t, p))
        pts = [s[1] for s in self.samples]
        if len(pts) >= 3:
            for values, tolerance in (([a.pitch for a in pts], 5.0),
                                      ([a.yaw for a in pts], 8.0),
                                      ([a.roll for a in pts], 6.0)):
                if max(values) - min(values) > tolerance:
                    self.samples = [(t, p)]
                    return Reading('steady')
        progress = min((t-self.samples[0][0])/self.CAL_TIME, len(pts)/9, 1.0)
        if progress < 1.0:
            return Reading('calibration', progress=progress)
        self.base = Pose(*(median(getattr(a, name) for a in pts)
                           for name in ('pitch', 'yaw', 'roll')))
        self.samples.clear()
        self.armed = True
        self.filtered = 0.0
        return Reading('ready')

    def feed(self, t: float, p: Pose | None, reason='missing') -> Reading:
        dt = 0 if self.last_t is None else t-self.last_t
        if dt < 0 or dt > self.MAX_GAP:
            self._lost('missing')
        self.last_t = t
        if p is None:
            return self._lost(reason)
        if not all(map(isfinite, (p.pitch, p.yaw, p.roll))):
            return self._lost('missing')
        if self.base is None:
            return self._calibration(t, p)

        raw = p.pitch - self.base.pitch
        roll = p.roll - self.base.roll
        if abs(p.yaw-self.base.yaw) > 23 or abs(p.yaw) > 40 or abs(raw) > 27:
            return self._lost('align')

        # A held ear-to-shoulder movement is one toggle until upright again.
        if abs(roll) < 11:
            self.side_locked = False
        if self.options.tilt and abs(roll) >= 21:
            self.reset_movement()
            if self.side_locked:
                return Reading('paused' if self.paused else 'center')
            sign = 1 if roll > 0 else -1
            if self.side_start is None or self.side_start[1] != sign:
                self.side_start = (t, sign)
            progress = (t-self.side_start[0])/self.SIDE_HOLD
            if progress >= 1:
                self.toggle()
                self.side_locked = True
                return Reading('paused' if self.paused else 'center')
            return Reading('resuming' if self.paused else 'pausing', progress=progress)
        self.side_start = None
        if self.paused:
            return Reading('paused')
        if abs(roll) >= 15:
            return self._lost('align')

        threshold = self.options.threshold
        neutral = threshold * 0.55
        if self.filtered is None or dt <= 0:
            self.filtered = raw
        else:
            self.filtered += (raw-self.filtered) * (1-exp(-dt/0.075))
        delta = self.filtered
        at_rest = abs(raw) <= neutral and abs(delta) < threshold
        if not self.armed:
            if not at_rest:
                self.center_time = None
                return Reading('center', delta)
            if self.center_time is None:
                self.center_time = t
            if t-self.center_time < self.REST:
                return Reading('center', delta)
            self.armed = True

        if self.direction:
            # Stop immediately on an unfiltered return or direction change.
            if raw*self.direction < neutral or delta*self.direction < neutral:
                was_running = self.running
                self._cancel()
                if was_running and not at_rest:
                    self.reset_movement()
                    return Reading('center', delta)
                return Reading('ready', delta)
        if not self.direction:
            if abs(delta) < threshold or abs(raw) < threshold:
                return Reading('ready', delta)
            self.direction = 1 if delta > 0 else -1
            self.start = t
        if not self.running:
            if raw * self.direction < threshold*0.82:
                self._cancel()
                return Reading('ready', delta)
            progress = (t-self.start)/self.HOLD
            if progress < 1:
                return Reading('hold', delta, progress)
            self.running = True
            self.due = t

        if t-self.start >= self.MAX_RUN:
            self.reset_movement()
            return Reading('center', delta)
        step = self.direction if self.options.reverse else -self.direction
        state = 'up' if step > 0 else 'down'
        if t < self.due:
            return Reading(state, delta)
        # At most one detent per new observation. Never replay a backlog.
        self.due = t + self.options.interval
        if self.options.single:
            self.reset_movement()
        return Reading(state, delta, steps=step)
