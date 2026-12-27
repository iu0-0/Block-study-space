import { useEffect, useRef, useState } from 'react'
import PixelIcon from '../../components/PixelIcon.jsx'

const PLAYLIST_URI = 'spotify:playlist:7H8fXJlcrJ4fxL8eJwT0nm'

export default function Music() {
  const host = useRef(null)
  const controller = useRef(null)
  const [ready, setReady] = useState(false)
  const [playing, setPlaying] = useState(false)
  const [title, setTitle] = useState('Spotify playlist')
  const [artist, setArtist] = useState('')

  useEffect(() => {
    window.onSpotifyIframeApiReady = (Spotify) => {
      if (!host.current) return
      Spotify.createController(host.current, {
        uri: PLAYLIST_URI,
        width: '100%',
        height: 80,
        theme: 'dark',
      }, (embedController) => {
        controller.current = embedController
        setReady(true)

        embedController.addListener('ready', () => setReady(true))
        embedController.addListener('playback_update', (event) => {
          const data = event.data || {}
          setPlaying(data.isPaused === false)

          const track = data.track || data
          const metadata = track.metadata || {}
          if (metadata.title) setTitle(metadata.title)
          if (metadata.artist_name) setArtist(metadata.artist_name)
          else if (metadata.artists?.[0]?.name) setArtist(metadata.artists[0].name)
        })
      })
    }

    if (window.SpotifyIframeApi) {
      window.onSpotifyIframeApiReady(window.SpotifyIframeApi)
    } else if (!document.querySelector('script[data-spotify-embed-api]')) {
      const script = document.createElement('script')
      script.src = 'https://open.spotify.com/embed/iframe-api/v1'
      script.async = true
      script.dataset.spotifyEmbedApi = 'true'
      document.body.appendChild(script)
    }

    return () => {
      controller.current?.destroy()
      controller.current = null
    }
  }, [])

  function toggle() {
    if (!controller.current) return
    controller.current.togglePlay()
  }

  function previous() {
    const current = controller.current
    if (!current) return
    if (typeof current.previousTrack === 'function') current.previousTrack()
    else if (typeof current.previous === 'function') current.previous()
  }

  function next() {
    const current = controller.current
    if (!current) return
    if (typeof current.nextTrack === 'function') current.nextTrack()
    else if (typeof current.next === 'function') current.next()
  }

  return (
    <div className="now-playing">
      <span className={playing ? 'spin' : ''}><PixelIcon name="disc" size={40} /></span>
      <div className="track">
        <small>{playing ? 'Now playing' : ready ? 'Spotify playlist' : 'Loading playlist...'}</small>
        <strong>{title}</strong>
        {artist && <span>{artist}</span>}
      </div>
      <div className="spotify-controls" aria-label="Playlist controls">
        <button type="button" onClick={previous} disabled={!ready} aria-label="Previous track" data-tooltip="Previous track" data-tooltip-pos="bottom">◀</button>
        <button type="button" onClick={toggle} disabled={!ready} aria-label={playing ? 'Pause playlist' : 'Play playlist'} data-tooltip={playing ? 'Pause' : 'Play'} data-tooltip-pos="bottom">
          {playing ? 'Ⅱ' : '▶'}
        </button>
        <button type="button" onClick={next} disabled={!ready} aria-label="Next track" data-tooltip="Next track" data-tooltip-pos="bottom">▶|</button>
      </div>
      <div ref={host} className="spotify-player" aria-label="Spotify playlist player" />
    </div>
  )
}
