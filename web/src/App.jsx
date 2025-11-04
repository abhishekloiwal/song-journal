import React, { useCallback, useMemo, useRef, useState } from 'react'
import { generatePrompt, generateSongAudioFromPrompt } from './api.js'
import UploadForm from './components/UploadForm.jsx'
import AudioPlayer from './components/AudioPlayer.jsx'

export default function App() {
  const [audioUrl, setAudioUrl] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState('')
  const [prompt, setPrompt] = useState('')
  const [steps, setSteps] = useState([
    { key: 'openai', label: 'Sending to OpenAI (analyzing photos + description)', status: 'idle' },
    { key: 'elevenlabs', label: 'Composing with ElevenLabs', status: 'idle' },
  ])
  const lastUrlRef = useRef('')

  const apiBase = useMemo(() => {
    const env = import.meta.env.VITE_API_URL
    if (env) return env
    if (typeof window !== 'undefined' && (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1')) {
      return 'http://localhost:8000'
    }
    return 'https://web-production-323e5.up.railway.app'
  }, [])

  const setStep = (key, status) => {
    setSteps(prev => prev.map(s => s.key === key ? { ...s, status } : s))
  }

  const onSubmit = useCallback(async ({ description, files }) => {
    setError('')
    setPrompt('')
    setAudioUrl('')
    setSteps([
      { key: 'openai', label: 'Sending to OpenAI (analyzing photos + description)', status: 'active' },
      { key: 'elevenlabs', label: 'Composing with ElevenLabs', status: 'idle' },
    ])
    setIsLoading(true)
    try {
      // Step 1: OpenAI
      const p = await generatePrompt({ description, photos: files, apiBase })
      setPrompt(p)
      setStep('openai', 'done')
      setStep('elevenlabs', 'active')

      // Step 2: ElevenLabs
      const blob = await generateSongAudioFromPrompt({ prompt: p, description, apiBase })
      if (lastUrlRef.current) URL.revokeObjectURL(lastUrlRef.current)
      const url = URL.createObjectURL(blob)
      lastUrlRef.current = url
      setAudioUrl(url)
      setStep('elevenlabs', 'done')
    } catch (e) {
      setError(e?.message || 'Failed to generate song')
      // Mark whichever step failed
      setSteps(prev => prev.map(s => s.status === 'active' ? { ...s, status: 'error' } : s))
    } finally {
      setIsLoading(false)
    }
  }, [apiBase])

  return (
    <div className="container">
      <header>
        <h1>SongJournal</h1>
        <p className="subtitle">Describe your day, add a few photos, get a song.</p>
      </header>

      <main>
        <UploadForm onSubmit={onSubmit} disabled={isLoading} />

        <section className="progress">
          {steps.map(s => (
            <div key={s.key} className={`step ${s.status}`}>
              <span className="indicator" />
              <span>{s.label}</span>
            </div>
          ))}
        </section>

        {prompt && (
          <section className="prompt-card">
            <h2>Prompt for ElevenLabs</h2>
            <pre>{prompt}</pre>
          </section>
        )}

        {error && (
          <div className="error">{error}</div>
        )}

        {audioUrl && (
          <section className="player-section">
            <h2>Your Song</h2>
            <AudioPlayer src={audioUrl} filename={'song.mp3'} />
          </section>
        )}
      </main>

      <footer>
        <small>Backend: {apiBase}</small>
      </footer>
    </div>
  )}
