import { createVivaTicket, vivaWebSocketUrl } from './api.js'

const SAMPLE_RATE = 16000
export const MAX_VIVA_SECONDS = 300

function floatToPcm16(float32) {
  const buffer = new ArrayBuffer(float32.length * 2)
  const view = new DataView(buffer)
  for (let i = 0; i < float32.length; i++) {
    const sample = Math.max(-1, Math.min(1, float32[i]))
    view.setInt16(i * 2, sample < 0 ? sample * 0x8000 : sample * 0x7fff, true)
  }
  return buffer
}

function pcm16ToFloat(arrayBuffer) {
  const view = new DataView(arrayBuffer)
  const length = arrayBuffer.byteLength / 2
  const out = new Float32Array(length)
  for (let i = 0; i < length; i++) {
    out[i] = view.getInt16(i * 2, true) / 0x8000
  }
  return out
}

export function createVivaSession({ documentId, language, onState, onTranscript, onError, onTick }) {
  let ws = null
  let stream = null
  let audioCtx = null
  let processor = null
  let source = null
  let timer = null
  let closed = false
  let nextPlayTime = 0
  let activeSources = []
  let secondsLeft = MAX_VIVA_SECONDS

  function clearPlayback() {
    activeSources.forEach((node) => {
      try { node.stop() } catch { /* already stopped */ }
    })
    activeSources = []
    if (audioCtx) nextPlayTime = audioCtx.currentTime
  }

  function playPcm(arrayBuffer) {
    if (!audioCtx || arrayBuffer.byteLength < 2) return
    const samples = pcm16ToFloat(arrayBuffer)
    const buffer = audioCtx.createBuffer(1, samples.length, SAMPLE_RATE)
    buffer.copyToChannel(samples, 0)
    const node = audioCtx.createBufferSource()
    node.buffer = buffer
    node.connect(audioCtx.destination)
    const startAt = Math.max(audioCtx.currentTime, nextPlayTime)
    node.start(startAt)
    nextPlayTime = startAt + buffer.duration
    activeSources.push(node)
    node.onended = () => {
      activeSources = activeSources.filter((item) => item !== node)
    }
  }

  function cleanup(finalState = 'idle') {
    if (closed) return
    closed = true
    clearInterval(timer)
    timer = null
    clearPlayback()
    if (processor) {
      processor.disconnect()
      processor.onaudioprocess = null
      processor = null
    }
    if (source) {
      source.disconnect()
      source = null
    }
    if (stream) {
      stream.getTracks().forEach((track) => track.stop())
      stream = null
    }
    if (audioCtx) {
      audioCtx.close().catch(() => {})
      audioCtx = null
    }
    if (ws && ws.readyState < 2) {
      try {
        if (ws.readyState === 1) ws.send('stop')
        ws.close()
      } catch { /* ignore */ }
    }
    ws = null
    onState?.(finalState)
  }

  async function start() {
    onState?.('connecting')
    let ticket
    try {
      const res = await createVivaTicket(documentId)
      ticket = res?.ticket
      if (res?.maxSeconds) {
        secondsLeft = res.maxSeconds
        onTick?.(secondsLeft)
      }
    } catch (error) {
      onError?.(error?.message || 'Could not start Viva practice.')
      cleanup('idle')
      return
    }
    if (closed) return

    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true })
    } catch {
      onError?.('Microphone is not available. Allow access and try again.')
      cleanup('idle')
      return
    }
    if (closed) return

    try {
      const AudioContextCtor = window.AudioContext || window.webkitAudioContext
      audioCtx = new AudioContextCtor({ sampleRate: SAMPLE_RATE })
      source = audioCtx.createMediaStreamSource(stream)
      processor = audioCtx.createScriptProcessor(4096, 1, 1)
      source.connect(processor)
      processor.connect(audioCtx.destination)
      processor.onaudioprocess = (event) => {
        if (ws?.readyState === 1 && !closed) {
          ws.send(floatToPcm16(event.inputBuffer.getChannelData(0)))
        }
      }

      ws = new WebSocket(vivaWebSocketUrl(documentId, language, ticket))
      ws.binaryType = 'arraybuffer'

      ws.onmessage = (event) => {
        if (event.data instanceof ArrayBuffer) {
          playPcm(event.data)
          return
        }
        let payload
        try {
          payload = JSON.parse(event.data)
        } catch {
          return
        }
        if (payload.type === 'ready') {
          secondsLeft = payload.maxSeconds || MAX_VIVA_SECONDS
          onTick?.(secondsLeft)
          onState?.('active')
          timer = setInterval(() => {
            secondsLeft -= 1
            onTick?.(Math.max(0, secondsLeft))
            if (secondsLeft <= 0) cleanup('idle')
          }, 1000)
        } else if (payload.type === 'interrupt') {
          clearPlayback()
        } else if (payload.type === 'transcript') {
          onTranscript?.(payload)
        } else if (payload.type === 'error') {
          onError?.(payload.message || 'Viva session failed.')
          cleanup('idle')
        } else if (payload.type === 'ended') {
          cleanup('idle')
        }
      }

      ws.onerror = () => {
        onError?.('Could not connect to Viva practice.')
        cleanup('idle')
      }

      ws.onclose = () => {
        cleanup('idle')
      }
    } catch {
      onError?.('Could not start Viva practice.')
      cleanup('idle')
    }
  }

  return {
    start,
    stop: () => cleanup('idle'),
  }
}
