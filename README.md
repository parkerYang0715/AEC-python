# Real-time Acoustic Echo Cancellation (AEC) Demo

A real-time echo canceller in Python. It plays a far-end signal out of a
speaker, records the microphone (which hears the far-end signal back as
echo, plus near-end speech), and removes the echo with an adaptive FIR
filter, so the output is (ideally) only the near-end speech.

The demo was developed in 2021 (NTU-era audio DSP work) and verified
working on a laptop + headset setup on 2021/11/05.

## The unified file

**`realtime_aec.py`** is the single entry point. It consolidates all the
versioned demos listed below into one file. The old files were removed
from the tree on 2026-12-10; they remain in git history — but they are
superseded; new work should go into `realtime_aec.py`.

Superseded files:

| File | What it contributed |
| --- | --- |
| `realtime_AEC_v0_backup0909_*.py` | First working real-time loop |
| `realtime_AEC_v1_considerOFFSET.py` | Far-end/mic offset handling |
| `realtime_AEC_v2_consider_TAPS.py` | Filter-order (taps) handling |
| `realtime_AEC_v3.1.py`, `v3.2.py` | Envelope-based DTD |
| `realtime_AEC_v3.2_DTD_basedOn_signalEnv.py` | DTD from signal envelopes |
| `realtime_AEC_v3.3_DTD_basedOn_signalEnv_plot_hLMS.py` | Live `h_LMS` plot |
| `realtime_AEC_v3_plotAccumulation.py` | Accumulated waveform plot |
| `realtime_AEC_v4.0_deviceChoice.py` | Audio device selection |
| `realtime_AEC_v4.1_deviceChoice_plothLMS.py` | Device choice + `h_LMS` plot, AEC ON/OFF switch |
| `8k/realtime_AEC_v7.3_NoiseGate_speakerOUTPUT_validated1026.py` | Noise gate, stereo speaker output |
| `8k/realtime_AEC_v9.0_noiseGate_1state.py` | 1-state noise gate, Geigel DTD |
| `8k/realtime_AEC_v11_noiseGate_far_end_singleCH.py` | Fixed-threshold envelope DTD, mono output |
| `8k/realtime_AEC_X_noiseGate_far_end_singleCH.py` | v11 variant, full-amplitude error output |
| `8k/realtime_AEC_v12.py` | **Latest (2021/11/15): dynamic-threshold DTD + NLMS, DTD plotted** |

The unified file reproduces v12's DSP exactly (same update equation, same
DTD thresholds, same offset math) — verified sample-for-sample by
`test_offline.py`. Older behaviours are available with `--preset v11` /
`--preset v9` or individual flags.

## Requirements

- Python 3.8+
- `numpy`
- `pyaudio` (live demo only)
- `matplotlib` (live plot only)

`scipy` and `PySimpleGUI`, which the old versions needed, are no longer
required: debug wavs are written with the standard-library `wave` module,
and the GUI was replaced by a command-line interface.

```bash
pip install numpy pyaudio matplotlib
```

## How to run

```bash
python realtime_aec.py --far-end 8k/SP01_8k.wav
```

Far-end files shipped in `8k/`: `SP01_8k.wav`, `SP02_8k.wav`,
`SP03_8k.wav`, `bumbleBEE_8k.wav`, `bumbleBEE_8k_short.wav`,
`TakeOn_Me_8k.wav` (all 8 kHz mono). The sample rate is read from the wav
file; the alignment constants below were measured at 8 kHz.

Useful flags:

```bash
python realtime_aec.py --list-devices        # show PyAudio device indices
python realtime_aec.py --far-end 8k/SP03_8k.wav --order 128 --mu 0.004
python realtime_aec.py --preset v11           # v11 behaviour (fixed DTD + LMS)
python realtime_aec.py --out-choice err_out --out-device 6 --in-device 1
python realtime_aec.py --aec-off               # passthrough, no cancellation
```

Three streams are opened: mic input, far-end speaker output, and a second
output (e.g. headphones) that plays either the raw near-end signal or the
echo-cancelled error. The live plot shows the filter coefficients on top,
and the near-end signal, the error signal and the double-talk state below.
Press Ctrl+C to stop; debug recordings are written to
`aec_debug_far.wav`, `aec_debug_near.wav`, `aec_debug_err.wav`.

## Configuration

| Parameter | Default (v12) | Notes |
| --- | --- | --- |
| Frame length | 1024 samples | `CHUNK` in the old code |
| Filter order | 160 taps (100 / 128 / 160) | Buffer size = order − 1 |
| Step size `mu` | 0.02 | Plain LMS is only stable for `mu < 0.02` at this signal scaling; NLMS (default) normalises by input power |
| DTD mode | `dynamic` | v12: threshold from echo estimate, clipped to [0.36, 2]; v11: fixed threshold 1.125; v9: Geigel, threshold 0.5 |
| Noise gate hold-off | `fs/1.6` ≈ 0.625 s at 8 kHz | v11/v9 used `fs/3.2`; freezes adaptation after double talk |
| Far-end offset | ≈ 4005 samples (measured) | See below |
| Mic DC offset | 255 counts subtracted | Hardware quirk of the original mic; `--mic-dc-offset 0` disables |
| AEC loop | 1 | Re-runs each frame through the filter N times |

## How the pieces fit (notes carried over from the old README)

**ON/OFF smoothing.** To switch the AEC on/off smoothly instead of
abruptly, the old code multiplied the update by an `AEC_ONoff` variable
(1 or 0): `h_LMS += AEC_ONoff * 2 * mu * e_n * x_n`. This is preserved
as `--aec-off` (and `AECConfig.aec_on`); with AEC off the filter output
is zero, the error equals the mic signal, and the coefficients do not move.

**Frame and buffer sizes.** Frame length is 1024 samples. The far-end
delay line holds 5 frames, and the filter input window is
`frame + order − 1` samples long (buffer size = order − 1).

**The offset.** The mic signal lags the far-end signal by the acoustic
path plus sound-card latency, measured at **OFFSET ≈ 4005 samples**
(~0.5 s at 8 kHz) on the original setup. The old README's arithmetic for
the 5-buffer scheme was: `4005 + 127 − 1024*4 = 36`, so for order 128
the window was `FarEndPrev5[988:] + FarEndPrev4 + FarEndPrev3[:91]`
(and similarly `1016/91` for order 100, `12/91` for order 80). The
unified file uses the equivalent v12 window into a ring buffer —
order 160: `ring[2628:3811]`, order 128: `ring[2660:3811]`, order 100:
`ring[2688:3811]` — and re-measures the delay at start-up with a
zero-crossing detector (reference sample 2338), shifting the whole table
by the measured amount.

**Known limitation — loud echo deadlocks the v12 DTD.** The dynamic
threshold is `env_y / (env_x + 0.05) + 0.35`, and before the filter has
converged the echo estimate `env_y` is ~0, so the threshold is ~0.35.
If the echo is louder than ~35% of the far-end signal, the detector
treats the echo itself as double talk and adaptation never starts. This
is v12's behaviour, preserved as-is; if the demo fails to converge on a
loud speaker, turn the speaker down or use `--dtd-mode fixed` / `geigel`.

**PyAudio stream setup.** Three streams are opened as in the old code
(see `AECDemo.start`); device indices are printed at start-up and can be
chosen with `--in-device`, `--far-out-device`, `--out-device`.

**References.** LMS filter: <https://github.com/ewan-xu/pyaec>.
Solver discussion notes: `AEC_1108_solverDiscussion.pdf` in this repo.

## What changed in this cleanup

- One file (`realtime_aec.py`) replaces 17 versioned demos; the DSP core
  is split into `AdaptiveFilter`, `DoubleTalkDetector`, `NoiseGate` and
  `FarEndRingBuffer`, all importable without PyAudio or matplotlib.
- The far-end delay line is a ring buffer instead of a per-frame
  `np.concatenate` shift register (same windows, verified in tests).
  Per-frame scratch buffers are preallocated; the audio callback does no
  per-frame allocation.
- The PySimpleGUI window was replaced by an `argparse` CLI
  (`--far-end`, `--order`, `--mu`, `--dtd-mode`, `--preset`, device
  flags, …). All GUI controls map to flags; the live matplotlib plot is
  kept, now decoupled from any GUI toolkit.
- `np.chararray.tobytes` (removed in NumPy 2) replaced by `.tobytes()`;
  the bare `except:` in the output callback is now `except Exception`.
- `GATE_state` / `state1_CNT` were initialised but never read in any 8k
  version; they were dropped (the live gate is the single `state0`
  hold-off counter).
- The v9/v7.3 stereo single-stream output (far-end on CH1, error on CH2
  of one stream) was dropped; v11/v12's two separate mono output devices
  are used instead.
- v11's error-output attenuation (`err[n] = e_n/16`) is now the
  `--err-gain` option (default 1.0); the v11 preset sets it to 1/16.
- The v12 debug-wav filenames (`far_realtimeData1112_case5.wav`, …) are
  now `aec_debug_far.wav` / `_near.wav` / `_err.wav` (see
  `--debug-prefix`).

## Tests

`test_offline.py` runs headless (numpy only) and checks:

- the ring buffer produces exactly the old concatenate-based windows;
- the unified filter reproduces v12's `nlms_env` and v11's
  `lms_noiseGate` sample-for-sample (error, coefficients, DTD flags);
- convergence on a synthetic echo path (ERLE 3.6 dB → 20.7 dB) and that
  the DTD freezes adaptation during a near-end burst and resumes after it.

```bash
python3 test_offline.py
```
