"""Real-time acoustic echo canceller (AEC) demo.

Plays a far-end signal out of a speaker, records the microphone signal
(which contains the acoustic echo of the far-end signal plus near-end
speech), and removes the echo with an adaptive FIR filter so that only the
near-end speech is left in the output.

This file is a consolidation of the versioned demos that used to live in
this repo (``realtime_AEC_v0`` ... ``realtime_AEC_v12`` and the ``8k/``
variants).  The DSP core follows the newest version, ``8k/realtime_AEC_v12.py``
(verified 2021/11/05), with older behaviours kept behind ``--preset`` /
explicit flags where they differ.  See README.md for the full version map.

How it works
------------
* The far-end signal is played from a wav file (default ``8k/SP01_8k.wav``).
* The microphone signal is delayed relative to the far-end signal by the
  acoustic path + sound-card latency (measured at about 4005 samples at
  8 kHz on the original setup).  A ring buffer of the last 5 frames of
  far-end audio is kept, and the filter input window is sliced out of it
  with per-order offsets (see ``SHIFT_TABLE``); the offsets are re-measured
  at start-up from the recorded signal with a zero-crossing detector.
* An NLMS adaptive filter (``AdaptiveFilter``) models the echo path.
  Its output ``y`` is subtracted from the microphone signal ``d`` to give
  the error ``e`` (the echo-cancelled output).
* A double-talk detector (``DoubleTalkDetector``) watches the signal
  envelopes.  When near-end speech is present (double talk) the filter
  freezes, and a hold-off timer (``NoiseGate``) keeps it frozen for a
  short while afterwards, so near-end speech is never mistaken for echo.
* The filter coefficients, the near-end signal, the error signal and the
  double-talk state are plotted live with matplotlib.

Run it::

    python realtime_aec.py --far-end 8k/SP01_8k.wav

The DSP core (``AdaptiveFilter``, ``DoubleTalkDetector``, ``NoiseGate``,
``FarEndRingBuffer``) has no dependency on PyAudio or matplotlib, so it can
be imported and tested headless.  Only the live demo (``AECDemo``) needs
PyAudio, and only the live plot needs matplotlib.
"""

from __future__ import annotations

import argparse
import sys
import time
import wave
from dataclasses import dataclass, field

import numpy as np

try:  # Only needed for the live demo, not for the DSP core.
    import pyaudio
except ImportError:  # pragma: no cover - environment without audio hardware
    pyaudio = None

try:  # Only needed for the live plot, not for the DSP core.
    import matplotlib.pyplot as plt
except ImportError:  # pragma: no cover - headless environment
    plt = None


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

DEFAULT_SAMPLE_RATE = 8000
DEFAULT_FRAME = 1024          # Samples per callback frame (CHUNK in the old code).
RING_FRAMES = 5               # Far-end ring buffer holds this many frames.
INT16_MAX = 32767
INT16_SCALE = 32768.0         # int16 -> float normalisation used by the old code.

# Slicing of the far-end ring buffer, per filter order, as measured on the
# original setup (v11/v12).  The window for one frame is
# ``ring[start:end]`` and has length ``frame + order - 1``; its last
# ``frame`` samples are the far-end signal aligned with the current
# near-end frame.  The end index is the same for every order.
SHIFT_TABLE = {
    100: (2688, 3811),
    128: (2660, 3811),
    160: (2628, 3811),
}
SHIFT_TABLE_V9 = {          # Older constants from v9.0 (kept for --preset v9).
    100: (2579, 3702),
    128: (2551, 3702),
    160: (2519, 3702),
}

# Reference sample used by the zero-crossing delay calibration (v12: 2338;
# v11: 2330; v9.0: 2235).  The calibration measures the actual delay at
# start-up and shifts every entry of SHIFT_TABLE by the same amount.
CALIBRATION_REFERENCE = 2338

# Frames (counted from stream start) used for the delay calibration and for
# the filter reset (v12).
CALIBRATION_FRAME = 2
RESET_FRAME = 4


@dataclass
class AECConfig:
    """All tunable parameters of the demo.  Defaults reproduce v12."""

    sample_rate: int = DEFAULT_SAMPLE_RATE
    frame: int = DEFAULT_FRAME
    order: int = 160                    # Adaptive filter taps: 100, 128 or 160.
    mu: float = 0.02                    # Step size.  See the stability note below.
    dtd_mode: str = "dynamic"           # "dynamic" | "fixed" | "geigel" | "none"
    dtd_threshold: float = 1.125        # Envelope DTD threshold (v11/v12 call value).
    geigel_threshold: float = 0.5       # Geigel DTD threshold (v9 call value).
    use_nlms: bool = True               # NLMS (v12) vs plain LMS (v11 and older).
    loop: int = 1                       # Re-run each frame through the filter N times.
    aec_on: bool = True                 # v4.1 ON/OFF switch; False = passthrough.
    err_gain: float = 1.0               # Output gain (v11 used 1/16).
    mic_dc_offset: int = 255            # Subtracted from every mic sample (v11/v12).
    holdoff_seconds: float = 1.0 / 1.6  # Noise-gate freeze after double talk (v12).
    # v11/v9 used 1/3.2 s.
    far_end: str = "8k/SP01_8k.wav"
    out_choice: str = "near_end"        # "near_end" or "err_out" (v12 GUI default).
    in_device: int | None = None
    far_out_device: int | None = None
    out_device: int | None = None
    calibration_reference: int = CALIBRATION_REFERENCE
    shift_table: dict = field(default_factory=lambda: dict(SHIFT_TABLE))
    debug_frame_start: int = 12         # Debug recording window (v12: frames 12..170).
    debug_frame_end: int = 170
    save_debug_wavs: bool = True
    debug_prefix: str = "aec_debug"
    plot: bool = True
    plot_range: int = 54                # Accumulated plot length, in frames.

    def __post_init__(self) -> None:
        if self.order not in SHIFT_TABLE:
            raise ValueError(f"order must be one of {sorted(SHIFT_TABLE)}")
        if self.dtd_mode not in ("dynamic", "fixed", "geigel", "none"):
            raise ValueError(f"unknown dtd_mode {self.dtd_mode!r}")
        if self.out_choice not in ("near_end", "err_out"):
            raise ValueError(f"unknown out_choice {self.out_choice!r}")

    @property
    def shift_start(self) -> int:
        """Start index of the far-end window in the ring buffer."""
        return self.shift_table[self.order][0]

    @property
    def shift_end(self) -> int:
        """End index of the far-end window in the ring buffer."""
        return self.shift_table[self.order][1]

    @property
    def holdoff_samples(self) -> int:
        """Noise-gate hold-off, in samples."""
        return int(self.sample_rate * self.holdoff_seconds)


# Step-size note (from the old README, still true for plain LMS):
# the LMS update is only stable for mu < 0.02 with this signal scaling.
# The NLMS mode used by default normalises the step by the input power,
# so the same mu behaves more gently there, but keep mu small anyway.
# The GUI in v12 offered mu in {0.004, 0.02, 0.04} with 0.02 as default.

PRESETS = {
    # v12 (default): dynamic-threshold DTD + NLMS, mu 0.02, hold-off fs/1.6.
    "v12": {},
    # v11: fixed-threshold envelope DTD + plain LMS, mu 0.01, hold-off
    # fs/3.2, error output attenuated by 1/16.
    "v11": {
        "dtd_mode": "fixed",
        "use_nlms": False,
        "mu": 0.01,
        "holdoff_seconds": 1.0 / 3.2,
        "err_gain": 1.0 / 16.0,
        "calibration_reference": 2330,
        "debug_frame_start": 15,
        "debug_frame_end": 130,
    },
    # v9.0: Geigel DTD + plain LMS, mu 0.02, hold-off fs/3.2, no mic DC
    # removal, older shift table.  (v9's stereo single-stream output is
    # not reproduced; see README "What changed".)
    "v9": {
        "dtd_mode": "geigel",
        "use_nlms": False,
        "mu": 0.02,
        "holdoff_seconds": 1.0 / 3.2,
        "mic_dc_offset": 0,
        "calibration_reference": 2235,
        "shift_table": SHIFT_TABLE_V9,
        "debug_frame_start": 30,
        "debug_frame_end": 150,
    },
}


def apply_preset(config: AECConfig, preset: str) -> AECConfig:
    """Return a copy of ``config`` with a version preset applied."""
    if preset not in PRESETS:
        raise ValueError(f"unknown preset {preset!r}; choose from {sorted(PRESETS)}")
    values = {**config.__dict__, **PRESETS[preset]}
    return AECConfig(**values)


# ---------------------------------------------------------------------------
# Far-end delay line (ring buffer)
# ---------------------------------------------------------------------------

class FarEndRingBuffer:
    """Circular buffer holding the last ``RING_FRAMES`` far-end frames.

    This replaces the old ``np.concatenate((buf[CHUNK:], frame))`` shift
    register: pushing a frame only overwrites ``frame`` samples instead of
    copying the whole buffer, and no temporary arrays are allocated in the
    audio callback.  Logical index 0 is the oldest sample in the buffer.
    """

    def __init__(self, frame: int, frames: int = RING_FRAMES) -> None:
        self.capacity = frame * frames
        self.frame = frame
        self.buf = np.zeros(self.capacity, dtype=np.int16)
        self.head = 0  # Physical index where the next sample will be written.

    def push(self, frame_data: np.ndarray) -> None:
        """Append one frame of int16 samples, overwriting the oldest ones."""
        n = len(frame_data)
        if n > self.capacity:
            frame_data = frame_data[-self.capacity:]
            n = self.capacity
        end = self.head + n
        if end <= self.capacity:
            self.buf[self.head:end] = frame_data
        else:
            first = self.capacity - self.head
            self.buf[self.head:] = frame_data[:first]
            self.buf[: n - first] = frame_data[first:]
        self.head = (self.head + n) % self.capacity

    def window(self, start: int, end: int, out: np.ndarray) -> np.ndarray:
        """Copy logical ``buf[start:end]`` into the preallocated ``out``.

        Returns ``out`` (length ``end - start``).  Logical index 0 is the
        oldest sample, so a window taken right after a push is the same
        window the old concatenate-based code produced.
        """
        length = end - start
        phys = (self.head + start) % self.capacity
        if phys + length <= self.capacity:
            out[:] = self.buf[phys:phys + length]
        else:
            first = self.capacity - phys
            out[:first] = self.buf[phys:]
            out[first:] = self.buf[: length - first]
        return out


# ---------------------------------------------------------------------------
# Double-talk detection
# ---------------------------------------------------------------------------

class DoubleTalkDetector:
    """Decides, per sample, whether the near-end signal is double talk.

    All modes share the same call shape; only the decision rule differs.

    * ``dynamic`` (v12): the envelopes of the mic signal, the far-end
      signal, the error and the filter output are tracked with a
      first-order smoother (0.99 old + 0.01 new).  A dynamic threshold is
      formed from the echo estimate, ``dynT = env_y / (env_x + 0.05) +
      0.35``, clipped to [0.36, 2].  Double talk is declared when the mic
      envelope is large compared with the far-end envelope,
      ``env_d / (env_x + 0.05) > dynT``.
    * ``fixed`` (v11): double talk when ``env_d > thresh * (env_x +
      0.01)`` with fixed ``thresh``.
    * ``geigel`` (v9/v4.1): double talk unless the far-end signal is much
      louder than the mic signal over the first 32 taps,
      ``max|x_n[:32]| > thresh * |d[n]|``.
    * ``none``: never double talk (plain LMS, always adapting).
    """

    def __init__(self, mode: str, threshold: float = 1.125,
                 geigel_threshold: float = 0.5) -> None:
        self.mode = mode
        self.threshold = threshold
        self.geigel_threshold = geigel_threshold
        self.reset()

    def reset(self) -> None:
        """Reset all envelopes to their initial value (v12: 0.001)."""
        self.env_d = 0.001
        self.env_x = 0.001
        self.env_e = 0.001
        self.env_y = 0.001

    def update(self, d_n: float, x_n: np.ndarray, e_n: float,
               y_n: float) -> bool:
        """Update the envelopes and return True if this is double talk."""
        if self.mode == "geigel":
            far_end_abs_max = np.max(np.abs(x_n[:32]))
            return not far_end_abs_max > self.geigel_threshold * abs(d_n)
        if self.mode == "none":
            return False

        # Envelope tracking (identical in "dynamic" and "fixed").
        # x_n[0] is the newest far-end sample in the tap window.
        self.env_d = 0.99 * self.env_d + 0.01 * abs(d_n)
        self.env_x = 0.99 * self.env_x + 0.01 * abs(x_n[0])
        self.env_e = 0.99 * self.env_e + 0.01 * abs(e_n)
        self.env_y = 0.99 * self.env_y + 0.01 * abs(y_n)

        if self.mode == "fixed":
            return self.env_d > self.threshold * (self.env_x + 0.01)

        # Dynamic threshold (v12).
        dyn_threshold = self.env_y / (self.env_x + 0.05) + 0.35
        dyn_threshold = min(max(dyn_threshold, 0.36), 2.0)
        return self.env_d / (self.env_x + 0.05) > dyn_threshold


class NoiseGate:
    """Hold-off timer that freezes adaptation after double talk.

    This is the "1-state noise gate" of v9.0/v11/v12: a single counter.
    When double talk is detected the counter is reset to 0 and adaptation
    stays frozen until it has counted past ``holdoff_samples``.  The
    counter starts above the limit, so the gate is open at start-up.

    (An earlier two-state design left behind ``GATE_state`` /
    ``state1_CNT`` variables in the old code; they were initialised but
    never read anywhere, so they are not reproduced here.)
    """

    def __init__(self, holdoff_samples: int) -> None:
        self.limit = holdoff_samples
        self.counter = holdoff_samples + 1  # Gate open at start-up.

    def reset(self) -> None:
        """Re-open the gate (same state as at start-up)."""
        self.counter = self.limit + 1

    def allow(self, double_talk: bool) -> bool:
        """Return True if the filter may adapt on this sample."""
        if self.counter > self.limit:
            if double_talk:
                self.counter = 0
                return False
            return True
        self.counter += 1
        return False


# ---------------------------------------------------------------------------
# Adaptive filter
# ---------------------------------------------------------------------------

class AdaptiveFilter:
    """LMS/NLMS adaptive FIR filter for acoustic echo cancellation.

    One frame at a time: given the far-end window ``x`` (length
    ``frame + order - 1``) and the near-end frame ``d`` (length ``frame``),
    the filter estimates the echo ``y[n] = h . x[n:n+order][::-1]`` and
    returns the error ``e[n] = d[n] - y[n]``.  The coefficients ``h`` are
    updated sample by sample unless the double-talk detector (plus the
    noise-gate hold-off) freezes adaptation.

    Update equations (exactly as in v12 for the NLMS path, v11/v9 for LMS):

    * LMS:  ``h += 2 * mu * e_n * x_n``
    * NLMS: ``h += 2 * mu / (0.0001 + x_n . x_n) * e_n * x_n``

    ``self.dtd`` holds the per-sample double-talk flag for the last frame
    (0 = adapting, 32767 = frozen), which is what the live plot shows.
    """

    def __init__(self, config: AECConfig) -> None:
        self.config = config
        self.order = config.order
        self.frame = config.frame
        self.mu = config.mu
        self.loop = config.loop
        # 1.0 = AEC on, 0.0 = passthrough (v4.1 ON/OFF switch).
        self.aec_on = 1.0 if config.aec_on else 0.0
        self.use_nlms = config.use_nlms
        self.h = np.zeros(self.order, dtype=np.float64)
        self.detector = DoubleTalkDetector(
            config.dtd_mode, config.dtd_threshold, config.geigel_threshold)
        # The Geigel DTD has no hold-off timer in v9/v4.1; the envelope
        # DTDs do (the "1-state noise gate").
        self.gated = config.dtd_mode in ("dynamic", "fixed")
        self.gate = NoiseGate(config.holdoff_samples)
        # Preallocated per-frame scratch: no allocation inside update().
        self._err = np.zeros(self.frame, dtype=np.float64)
        self.dtd = np.zeros(self.frame, dtype=np.int16)

    def reset(self) -> None:
        """Zero the coefficients and reset the detector and the gate."""
        self.h[:] = 0.0
        self.detector.reset()
        self.gate.reset()

    def update(self, x: np.ndarray, d: np.ndarray) -> np.ndarray:
        """Process one frame; return the error signal (float, len <= frame).

        ``x`` is the far-end window (float, normalised to [-1, 1)), ``d``
        is the near-end frame (same scaling).  The returned array is the
        preallocated error buffer sliced to the processed length.
        """
        tap = self.order
        length = min(len(x) - tap + 1, len(d))
        err = self._err
        dtd = self.dtd
        h = self.h
        for _ in range(self.loop):
            for n in range(length):
                # Tap vector, newest sample first.
                x_n = x[n:n + tap][::-1]
                y_n = self.aec_on * float(np.dot(h, x_n))
                e_n = d[n] - y_n
                double_talk = self.detector.update(d[n], x_n, e_n, y_n)
                if self.gated:
                    adapt = self.gate.allow(double_talk)
                else:
                    adapt = not double_talk
                if adapt:
                    if self.use_nlms:
                        step = self.mu / (0.0001 + float(np.dot(x_n, x_n)))
                    else:
                        step = self.mu
                    # Multiplied by aec_on: with AEC off nothing adapts.
                    h += self.aec_on * 2.0 * step * e_n * x_n
                    dtd[n] = 0
                else:
                    dtd[n] = INT16_MAX
                err[n] = e_n
        return err[:length]


# ---------------------------------------------------------------------------
# Offset calibration
# ---------------------------------------------------------------------------

def estimate_delay(nearend_all: np.ndarray,
                   calibration_reference: int = CALIBRATION_REFERENCE) -> int | None:
    """Estimate the far-end -> mic delay from the recorded signal.

    Zero-crossing method from v12: scan the start of the recording for the
    point where the zero-crossing rate suddenly jumps (the far-end signal
    arriving at the microphone).  Returns the delay in samples, or None
    if no onset is found.
    """
    for n in range(2300, 2700, 2):
        seg1 = nearend_all[n:n + 160]
        seg2 = nearend_all[n + 161:n + 320]
        zc1 = np.count_nonzero(np.diff(seg1 > 0))
        zc2 = np.count_nonzero(np.diff(seg2 > 0))
        if zc1 < 0.5 * zc2:
            return n - 42
    return None


def shifts_from_delay(delay_sample: int, order: int,
                      calibration_reference: int = CALIBRATION_REFERENCE,
                      shift_table: dict | None = None) -> tuple[int, int]:
    """Shift-table entry for ``order`` corrected by a measured delay.

    ``shift_sample = calibration_reference - delay_sample``; every table
    entry is moved by that amount (v12).
    """
    table = shift_table if shift_table is not None else SHIFT_TABLE
    shift_sample = calibration_reference - delay_sample
    start, end = table[order]
    return start + shift_sample, end + shift_sample


# ---------------------------------------------------------------------------
# Audio devices
# ---------------------------------------------------------------------------

def list_audio_devices() -> None:
    """Print the PyAudio input/output devices (as the old code did at start-up)."""
    if pyaudio is None:
        print("PyAudio is not installed; cannot list audio devices.")
        return
    pa = pyaudio.PyAudio()
    try:
        info = pa.get_host_api_info_by_index(0)
        for i in range(info.get("deviceCount", 0)):
            dev = pa.get_device_info_by_host_api_device_index(0, i)
            if dev.get("maxInputChannels", 0) > 0:
                print(f"Input Device id {i} - {dev.get('name')}")
            if dev.get("maxOutputChannels", 0) > 0:
                print(f"Output Device id {i} - {dev.get('name')}")
    finally:
        pa.terminate()


# ---------------------------------------------------------------------------
# Live plot
# ---------------------------------------------------------------------------

class LivePlot:
    """Matplotlib live plot: filter coefficients, near-end, error, DTD.

    Subplot (2,1,1) shows the adaptive filter coefficients ``h``; subplot
    (2,1,2) accumulates the near-end signal (black), the error signal
    (red dash-dot) and the double-talk state (green dashed) over
    ``plot_range`` frames, then wraps around (v12 behaviour).
    """

    def __init__(self, config: AECConfig) -> None:
        if plt is None:
            raise RuntimeError("matplotlib is required for the live plot")
        self.config = config
        frame = config.frame
        self.plot_range = config.plot_range
        total = self.plot_range * frame
        self.near_acc = np.zeros(total, dtype=np.int16)
        self.err_acc = np.zeros(total, dtype=np.int16)
        self.dtd_acc = np.zeros(total, dtype=np.int16)
        self.h_plot = np.zeros(160, dtype=np.float64)
        self.x_acc = np.linspace(0, total, num=total, dtype=int)
        self.plot_count = 0

        try:  # Style name changed across matplotlib versions.
            plt.style.use("seaborn-white")
        except OSError:
            pass
        self.fig = plt.figure(figsize=(10.3, 5.5))
        self.ax = self.fig.add_subplot(211)
        self.line_h, = self.ax.plot(
            self.x_acc[:160], self.h_plot, "k",
            label="Coefficients of adaptive filter")
        plt.xlim(-2, 161)
        plt.ylim(-0.12, 0.12)
        plt.yticks(np.arange(-0.08, 0.09, 0.04))
        self.ax.legend(loc="upper left")

        self.ax2 = self.fig.add_subplot(212)
        self.line_near, = self.ax2.plot(
            self.x_acc, self.near_acc, "k", label="near_end")
        self.line_err, = self.ax2.plot(
            self.x_acc, self.err_acc, "r-.", label="err")
        self.line_dtd, = self.ax2.plot(
            self.x_acc, self.dtd_acc, "g--", label="DTD")
        plt.xlim(-2, total + 2)
        plt.ylim(-33500, 33500)
        plt.yticks(np.arange(-32768, 32769, 16384))
        self.ax2.legend(loc="upper left")
        plt.tight_layout()
        plt.ion()
        plt.show()

    def update(self, near_frame: np.ndarray, err_frame: np.ndarray,
               dtd_frame: np.ndarray, h: np.ndarray) -> None:
        """Feed one frame of signals into the accumulated plot."""
        frame = self.config.frame
        self.h_plot[:len(h)] = h
        self.line_h.set_ydata(self.h_plot)
        if self.plot_count > self.plot_range - 1:
            self.plot_count = 0
            self.near_acc[:] = 0
            self.err_acc[:] = 0
            self.dtd_acc[:] = 0
        start = self.plot_count * frame
        stop = start + frame
        self.near_acc[start:stop] = near_frame
        self.err_acc[start:stop] = err_frame
        self.dtd_acc[start:stop] = dtd_frame
        self.line_near.set_ydata(self.near_acc)
        self.line_err.set_ydata(self.err_acc)
        self.line_dtd.set_ydata(self.dtd_acc)
        self.plot_count += 1
        self.fig.canvas.draw()
        self.fig.canvas.flush_events()


# ---------------------------------------------------------------------------
# Live demo (PyAudio)
# ---------------------------------------------------------------------------

class AECDemo:
    """Runs the real-time demo: three PyAudio streams + live plot.

    Streams (v12 layout):

    * record stream: microphone, mono int16, ``record_callback``.
    * play stream: far-end wav file, mono, ``play_farend_callback``.
    * output stream: near-end or echo-cancelled output on a second
      device (e.g. headphones), ``play_output_callback``.

    The far-end ring buffer is advanced in the output callback, after the
    filter input window has been sliced out of it (same order as v12).
    """

    def __init__(self, config: AECConfig) -> None:
        if pyaudio is None:
            raise RuntimeError(
                "PyAudio is required for the live demo "
                "(pip install pyaudio). The DSP core can still be imported "
                "and tested without it.")
        self.config = config
        self.frame = config.frame
        self.filter = AdaptiveFilter(config)
        self.ring = FarEndRingBuffer(config.frame)
        self._window = np.zeros(config.frame + config.order - 1,
                                dtype=np.int16)
        self._far_frame = np.zeros(config.frame, dtype=np.int16)
        self._near_frame = np.zeros(config.frame, dtype=np.int16)
        self._err_frame = np.zeros(config.frame, dtype=np.int16)
        # Two-frame near-end delay line: the plotted near-end frame is one
        # frame behind the error output, matching v12's near_buff_outside.
        self._near_delay = np.zeros(2 * config.frame, dtype=np.int16)

        self.frame_count = 0
        self.shift_start = config.shift_start
        self.shift_end = config.shift_end
        self.plot = LivePlot(config) if config.plot else None

        # Debug recording (v12 recorded frames 12..170).
        self._near_parts: list[np.ndarray] = []
        self._far_parts: list[np.ndarray] = []
        self._err_parts: list[np.ndarray] = []
        self._near_all_parts: list[np.ndarray] = []

        self._pa_rec = pyaudio.PyAudio()
        self._pa_far = pyaudio.PyAudio()
        self._pa_out = pyaudio.PyAudio()
        self._wf_far: wave.Wave_read | None = None
        self._record_stream = None
        self._play_stream = None
        self._out_stream = None
        self._offline_frames = 0
        self._stopped = False

    # -- PyAudio callbacks -------------------------------------------------

    def record_callback(self, in_data, frame_count, time_info, status):
        # The original setup's microphone had a DC offset of ~255 counts.
        near = np.frombuffer(in_data, dtype=np.int16) - self.config.mic_dc_offset
        self._near_frame = near
        self._near_all_parts.append(np.array(near, dtype=np.int16))

        if self.frame_count == CALIBRATION_FRAME:
            near_all = np.concatenate(self._near_all_parts)
            delay = estimate_delay(near_all, self.config.calibration_reference)
            if delay is not None:
                self.shift_start, self.shift_end = shifts_from_delay(
                    delay, self.config.order,
                    self.config.calibration_reference,
                    self.config.shift_table)
                print(f"measured delay: {delay} samples; "
                      f"far-end window now [{self.shift_start}:{self.shift_end}]")
            else:
                print("delay calibration found no onset; "
                      "keeping default far-end window")
        if self.frame_count == RESET_FRAME:
            # Reset the adaptive filter once the streams are settled (v12).
            self.filter.reset()
        self.frame_count += 1
        return in_data, pyaudio.paContinue

    def play_farend_callback(self, in_data, frame_count, time_info, status):
        data = self._wf_far.readframes(frame_count)
        self._far_frame = np.frombuffer(data, dtype=np.int16)
        return data, pyaudio.paContinue

    def play_output_callback(self, in_data, frame_count, time_info, status):
        try:
            # Slice the aligned far-end window out of the ring buffer.
            window = self.ring.window(self.shift_start, self.shift_end,
                                      self._window)
            pre_far = window[self.config.order - 1:]

            if self.config.debug_frame_start <= self.frame_count \
                    < self.config.debug_frame_end:
                self._near_parts.append(np.array(self._near_frame, dtype=np.int16))
                self._far_parts.append(np.array(pre_far, dtype=np.int16))
                self._err_parts.append(np.array(self._err_frame, dtype=np.int16))

            # Echo cancellation.  Signals are normalised to [-1, 1) exactly
            # as in v12 (division by 32768).
            err = self.filter.update(window / INT16_SCALE,
                                     self._near_frame / INT16_SCALE)
            self._err_frame = np.int16(err * INT16_MAX * self.config.err_gain)

            if self.config.out_choice == "near_end":
                data = self._near_frame
            else:
                data = self._err_frame
            out_bytes = data.astype(np.int16).tobytes()

            # Advance the delay line with the newest far-end frame.
            self.ring.push(self._far_frame)
        except Exception as exc:  # Never let a callback exception kill audio.
            print(f"output callback error: {exc}", file=sys.stderr)
            out_bytes = np.zeros(self.frame, dtype=np.int16).tobytes()
        return out_bytes, pyaudio.paContinue

    # -- Lifecycle ---------------------------------------------------------

    def start(self) -> None:
        """Open the wav file and start the three streams."""
        self._wf_far = wave.open(self.config.far_end, "rb")
        sample_rate = self._wf_far.getframerate()
        if sample_rate != self.config.sample_rate:
            print(f"note: wav file is {sample_rate} Hz; "
                  f"using that instead of {self.config.sample_rate} Hz")
            self.config.sample_rate = sample_rate
        channels = self._wf_far.getnchannels()
        if channels != 1:
            print(f"warning: far-end wav has {channels} channels; "
                  "only the first channel is used")
        total_frames = self._wf_far.getnframes()
        self._offline_frames = int(total_frames / self.frame)

        self.filter.reset()
        self._record_stream = self._pa_rec.open(
            format=pyaudio.paInt16, channels=1, rate=sample_rate,
            input=True, input_device_index=self.config.in_device,
            frames_per_buffer=self.frame,
            stream_callback=self.record_callback)
        self._play_stream = self._pa_far.open(
            format=self._pa_far.get_format_from_width(
                self._wf_far.getsampwidth()),
            channels=1, rate=sample_rate, output=True,
            output_device_index=self.config.far_out_device,
            stream_callback=self.play_farend_callback)
        self._out_stream = self._pa_out.open(
            format=pyaudio.paInt16, channels=1, rate=sample_rate,
            output=True, output_device_index=self.config.out_device,
            stream_callback=self.play_output_callback)
        self._record_stream.start_stream()
        self._play_stream.start_stream()
        self._out_stream.start_stream()
        print(f"far-end file: {self.config.far_end} "
              f"({sample_rate} Hz, {self._offline_frames} frames)")
        print("running - press Ctrl+C to stop")

    def stop(self) -> None:
        """Stop and close all streams and save the debug wavs."""
        if self._stopped:
            return
        self._stopped = True
        for stream in (self._record_stream, self._play_stream,
                       self._out_stream):
            if stream is not None:
                try:
                    stream.stop_stream()
                    stream.close()
                except Exception:
                    pass
        for pa in (self._pa_rec, self._pa_far, self._pa_out):
            try:
                pa.terminate()
            except Exception:
                pass
        if self._wf_far is not None:
            self._wf_far.close()
        if self.config.save_debug_wavs:
            self._save_debug_wavs()

    def _save_debug_wavs(self) -> None:
        """Write the recorded near/far/err segments (v12 did this on exit).

        Uses only the standard-library ``wave`` module (no scipy needed).
        """
        prefix = self.config.debug_prefix
        rate = self.config.sample_rate
        for name, parts in (("far", self._far_parts),
                            ("near", self._near_parts),
                            ("err", self._err_parts)):
            if not parts:
                continue
            data = np.concatenate(parts).astype(np.int16)
            with wave.open(f"{prefix}_{name}.wav", "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(rate)
                wf.writeframes(data.tobytes())
        print(f"debug wavs written with prefix {prefix!r}")

    def run(self) -> None:
        """Main loop: refresh the live plot until the far-end file ends."""
        self.start()
        try:
            while True:
                if self.frame_count > self._offline_frames + 2:
                    break
                if self.plot is not None:
                    # Plot the previous near-end frame (one frame delay,
                    # as in v12) against the current error and DTD state.
                    near_plot = self._near_delay[:self.frame]
                    self.plot.update(near_plot, self._err_frame,
                                     self.filter.dtd, self.filter.h)
                    self._near_delay = np.concatenate(
                        (self._near_delay[self.frame:], self._near_frame))
                time.sleep(0.02)
        except KeyboardInterrupt:
            print("stopped by user")
        finally:
            self.stop()


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args(argv: list[str] | None = None) -> AECConfig:
    """Parse the command line into an AECConfig.

    The ``--preset`` supplies the version-specific defaults (v12 unless
    given); every flag the user passes explicitly overrides the preset.
    This is implemented with ``default=argparse.SUPPRESS`` so that only
    flags actually given on the command line reach the config.
    """
    parser = argparse.ArgumentParser(
        description="Real-time acoustic echo canceller demo "
                    "(unified version of realtime_AEC_v0..v12).")
    parser.add_argument("--far-end", default=argparse.SUPPRESS,
                        help="far-end wav file to play "
                             "(default: 8k/SP01_8k.wav)")
    parser.add_argument("--order", type=int, default=argparse.SUPPRESS,
                        choices=[100, 128, 160],
                        help="adaptive filter taps (default: 160)")
    parser.add_argument("--mu", type=float, default=argparse.SUPPRESS,
                        help="step size; keep below 0.02 for LMS stability "
                             "(default: 0.02)")
    parser.add_argument("--dtd-mode", default=argparse.SUPPRESS,
                        choices=["dynamic", "fixed", "geigel", "none"],
                        help="double-talk detector: dynamic (v12), fixed "
                             "(v11), geigel (v9), none (default: dynamic)")
    parser.add_argument("--dtd-threshold", type=float,
                        default=argparse.SUPPRESS,
                        help="envelope DTD threshold (default: 1.125)")
    parser.add_argument("--geigel-threshold", type=float,
                        default=argparse.SUPPRESS,
                        help="Geigel DTD threshold (default: 0.5)")
    parser.add_argument("--no-nlms", action="store_true",
                        default=argparse.SUPPRESS,
                        help="use plain LMS instead of NLMS")
    parser.add_argument("--loop", type=int, default=argparse.SUPPRESS,
                        help="re-run each frame through the filter N times "
                             "(default: 1)")
    parser.add_argument("--aec-off", action="store_true",
                        default=argparse.SUPPRESS,
                        help="disable adaptation and echo subtraction "
                             "(v4.1 ON/OFF switch; passthrough)")
    parser.add_argument("--err-gain", type=float, default=argparse.SUPPRESS,
                        help="error output gain; v11 used 1/16 "
                             "(default: 1.0)")
    parser.add_argument("--mic-dc-offset", type=int,
                        default=argparse.SUPPRESS,
                        help="DC offset subtracted from mic samples "
                             "(default: 255; 0 disables)")
    parser.add_argument("--preset", default="v12",
                        choices=["v12", "v11", "v9"],
                        help="version preset; explicit flags override it "
                             "(default: v12)")
    parser.add_argument("--in-device", type=int, default=argparse.SUPPRESS,
                        help="PyAudio input (mic) device index")
    parser.add_argument("--far-out-device", type=int,
                        default=argparse.SUPPRESS,
                        help="PyAudio device index for the far-end speaker")
    parser.add_argument("--out-device", type=int, default=argparse.SUPPRESS,
                        help="PyAudio device index for near/err output")
    parser.add_argument("--out-choice", default=argparse.SUPPRESS,
                        choices=["near_end", "err_out"],
                        help="what the output stream plays "
                             "(default: near_end)")
    parser.add_argument("--list-devices", action="store_true",
                        help="list PyAudio devices and exit")
    parser.add_argument("--no-plot", action="store_true",
                        default=argparse.SUPPRESS,
                        help="disable the live matplotlib plot")
    parser.add_argument("--plot-range", type=int, default=argparse.SUPPRESS,
                        help="accumulated plot length in frames "
                             "(default: 54)")
    parser.add_argument("--no-debug-wavs", action="store_true",
                        default=argparse.SUPPRESS,
                        help="do not write debug wav files on exit")
    parser.add_argument("--debug-prefix", default=argparse.SUPPRESS,
                        help="filename prefix for debug wavs "
                             "(default: aec_debug)")
    args = parser.parse_args(argv)

    if args.list_devices:
        list_audio_devices()
        sys.exit(0)

    config = apply_preset(AECConfig(), args.preset)
    overrides = vars(args)
    overrides.pop("preset", None)
    overrides.pop("list_devices", None)
    # Inverted boolean flags map onto config fields of the opposite name.
    if overrides.pop("no_nlms", False):
        overrides["use_nlms"] = False
    if overrides.pop("aec_off", False):
        overrides["aec_on"] = False
    if overrides.pop("no_plot", False):
        overrides["plot"] = False
    if overrides.pop("no_debug_wavs", False):
        overrides["save_debug_wavs"] = False
    return AECConfig(**{**config.__dict__, **overrides})


def main(argv: list[str] | None = None) -> None:
    """Entry point: list devices at start-up, then run the demo."""
    config = parse_args(argv)
    list_audio_devices()
    demo = AECDemo(config)
    demo.run()


if __name__ == "__main__":
    main()
