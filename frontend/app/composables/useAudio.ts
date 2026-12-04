import type { AttackKind, VfxKind } from '~/utils/attacks'

let sharedCtx: AudioContext | null = null
let masterGain: GainNode | null = null
let compressor: DynamicsCompressorNode | null = null
let noiseBuffer: AudioBuffer | null = null

function getNoiseBuffer(ctx: AudioContext): AudioBuffer {
  if (noiseBuffer && noiseBuffer.sampleRate === ctx.sampleRate) return noiseBuffer
  const length = Math.floor(ctx.sampleRate * 0.6)
  const buf = ctx.createBuffer(1, length, ctx.sampleRate)
  const ch = buf.getChannelData(0)
  for (let i = 0; i < length; i += 1) {
    ch[i] = Math.random() * 2 - 1
  }
  noiseBuffer = buf
  return buf
}

export function useAudio() {
  const audioStore = useAudioStore()

  function ensureContext(): { ctx: AudioContext; out: AudioNode } | null {
    if (!import.meta.client) return null
    const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext
    if (!AudioCtx) return null

    if (!sharedCtx) {
      sharedCtx = new AudioCtx()
      compressor = sharedCtx.createDynamicsCompressor()
      compressor.threshold.setValueAtTime(-14, sharedCtx.currentTime)
      compressor.knee.setValueAtTime(18, sharedCtx.currentTime)
      compressor.ratio.setValueAtTime(6, sharedCtx.currentTime)
      compressor.attack.setValueAtTime(0.004, sharedCtx.currentTime)
      compressor.release.setValueAtTime(0.16, sharedCtx.currentTime)

      masterGain = sharedCtx.createGain()
      masterGain.gain.setValueAtTime(audioStore.effectiveVolume, sharedCtx.currentTime)

      compressor.connect(masterGain)
      masterGain.connect(sharedCtx.destination)
    }

    if (sharedCtx.state === 'suspended') {
      void sharedCtx.resume()
    }

    if (masterGain) {
      masterGain.gain.setTargetAtTime(audioStore.effectiveVolume, sharedCtx.currentTime, 0.015)
    }

    if (audioStore.effectiveVolume <= 0.001) return null
    return { ctx: sharedCtx, out: compressor! }
  }

  function playTone(
    type: OscillatorType,
    freqStart: number,
    freqEnd: number,
    duration: number,
    gainPeak = 0.2,
    delay = 0,
  ) {
    const graph = ensureContext()
    if (!graph) return
    const { ctx, out } = graph
    const t0 = ctx.currentTime + delay

    const osc = ctx.createOscillator()
    const g = ctx.createGain()
    osc.type = type
    osc.frequency.setValueAtTime(Math.max(24, freqStart), t0)
    osc.frequency.exponentialRampToValueAtTime(Math.max(24, freqEnd), t0 + duration)

    g.gain.setValueAtTime(0.0001, t0)
    g.gain.linearRampToValueAtTime(gainPeak, t0 + Math.min(0.02, duration * 0.25))
    g.gain.exponentialRampToValueAtTime(0.0001, t0 + duration)

    osc.connect(g)
    g.connect(out)
    osc.start(t0)
    osc.stop(t0 + duration + 0.02)
  }

  function playNoise(
    filterType: BiquadFilterType,
    freqStart: number,
    freqEnd: number,
    duration: number,
    gainPeak = 0.16,
    delay = 0,
    q = 2.0,
  ) {
    const graph = ensureContext()
    if (!graph) return
    const { ctx, out } = graph
    const t0 = ctx.currentTime + delay

    const src = ctx.createBufferSource()
    src.buffer = getNoiseBuffer(ctx)

    const filter = ctx.createBiquadFilter()
    filter.type = filterType
    filter.Q.setValueAtTime(q, t0)
    filter.frequency.setValueAtTime(Math.max(40, freqStart), t0)
    filter.frequency.exponentialRampToValueAtTime(Math.max(40, freqEnd), t0 + duration)

    const g = ctx.createGain()
    g.gain.setValueAtTime(0.0001, t0)
    g.gain.linearRampToValueAtTime(gainPeak, t0 + 0.015)
    g.gain.exponentialRampToValueAtTime(0.0001, t0 + duration)

    src.connect(filter)
    filter.connect(g)
    g.connect(out)
    src.start(t0)
    src.stop(t0 + duration + 0.02)
  }

  function playCast() {
    playTone('triangle', 392, 587, 0.12, 0.14)
    playTone('sine', 587, 784, 0.14, 0.1, 0.05)
    playNoise('bandpass', 900, 1800, 0.14, 0.06, 0, 3)
  }

  function playPlayerFinisher(kind: AttackKind, closeness = 55) {
    const boost = 0.8 + (Math.max(0, Math.min(100, closeness)) / 100) * 0.45
    switch (kind) {
      case 'fireball':
        playNoise('lowpass', 1400, 240, 0.34, 0.24 * boost, 0, 1.5)
        playTone('sawtooth', 190 * boost, 72, 0.28, 0.2 * boost)
        playTone('triangle', 440, 660 * boost, 0.16, 0.12, 0.04)
        break
      case 'arrow':
        playTone('triangle', 920 * boost, 420, 0.12, 0.18 * boost)
        playNoise('highpass', 2200, 900, 0.15, 0.14 * boost, 0.02, 2.5)
        playTone('sine', 1320 * boost, 880, 0.09, 0.14, 0.12)
        break
      case 'sword':
        playNoise('bandpass', 2800, 600, 0.18, 0.22 * boost, 0, 4)
        playTone('square', 680 * boost, 220, 0.16, 0.16 * boost)
        playTone('triangle', 1046, 523, 0.12, 0.14, 0.05)
        break
      case 'catapult':
        playTone('triangle', 150, 48, 0.34, 0.28 * boost)
        playNoise('lowpass', 800, 120, 0.32, 0.24 * boost, 0.06, 1.2)
        break
      case 'lightning':
        playNoise('highpass', 1600, 4200, 0.22, 0.24 * boost, 0, 1.8)
        playTone('sawtooth', 1200 * boost, 180, 0.22, 0.2 * boost)
        playTone('square', 880 * boost, 260, 0.15, 0.14, 0.05)
        break
      default:
        // arcane_lance & fallback
        playTone('sine', 523 * boost, 1046 * boost, 0.24, 0.18 * boost)
        playTone('triangle', 784, 1568 * boost, 0.24, 0.12 * boost, 0.03)
        playNoise('bandpass', 1400, 2600, 0.22, 0.1, 0, 3)
        break
    }
  }

  function playBossAttack(vfx: VfxKind, closeness = 35) {
    const intensity = 0.85 + (Math.max(0, Math.min(100, closeness)) / 100) * 0.35
    switch (vfx) {
      case 'bone_throw':
        playTone('square', 460, 240, 0.08, 0.14 * intensity)
        playTone('triangle', 340, 180, 0.1, 0.16 * intensity, 0.08)
        playNoise('bandpass', 1400, 700, 0.12, 0.12, 0.14, 4)
        break
      case 'cursed_hex':
        playTone('sawtooth', 310, 195, 0.28, 0.15 * intensity)
        playTone('sawtooth', 322, 184, 0.28, 0.13 * intensity, 0.02)
        break
      case 'runic_slam':
        playTone('triangle', 140, 42, 0.36, 0.28 * intensity)
        playTone('sine', 520, 480, 0.28, 0.12, 0.04)
        playNoise('lowpass', 900, 140, 0.28, 0.22 * intensity)
        break
      case 'frost_shard':
        playTone('sine', 1480, 960, 0.16, 0.16 * intensity)
        playTone('triangle', 1975, 1180, 0.14, 0.12 * intensity, 0.04)
        break
      case 'venom_dart':
        playNoise('bandpass', 3000, 1200, 0.18, 0.16 * intensity, 0, 5)
        playTone('sawtooth', 620, 320, 0.12, 0.11 * intensity)
        break
      default:
        // hellfire_wave
        playNoise('lowpass', 1200, 180, 0.34, 0.24 * intensity)
        playTone('sawtooth', 165, 55, 0.32, 0.2 * intensity)
        break
    }
  }

  function playCrystalCrack() {
    playTone('sine', 1760, 980, 0.09, 0.12)
    playNoise('highpass', 3200, 1400, 0.06, 0.08)
  }

  function playHintReveal() {
    const notes = [523.25, 659.25, 783.99, 1046.5]
    notes.forEach((n, idx) => {
      playTone('sine', n, n * 1.01, 0.24, 0.14, idx * 0.065)
    })
  }

  function playConsumable() {
    const notes = [440, 554.37, 659.25, 880]
    notes.forEach((n, idx) => {
      playTone('triangle', n, n * 1.04, 0.16, 0.14, idx * 0.045)
    })
    playNoise('highpass', 2400, 4800, 0.18, 0.07, 0.05)
  }

  function playCoin() {
    playTone('square', 987.77, 987.77, 0.08, 0.12)
    playTone('square', 1318.51, 1318.51, 0.22, 0.13, 0.07)
  }

  function playEquip() {
    playTone('triangle', 320, 180, 0.08, 0.18)
    playTone('square', 880, 660, 0.12, 0.11, 0.03)
    playNoise('bandpass', 2600, 1200, 0.1, 0.12, 0.02, 4)
  }

  function playVictory() {
    const fanfare = [
      { f: 523.25, d: 0.14, t: 0 },
      { f: 659.25, d: 0.14, t: 0.11 },
      { f: 783.99, d: 0.14, t: 0.22 },
      { f: 1046.5, d: 0.22, t: 0.34 },
      { f: 783.99, d: 0.12, t: 0.52 },
      { f: 1046.5, d: 0.42, t: 0.64 },
    ]
    for (const n of fanfare) {
      playTone('square', n.f, n.f, n.d, 0.12, n.t)
      playTone('triangle', n.f * 0.5, n.f * 0.5, n.d, 0.14, n.t)
    }
  }

  function playDefeat() {
    const notes = [
      { f: 311.13, d: 0.22, t: 0 },
      { f: 293.66, d: 0.22, t: 0.18 },
      { f: 261.63, d: 0.24, t: 0.36 },
      { f: 196.0, d: 0.48, t: 0.56 },
    ]
    for (const n of notes) {
      playTone('sawtooth', n.f, n.f * 0.96, n.d, 0.13, n.t)
    }
  }

  return {
    playCast,
    playPlayerFinisher,
    playBossAttack,
    playCrystalCrack,
    playHintReveal,
    playConsumable,
    playCoin,
    playEquip,
    playVictory,
    playDefeat,
  }
}
