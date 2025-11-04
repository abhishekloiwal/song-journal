import React, { useMemo, useState } from 'react'

export default function UploadForm({ onSubmit, disabled }) {
  const [description, setDescription] = useState('')
  const [files, setFiles] = useState([])

  const fileSummary = useMemo(() => {
    if (!files?.length) return 'No photos selected'
    if (files.length === 1) return files[0].name
    return `${files.length} photos selected`
  }, [files])

  const handleFiles = (e) => {
    const selected = Array.from(e.target.files || [])
    // Only keep first 10 files
    const firstTen = selected.slice(0, 10)
    setFiles(firstTen)
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!description.trim()) return
    await onSubmit?.({ description: description.trim(), files })
  }

  return (
    <section className="form-section">
      <form className="form" onSubmit={handleSubmit}>
        <label className="field">
          <span>Description</span>
          <textarea
            placeholder="Write a few sentences about your day or what you want the song to capture."
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            rows={5}
            required
            disabled={disabled}
          />
        </label>

        <label className="field">
          <span>Photos (up to 10)</span>
          <input
            type="file"
            multiple
            accept="image/*"
            onChange={handleFiles}
            disabled={disabled}
          />
          <div className="help">{fileSummary}</div>
        </label>

        <div className="actions">
          <button type="submit" disabled={disabled || !description.trim()}>Generate Song</button>
        </div>
      </form>
    </section>
  )
}

