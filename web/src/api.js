export async function generateSongAudio({ description, photos, apiBase }) {
  const url = `${apiBase.replace(/\/$/, '')}/generate-song-audio`
  const form = new FormData()
  form.append('description', description)
  ;(photos || []).forEach((file) => {
    form.append('photos', file)
  })
  const res = await fetch(url, {
    method: 'POST',
    body: form,
  })
  if (!res.ok) {
    let detail = ''
    try {
      const data = await res.json()
      detail = data?.detail?.message || JSON.stringify(data)
    } catch (_) {
      detail = await res.text()
    }
    throw new Error(`API error (${res.status}): ${detail}`)
  }
  return await res.blob()
}

export async function generatePrompt({ description, photos, apiBase }) {
  const url = `${apiBase.replace(/\/$/, '')}/generate-song`
  const form = new FormData()
  form.append('description', description)
  form.append('return_audio_base64', 'false')
  ;(photos || []).forEach((file) => {
    form.append('photos', file)
  })
  const res = await fetch(url, {
    method: 'POST',
    body: form,
  })
  if (!res.ok) {
    let detail = ''
    try {
      const data = await res.json()
      detail = data?.detail?.message || JSON.stringify(data)
    } catch (_) {
      detail = await res.text()
    }
    throw new Error(`API error (${res.status}): ${detail}`)
  }
  const data = await res.json()
  return data?.prompt || ''
}

export async function generateSongAudioFromPrompt({ prompt, description, apiBase }) {
  const url = `${apiBase.replace(/\/$/, '')}/generate-song-audio`
  const form = new FormData()
  // description is required by the API even when direct_prompt is used
  form.append('description', description || ' ')
  form.append('direct_prompt', prompt)
  const res = await fetch(url, { method: 'POST', body: form })
  if (!res.ok) {
    let detail = ''
    try {
      const data = await res.json()
      detail = data?.detail?.message || JSON.stringify(data)
    } catch (_) {
      detail = await res.text()
    }
    throw new Error(`API error (${res.status}): ${detail}`)
  }
  return await res.blob()
}
