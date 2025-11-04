import React from 'react'

export default function AudioPlayer({ src, filename = 'song.mp3' }) {
  return (
    <div className="audio">
      <audio controls src={src} />
      <div className="downloads">
        <a href={src} download={filename}>Download MP3</a>
      </div>
    </div>
  )
}

