import dynamic from 'next/dynamic'
import { useEffect, useState } from 'react'

// Dynamically import Plotly to avoid SSR issues
const Plot = dynamic(() => import('react-plotly.js'), { ssr: false })

interface ObservabilityChartProps {
  eventId: string
  apiUrl?: string
  site?: string
  hours?: number
}

interface ObservabilityData {
  time: string[]
  altitude: number[]
  sun_altitude: number[]
  moon_altitude: number[]
  site?: string
  coordinates?: {
    ra: number
    dec: number
  }
}

export default function ObservabilityChart({ 
  eventId, 
  apiUrl = 'http://localhost:8000',
  site = 'paranal',
  hours = 24 
}: ObservabilityChartProps) {
  const [data, setData] = useState<ObservabilityData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    setLoading(true)
    fetch(`${apiUrl}/events/${eventId}/observability?site=${site}&hours=${hours}`)
      .then(res => {
        if (!res.ok) throw new Error(`API returned ${res.status}`)
        return res.json()
      })
      .then(data => {
        setData(data)
        setLoading(false)
        setError(null)
      })
      .catch(err => {
        setError(err.message)
        setLoading(false)
      })
  }, [eventId, apiUrl, site, hours])

  if (loading) {
    return (
      <div className="w-full border border-gray-300 dark:border-gray-700 rounded-lg p-8 bg-gray-900 text-center">
        <div className="text-gray-400">Loading observability data...</div>
      </div>
    )
  }

  if (error || !data) {
    return (
      <div className="w-full border border-gray-300 dark:border-gray-700 rounded-lg p-4 bg-gray-900">
        <div className="text-gray-400 text-sm">
          Observability data not available. {error && `(${error})`}
        </div>
      </div>
    )
  }

  // Create the plot data
  const plotData: any = [
    {
      x: data.time,
      y: data.altitude,
      type: 'scatter',
      mode: 'lines',
      name: 'Target Altitude',
      line: {
        color: 'rgb(75, 192, 192)',
        width: 3,
      },
      hovertemplate: 'Alt: %{y:.1f}°<extra></extra>',
    },
  ]

  // Add sun altitude (for day/night context)
  if (data.sun_altitude) {
    plotData.push({
      x: data.time,
      y: data.sun_altitude,
      type: 'scatter',
      mode: 'lines',
      name: 'Sun Altitude',
      line: {
        color: 'rgba(255, 200, 0, 0.5)',
        width: 1,
        dash: 'dot',
      },
      hovertemplate: 'Sun: %{y:.1f}°<extra></extra>',
    })
  }

  // Add moon altitude
  if (data.moon_altitude) {
    plotData.push({
      x: data.time,
      y: data.moon_altitude,
      type: 'scatter',
      mode: 'lines',
      name: 'Moon Altitude',
      line: {
        color: 'rgba(200, 200, 200, 0.4)',
        width: 1,
        dash: 'dot',
      },
      hovertemplate: 'Moon: %{y:.1f}°<extra></extra>',
    })
  }

  // Create shapes for shading and reference lines
  const shapes: any[] = []

  // Add horizontal lines
  shapes.push({
    type: 'line',
    x0: data.time[0],
    x1: data.time[data.time.length - 1],
    y0: 0,
    y1: 0,
    line: {
      color: 'rgba(255, 0, 0, 0.5)',
      width: 2,
      dash: 'dash',
    },
  })

  shapes.push({
    type: 'line',
    x0: data.time[0],
    x1: data.time[data.time.length - 1],
    y0: 30,
    y1: 30,
    line: {
      color: 'rgba(0, 255, 0, 0.3)',
      width: 1,
      dash: 'dot',
    },
  })

  // Shade astronomical night (sun_altitude < -18)
  if (data.sun_altitude) {
    const nightRanges: any[] = []
    let inNight = false
    let nightStart: string | null = null

    data.sun_altitude.forEach((sunAlt, i) => {
      if (sunAlt < -18 && !inNight) {
        // Night begins
        inNight = true
        nightStart = data.time[i]
      } else if (sunAlt >= -18 && inNight) {
        // Night ends
        inNight = false
        if (nightStart) {
          nightRanges.push({
            type: 'rect',
            x0: nightStart,
            x1: data.time[i],
            y0: -90,
            y1: 90,
            fillcolor: 'rgba(0, 0, 50, 0.2)',
            line: { width: 0 },
            layer: 'below',
          })
        }
      }
    })

    // Handle night extending to end
    if (inNight && nightStart) {
      nightRanges.push({
        type: 'rect',
        x0: nightStart,
        x1: data.time[data.time.length - 1],
        y0: -90,
        y1: 90,
        fillcolor: 'rgba(0, 0, 50, 0.2)',
        line: { width: 0 },
        layer: 'below',
      })
    }

    shapes.push(...nightRanges)
  }

  const layout = {
    title: {
      text: `Observability from ${data.site || 'Observatory'}`,
      font: { size: 18 },
    },
    xaxis: {
      title: { text: 'Time (UTC)' },
      gridcolor: '#444',
      showgrid: true,
    },
    yaxis: {
      title: { text: 'Altitude (degrees)' },
      range: [-90, 90],
      gridcolor: '#444',
      showgrid: true,
    },
    shapes: shapes,
    annotations: [
      {
        x: data.time[Math.floor(data.time.length / 2)],
        y: 0,
        text: 'Horizon',
        showarrow: false,
        yshift: -15,
        font: { size: 10, color: 'rgba(255, 0, 0, 0.7)' },
      },
      {
        x: data.time[Math.floor(data.time.length / 2)],
        y: 30,
        text: 'Optimal (>30°)',
        showarrow: false,
        yshift: 15,
        font: { size: 10, color: 'rgba(0, 255, 0, 0.7)' },
      },
      {
        x: data.time[Math.floor(data.time.length / 2)],
        y: -18,
        text: 'Astronomical Twilight',
        showarrow: false,
        yshift: -15,
        font: { size: 9, color: 'rgba(100, 100, 255, 0.7)' },
      },
    ],
    plot_bgcolor: '#1a1a1a',
    paper_bgcolor: '#0a0a0a',
    font: { color: '#e0e0e0' },
    hovermode: 'x unified' as const,
    autosize: true,
    showlegend: true,
    legend: {
      x: 0.02,
      y: 0.98,
      bgcolor: 'rgba(0, 0, 0, 0.5)',
    },
  }

  const config: any = {
    responsive: true,
    displayModeBar: true,
    displaylogo: false,
    modeBarButtonsToRemove: ['lasso2d', 'select2d'],
  }

  // Calculate observing statistics
  const goodObserving = data.altitude.filter((alt, i) => 
    alt > 30 && data.sun_altitude && data.sun_altitude[i] < -18
  ).length
  const totalPoints = data.altitude.length
  const percentGood = (goodObserving / totalPoints * 100).toFixed(1)

  const maxAltitude = Math.max(...data.altitude)
  const maxAltIndex = data.altitude.indexOf(maxAltitude)
  const transitTime = data.time[maxAltIndex]

  return (
    <div className="w-full border border-gray-300 dark:border-gray-700 rounded-lg p-4 bg-gray-900">
      <Plot
        data={plotData}
        layout={layout}
        config={config}
        style={{ width: '100%', height: '450px' }}
        useResizeHandler={true}
      />
      
      <div className="mt-4 grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
        <div className="text-gray-400">
          <p className="font-semibold text-gray-300 mb-1">Observing Windows</p>
          <p>• Dark shading = Astronomical night (sun {'<'} -18°)</p>
          <p>• Best times: Target {'>'} 30° during dark time</p>
          <p>• {percentGood}% of period meets optimal conditions</p>
        </div>
        
        <div className="text-gray-400">
          <p className="font-semibold text-gray-300 mb-1">Target Information</p>
          {data.coordinates && (
            <>
              <p>• RA: {data.coordinates.ra.toFixed(4)}°</p>
              <p>• Dec: {data.coordinates.dec.toFixed(4)}°</p>
            </>
          )}
          <p>• Max altitude: {maxAltitude.toFixed(1)}°</p>
          <p>• Transit: {new Date(transitTime).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', timeZone: 'UTC' })} UTC</p>
        </div>

        <div className="text-gray-400">
          <p className="font-semibold text-gray-300 mb-1">Site Information</p>
          <p>• Observatory: {data.site || 'Unknown'}</p>
          <p>• Duration: {hours}h</p>
          {maxAltitude < 0 ? (
            <p className="text-red-400 mt-1">⚠ Not observable (always below horizon)</p>
          ) : maxAltitude < 30 ? (
            <p className="text-yellow-400 mt-1">⚠ Low altitude (max {'<'} 30°)</p>
          ) : (
            <p className="text-green-400 mt-1">✓ Good observability</p>
          )}
        </div>
      </div>
    </div>
  )
}

