import { useEffect, useRef, useState } from 'react'

interface SkyMapProps {
  manifestUrl?: string
  skymapUrl?: string
  contours?: {
    contour_50?: Array<[number, number]>
    contour_90?: Array<[number, number]>
  }
  ra?: number
  dec?: number
}

interface TileManifest {
  base_url: string
  thumbnail_url: string
  levels: number[]
  tile_size: number
  bbox: {
    ra_min: number
    ra_max: number
    dec_min: number
    dec_max: number
  }
  contours: {
    [key: string]: Array<[number, number]>
  }
  tile_url_template: string
  nside: number
  credible_regions: {
    [key: string]: number
  }
}

export default function SkyMap({ manifestUrl, skymapUrl, contours, ra, dec }: SkyMapProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const [imageLoaded, setImageLoaded] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [manifest, setManifest] = useState<TileManifest | null>(null)
  const [zoomLevel, setZoomLevel] = useState(0)
  const [loading, setLoading] = useState(false)

  // Fetch tile manifest if manifestUrl provided
  useEffect(() => {
    if (!manifestUrl) return

    setLoading(true)
    fetch(manifestUrl)
      .then(res => res.json())
      .then(data => {
        setManifest(data)
        setZoomLevel(data.levels && data.levels.length > 0 ? data.levels[0] : 0)
        setLoading(false)
        setError(null)
      })
      .catch(err => {
        setError(`Failed to load manifest: ${err.message}`)
        setLoading(false)
      })
  }, [manifestUrl])

  // Render skymap
  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return

    const ctx = canvas.getContext('2d')
    if (!ctx) return

    // Clear canvas
    ctx.fillStyle = '#0a0a0a'
    ctx.fillRect(0, 0, canvas.width, canvas.height)

    // Add grid
    ctx.strokeStyle = '#333'
    ctx.lineWidth = 1

    // Vertical lines (RA)
    for (let i = 0; i <= 360; i += 30) {
      const x = (i / 360) * canvas.width
      ctx.beginPath()
      ctx.moveTo(x, 0)
      ctx.lineTo(x, canvas.height)
      ctx.stroke()
    }

    // Horizontal lines (Dec)
    for (let i = -90; i <= 90; i += 30) {
      const y = ((90 - i) / 180) * canvas.height
      ctx.beginPath()
      ctx.moveTo(0, y)
      ctx.lineTo(canvas.width, y)
      ctx.stroke()
    }

    // Add labels
    ctx.fillStyle = '#666'
    ctx.font = '12px monospace'
    ctx.fillText('RA (deg)', 10, 20)
    ctx.fillText('Dec (deg)', canvas.width - 80, canvas.height - 10)

    // If we have a manifest, draw tiles
    if (manifest) {
      drawTiles(ctx, canvas.width, canvas.height)
    }
    // Otherwise draw simple skymap image
    else if (skymapUrl) {
      const img = new Image()
      img.onload = () => {
        ctx.globalAlpha = 0.7
        ctx.drawImage(img, 0, 0, canvas.width, canvas.height)
        ctx.globalAlpha = 1.0
        setImageLoaded(true)
        setError(null)
      }
      img.onerror = () => {
        setError('Failed to load skymap image')
        setImageLoaded(false)
      }
      img.src = skymapUrl
    }

    // Draw contours from manifest or props
    const contoursToUse = manifest?.contours || contours
    if (contoursToUse) {
      drawContours(ctx, canvas.width, canvas.height, contoursToUse)
    }

    // Draw event position if available
    if (ra !== undefined && dec !== undefined) {
      drawEventPosition(ctx, canvas.width, canvas.height, ra, dec)
    }

  }, [manifest, skymapUrl, contours, ra, dec, zoomLevel])

  const drawTiles = (ctx: CanvasRenderingContext2D, width: number, height: number) => {
    if (!manifest) return

    // For simplicity, just draw the thumbnail
    // In a real implementation, you'd draw individual tiles based on zoom
    const img = new Image()
    img.crossOrigin = 'anonymous'
    img.onload = () => {
      ctx.globalAlpha = 0.8
      ctx.drawImage(img, 0, 0, width, height)
      ctx.globalAlpha = 1.0
      setImageLoaded(true)
    }
    img.onerror = () => {
      setError('Failed to load skymap tiles')
    }
    img.src = manifest.thumbnail_url
  }

  const drawContours = (
    ctx: CanvasRenderingContext2D,
    width: number,
    height: number,
    contoursData: any
  ) => {
    // 90% contour (outer) - from manifest or props
    const contour90 = contoursData['90'] || contoursData.contour_90
    if (contour90 && contour90.length > 0) {
      ctx.strokeStyle = 'rgba(255, 165, 0, 0.8)'
      ctx.lineWidth = 2
      ctx.beginPath()
      contour90.forEach(([raVal, decVal]: [number, number], i: number) => {
        const x = (raVal / 360) * width
        const y = ((90 - decVal) / 180) * height
        if (i === 0) ctx.moveTo(x, y)
        else ctx.lineTo(x, y)
      })
      ctx.stroke()
    }

    // 50% contour (inner)
    const contour50 = contoursData['50'] || contoursData.contour_50
    if (contour50 && contour50.length > 0) {
      ctx.strokeStyle = 'rgba(255, 69, 0, 1)'
      ctx.lineWidth = 2
      ctx.beginPath()
      contour50.forEach(([raVal, decVal]: [number, number], i: number) => {
        const x = (raVal / 360) * width
        const y = ((90 - decVal) / 180) * height
        if (i === 0) ctx.moveTo(x, y)
        else ctx.lineTo(x, y)
      })
      ctx.stroke()
    }
  }

  const drawEventPosition = (
    ctx: CanvasRenderingContext2D,
    width: number,
    height: number,
    raPos: number,
    decPos: number
  ) => {
    const x = (raPos / 360) * width
    const y = ((90 - decPos) / 180) * height

    ctx.fillStyle = 'rgba(0, 255, 0, 1)'
    ctx.beginPath()
    ctx.arc(x, y, 5, 0, 2 * Math.PI)
    ctx.fill()

    // Draw crosshair
    ctx.strokeStyle = 'rgba(0, 255, 0, 0.8)'
    ctx.lineWidth = 1
    ctx.beginPath()
    ctx.moveTo(x - 10, y)
    ctx.lineTo(x + 10, y)
    ctx.moveTo(x, y - 10)
    ctx.lineTo(x, y + 10)
    ctx.stroke()
  }

  const handleZoomIn = () => {
    if (manifest && manifest.levels && manifest.levels.length > 0 && zoomLevel < manifest.levels[manifest.levels.length - 1]) {
      setZoomLevel(zoomLevel + 1)
    }
  }

  const handleZoomOut = () => {
    if (manifest && manifest.levels && manifest.levels.length > 0 && zoomLevel > manifest.levels[0]) {
      setZoomLevel(zoomLevel - 1)
    }
  }

  const handleReset = () => {
    if (manifest && manifest.levels && manifest.levels.length > 0) {
      setZoomLevel(manifest.levels[0])
    }
  }

  return (
    <div className="relative w-full">
      <div className="border border-gray-300 dark:border-gray-700 rounded-lg overflow-hidden bg-gray-900">
        <canvas
          ref={canvasRef}
          width={800}
          height={400}
          className="w-full h-auto"
        />
      </div>
      
      {loading && (
        <div className="mt-2 text-sm text-gray-400">Loading skymap...</div>
      )}
      
      {error && (
        <div className="mt-2 text-sm text-red-500">{error}</div>
      )}

      {/* Controls */}
      {manifest && (
        <div className="mt-3 flex items-center gap-3">
          <div className="flex gap-2">
            <button
              onClick={handleZoomOut}
              disabled={!manifest?.levels || manifest.levels.length === 0 || zoomLevel <= (manifest.levels[0] || 0)}
              className="px-3 py-1 bg-gray-700 text-white rounded disabled:opacity-50 disabled:cursor-not-allowed hover:bg-gray-600"
            >
              Zoom Out
            </button>
            <button
              onClick={handleZoomIn}
              disabled={!manifest?.levels || manifest.levels.length === 0 || zoomLevel >= (manifest.levels[manifest.levels.length - 1] || 0)}
              className="px-3 py-1 bg-gray-700 text-white rounded disabled:opacity-50 disabled:cursor-not-allowed hover:bg-gray-600"
            >
              Zoom In
            </button>
            <button
              onClick={handleReset}
              className="px-3 py-1 bg-gray-600 text-white rounded hover:bg-gray-500"
            >
              Reset
            </button>
          </div>
          <div className="text-sm text-gray-400">
            Zoom Level: {zoomLevel} | NSIDE: {manifest.nside}
          </div>
        </div>
      )}

      {/* Legend */}
      <div className="mt-2 flex gap-4 text-sm flex-wrap">
        <div className="flex items-center gap-2">
          <div className="w-8 h-0.5 bg-orange-500"></div>
          <span>90% confidence</span>
          {manifest && manifest.credible_regions?.['90'] && (
            <span className="text-gray-400">({manifest.credible_regions['90'].toFixed(1)} deg²)</span>
          )}
        </div>
        <div className="flex items-center gap-2">
          <div className="w-8 h-0.5 bg-red-600"></div>
          <span>50% confidence</span>
          {manifest && manifest.credible_regions?.['50'] && (
            <span className="text-gray-400">({manifest.credible_regions['50'].toFixed(1)} deg²)</span>
          )}
        </div>
        {ra !== undefined && dec !== undefined && (
          <div className="flex items-center gap-2">
            <div className="w-3 h-3 bg-green-500 rounded-full"></div>
            <span>Event position (RA: {ra.toFixed(2)}°, Dec: {dec.toFixed(2)}°)</span>
          </div>
        )}
      </div>

      {/* Info */}
      {manifest && (
        <div className="mt-2 text-xs text-gray-500">
          Tile-based skymap viewer • {manifest.levels?.length || 0} zoom levels • {manifest.tile_size}×{manifest.tile_size} tiles
        </div>
      )}

      {!manifestUrl && !skymapUrl && (
        <div className="absolute inset-0 flex items-center justify-center text-gray-500 pointer-events-none">
          <div className="text-center">
            <p>Skymap visualization</p>
            <p className="text-sm mt-1">No skymap data available</p>
          </div>
        </div>
      )}
    </div>
  )
}

