import { useQuery } from '@tanstack/react-query'
import { useRouter } from 'next/router'
import Head from 'next/head'
import Link from 'next/link'
import { useState } from 'react'
import { fetchEventById, fetchCrossMatches, fetchEventRevisions } from '@/lib/api'
import SkyMap from '@/components/SkyMap'
import ObservabilityChart from '@/components/ObservabilityChart'

export default function EventDetail() {
  const router = useRouter()
  const { id } = router.query
  const [activeTab, setActiveTab] = useState('overview')
  const [darkMode, setDarkMode] = useState(false)
  const [highContrast, setHighContrast] = useState(false)

  const { data: event, isLoading: eventLoading, error: eventError } = useQuery({
    queryKey: ['event', id],
    queryFn: () => fetchEventById(id as string),
    enabled: !!id,
  })

  const { data: crossMatches, isLoading: crossMatchesLoading } = useQuery({
    queryKey: ['crossMatches', id],
    queryFn: () => fetchCrossMatches(id as string),
    enabled: !!id,
  })

  const { data: revisions } = useQuery({
    queryKey: ['revisions', id],
    queryFn: () => fetchEventRevisions(id as string),
    enabled: !!id,
  })

  const { data: classification, isLoading: classificationLoading } = useQuery({
    queryKey: ['classification', id],
    queryFn: async () => {
      const response = await fetch(`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/events/${id}/classify`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ event_id: id })
      })
      if (!response.ok) throw new Error('Failed to classify event')
      return response.json()
    },
    enabled: !!id,
  })

  // Observability is now handled directly by the component

  if (eventLoading) {
    return (
      <main className="min-h-screen p-8 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <p className="text-gray-600 dark:text-gray-400">Loading event details...</p>
        </div>
      </main>
    )
  }

  if (eventError || !event) {
    return (
      <main className="min-h-screen p-8">
        <div className="max-w-7xl mx-auto">
          <Link href="/" className="text-blue-600 hover:text-blue-800 mb-4 inline-block">
            ← Back to Events
          </Link>
          <div className="p-4 bg-red-100 dark:bg-red-900 text-red-700 dark:text-red-200 rounded-lg">
            <p className="font-semibold">Error loading event</p>
            <p className="text-sm">{eventError instanceof Error ? eventError.message : 'Event not found'}</p>
          </div>
        </div>
      </main>
    )
  }

  return (
    <>
      <Head>
        <title>Event {event.id} - CosmicPulse</title>
        <meta name="description" content={`Details for event ${event.id}`} />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <link rel="icon" href="/favicon.ico" />
      </Head>

      <main className={`min-h-screen p-8 ${darkMode ? 'dark' : ''} ${highContrast ? 'high-contrast' : ''}`}>
        <div className="max-w-7xl mx-auto">
          {/* Header with controls */}
          <div className="flex items-center justify-between mb-6">
            <Link href="/" className="text-blue-600 hover:text-blue-800 dark:text-blue-400 inline-flex items-center gap-2">
              ← Back to Events
            </Link>
            <div className="flex items-center gap-4">
              <button
                onClick={() => setDarkMode(!darkMode)}
                className="p-2 rounded-lg border border-gray-300 dark:border-gray-600 hover:bg-gray-100 dark:hover:bg-gray-700"
                title="Toggle dark mode"
              >
                {darkMode ? '☀️' : '🌙'}
              </button>
              <button
                onClick={() => setHighContrast(!highContrast)}
                className="p-2 rounded-lg border border-gray-300 dark:border-gray-600 hover:bg-gray-100 dark:hover:bg-gray-700"
                title="Toggle high contrast"
              >
                {highContrast ? '🔍' : '👁️'}
              </button>
              <a
                href={`/notebooks/event_${id}.ipynb`}
                target="_blank"
                rel="noopener noreferrer"
                className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 inline-flex items-center gap-2"
              >
                📓 Open in Notebook
              </a>
            </div>
          </div>

          {/* Event header with metadata chips */}
          <div className="mb-8">
            <div className="flex items-center gap-4 mb-4">
              <h1 className="text-4xl font-bold">Event {event.id}</h1>
              <span className={`px-3 py-1 rounded-full text-sm font-semibold ${
                event.status === 'active' ? 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200' :
                event.status === 'retracted' ? 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200' :
                'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-300'
              }`}>
                {event.status}
              </span>
            </div>
            
            {/* Metadata chips */}
            <div className="flex flex-wrap gap-2 mb-4">
              <span className="px-3 py-1 bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200 rounded-full text-sm font-medium">
                {event.stream}
              </span>
              {event.p_area_sqdeg !== null && (
                <span className="px-3 py-1 bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-200 rounded-full text-sm font-medium">
                  {event.p_area_sqdeg.toFixed(1)} deg²
                </span>
              )}
              {event.revision !== undefined && (
                <span className="px-3 py-1 bg-orange-100 text-orange-800 dark:bg-orange-900 dark:text-orange-200 rounded-full text-sm font-medium">
                  Rev {event.revision}
                </span>
              )}
              {classification && (
                <span className="px-3 py-1 bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200 rounded-full text-sm font-medium">
                  {classification.predicted_type} ({Math.round(classification.confidence * 100)}%)
                </span>
              )}
            </div>
          </div>

          {/* Tab navigation */}
          <div className="border-b border-gray-200 dark:border-gray-700 mb-8">
            <nav className="-mb-px flex space-x-8">
              {[
                { id: 'overview', label: 'Overview', icon: '📊' },
                { id: 'skymap', label: 'Skymap', icon: '🗺️' },
                { id: 'observability', label: 'Observability', icon: '🔭' },
                { id: 'crossmatch', label: 'Crossmatch', icon: '🌌' },
                { id: 'classification', label: 'Classification', icon: '🤖' },
                { id: 'raw', label: 'Raw Data', icon: '📄' }
              ].map((tab) => (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`py-2 px-1 border-b-2 font-medium text-sm ${
                    activeTab === tab.id
                      ? 'border-blue-500 text-blue-600 dark:text-blue-400'
                      : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300 dark:text-gray-400 dark:hover:text-gray-300'
                  }`}
                >
                  <span className="mr-2">{tab.icon}</span>
                  {tab.label}
                </button>
              ))}
            </nav>
          </div>

          {/* Tab content */}
          {activeTab === 'overview' && (
            <div className="space-y-8">
              {/* Revision Timeline */}
              {revisions && revisions.revisions && revisions.revisions.length > 0 && (
                <div className="bg-white dark:bg-gray-800 p-6 rounded-lg border border-gray-200 dark:border-gray-700">
                  <h2 className="text-xl font-bold mb-4 flex items-center gap-2">
                    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
                    </svg>
                    Revision Timeline
                  </h2>
                  <div className="relative">
                    {/* Timeline line */}
                    <div className="absolute left-4 top-0 bottom-0 w-0.5 bg-gray-300 dark:bg-gray-600"></div>
                    
                    {/* Timeline items */}
                    <div className="space-y-4">
                      {revisions.revisions.map((rev, idx) => (
                        <div key={rev.id} className="relative pl-10 pb-4">
                          {/* Timeline dot */}
                          <div className={`absolute left-2.5 w-3 h-3 rounded-full border-2 ${
                            idx === revisions.revisions.length - 1
                              ? 'bg-blue-500 border-blue-500'
                              : 'bg-gray-400 dark:bg-gray-600 border-gray-400 dark:border-gray-600'
                          }`}></div>
                          
                          {/* Content */}
                          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
                            <div>
                              <div className="flex items-center gap-2">
                                <span className={`font-semibold ${
                                  idx === revisions.revisions.length - 1
                                    ? 'text-blue-600 dark:text-blue-400'
                                    : 'text-gray-700 dark:text-gray-300'
                                }`}>
                                  {rev.label}
                                </span>
                                {idx === revisions.revisions.length - 1 && (
                                  <span className="px-2 py-0.5 bg-blue-100 dark:bg-blue-900 text-blue-800 dark:text-blue-200 text-xs rounded-full font-medium">
                                    Current
                                  </span>
                                )}
                              </div>
                              <div className="text-sm text-gray-500 dark:text-gray-400 mt-1">
                                {new Date(rev.created_at).toLocaleString()}
                              </div>
                            </div>
                            <div className="text-sm">
                              <span className="text-gray-500 dark:text-gray-400">Rev {rev.rev}</span>
                              {rev.payload?.alert_type && (
                                <span className="ml-2 text-gray-600 dark:text-gray-400">
                                  • {rev.payload.alert_type}
                                </span>
                              )}
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}

              {/* Metadata Cards */}
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                <div className="bg-white dark:bg-gray-800 p-4 rounded-lg border border-gray-200 dark:border-gray-700">
                  <div className="text-sm text-gray-500 dark:text-gray-400 mb-1">Event Time</div>
                  <div className="text-lg font-semibold">{new Date(event.event_time).toLocaleString()}</div>
                </div>
                
                <div className="bg-white dark:bg-gray-800 p-4 rounded-lg border border-gray-200 dark:border-gray-700">
                  <div className="text-sm text-gray-500 dark:text-gray-400 mb-1">Probability Area</div>
                  <div className="text-lg font-semibold">{event.p_area_sqdeg !== null ? event.p_area_sqdeg.toFixed(2) : 'N/A'} deg²</div>
                </div>

                {event.ra !== undefined && event.dec !== undefined && (
                  <>
                    <div className="bg-white dark:bg-gray-800 p-4 rounded-lg border border-gray-200 dark:border-gray-700">
                      <div className="text-sm text-gray-500 dark:text-gray-400 mb-1">Right Ascension</div>
                      <div className="text-lg font-semibold">{event.ra?.toFixed(4)}°</div>
                    </div>
                    
                    <div className="bg-white dark:bg-gray-800 p-4 rounded-lg border border-gray-200 dark:border-gray-700">
                      <div className="text-sm text-gray-500 dark:text-gray-400 mb-1">Declination</div>
                      <div className="text-lg font-semibold">{event.dec?.toFixed(4)}°</div>
                    </div>
                  </>
                )}

                {event.raw?.event_type && (
                  <div className="bg-white dark:bg-gray-800 p-4 rounded-lg border border-gray-200 dark:border-gray-700">
                    <div className="text-sm text-gray-500 dark:text-gray-400 mb-1">Event Type</div>
                    <div className="text-lg font-semibold">{event.raw.event_type}</div>
                  </div>
                )}

                {event.raw?.far !== undefined && (
                  <div className="bg-white dark:bg-gray-800 p-4 rounded-lg border border-gray-200 dark:border-gray-700">
                    <div className="text-sm text-gray-500 dark:text-gray-400 mb-1">False Alarm Rate</div>
                    <div className="text-lg font-semibold">{Number(event.raw.far).toExponential(2)}</div>
                  </div>
                )}

                {event.revision !== undefined && (
                  <div className="bg-white dark:bg-gray-800 p-4 rounded-lg border border-gray-200 dark:border-gray-700">
                    <div className="text-sm text-gray-500 dark:text-gray-400 mb-1">Revision</div>
                    <div className="text-lg font-semibold">{event.revision}</div>
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Skymap Tab */}
          {activeTab === 'skymap' && (
            <div className="bg-white dark:bg-gray-800 p-6 rounded-lg border border-gray-200 dark:border-gray-700">
              <h2 className="text-2xl font-bold mb-4">Sky Localization</h2>
              <SkyMap
                manifestUrl={`${process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}/events/${id}/skymap/manifest`}
                skymapUrl={event.raw?.skymap_url}
                ra={event.ra !== null ? event.ra : undefined}
                dec={event.dec !== null ? event.dec : undefined}
              />
            </div>
          )}

          {/* Observability Tab */}
          {activeTab === 'observability' && event.ra !== null && event.dec !== null && (
            <div className="bg-white dark:bg-gray-800 p-6 rounded-lg border border-gray-200 dark:border-gray-700">
              <h2 className="text-2xl font-bold mb-4">Observability</h2>
              <div className="mb-4 flex gap-2 text-sm">
                <span className="text-gray-400">Select observatory:</span>
                <select className="bg-gray-800 border border-gray-600 rounded px-2 py-1 text-gray-200">
                  <option value="paranal">Paranal Observatory</option>
                  <option value="maunakea">Mauna Kea</option>
                  <option value="lco">Las Campanas</option>
                  <option value="palomar">Palomar</option>
                  <option value="lapalma">La Palma</option>
                </select>
              </div>
              <ObservabilityChart 
                eventId={id as string}
                apiUrl={process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}
                site="paranal"
                hours={24}
              />
            </div>
          )}

          {/* Crossmatch Tab */}
          {activeTab === 'crossmatch' && event.ra !== null && event.dec !== null && (
            <div className="bg-white dark:bg-gray-800 p-6 rounded-lg border border-gray-200 dark:border-gray-700">
              <h2 className="text-2xl font-bold mb-4">Likely Hosts</h2>
              <p className="text-sm text-gray-500 dark:text-gray-400 mb-4">
                Galaxy catalog cross-match within 2° search radius, sorted by score (separation + skymap probability)
              </p>
              {crossMatchesLoading ? (
                <div className="py-8 text-center text-gray-500">Loading cross-matches...</div>
              ) : crossMatches && crossMatches.length > 0 ? (
                <div className="overflow-x-auto border border-gray-200 dark:border-gray-700 rounded-lg">
                  <table className="min-w-full divide-y divide-gray-200 dark:divide-gray-700">
                    <thead className="bg-gray-50 dark:bg-gray-800">
                      <tr>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
                          Rank
                        </th>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
                          Name
                        </th>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
                          Type
                        </th>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
                          Distance (Mpc)
                        </th>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
                          Sep (arcmin)
                        </th>
                        <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider">
                          Score
                        </th>
                      </tr>
                    </thead>
                    <tbody className="bg-white dark:bg-gray-900 divide-y divide-gray-200 dark:divide-gray-700">
                      {crossMatches.map((match, index) => (
                        <tr key={index} className="hover:bg-gray-50 dark:hover:bg-gray-800">
                          <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 dark:text-gray-400">
                            {index + 1}
                          </td>
                          <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900 dark:text-gray-100">
                            {match.name}
                          </td>
                          <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 dark:text-gray-400">
                            {match.catalog || 'N/A'}
                          </td>
                          <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 dark:text-gray-400">
                            {match.z !== null && match.z !== undefined ? match.z.toFixed(1) : 'N/A'}
                          </td>
                          <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 dark:text-gray-400">
                            {match.ang_sep?.toFixed(2) || 'N/A'}
                          </td>
                          <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 dark:text-gray-400">
                            <span className={`px-2 py-1 rounded ${
                              (match.match_probability || 0) > 0.5 ? 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200' :
                              (match.match_probability || 0) > 0.1 ? 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200' :
                              'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-300'
                            }`}>
                              {match.match_probability?.toFixed(2) || 'N/A'}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  {crossMatches.length > 0 && (
                    <div className="px-6 py-3 bg-gray-50 dark:bg-gray-800 text-sm text-gray-500 dark:text-gray-400">
                      Showing {crossMatches.length} potential host galaxies • 
                      Higher probability = closer match
                    </div>
                  )}
                </div>
              ) : (
                <div className="p-8 text-center text-gray-500 border border-gray-200 dark:border-gray-700 rounded-lg">
                  No galaxies found within search radius
                </div>
              )}
            </div>
          )}

          {/* Classification Tab */}
          {activeTab === 'classification' && (
            <div className="bg-white dark:bg-gray-800 p-6 rounded-lg border border-gray-200 dark:border-gray-700">
              <h2 className="text-2xl font-bold mb-4">Event Classification</h2>
              {classificationLoading ? (
                <div className="py-8 text-center text-gray-500">Classifying event...</div>
              ) : classification ? (
                <div className="space-y-6">
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div>
                      <h3 className="text-lg font-semibold mb-3">Prediction</h3>
                      <div className="space-y-2">
                        <div className="flex items-center justify-between">
                          <span className="text-sm text-gray-600 dark:text-gray-400">Predicted Type:</span>
                          <span className="font-semibold text-lg">{classification.predicted_type}</span>
                        </div>
                        <div className="flex items-center justify-between">
                          <span className="text-sm text-gray-600 dark:text-gray-400">Confidence:</span>
                          <span className="font-semibold text-lg">{Math.round(classification.confidence * 100)}%</span>
                        </div>
                        <div className="flex items-center justify-between">
                          <span className="text-sm text-gray-600 dark:text-gray-400">Model Type:</span>
                          <span className="font-semibold">{classification.model_type}</span>
                        </div>
                      </div>
                    </div>
                    <div>
                      <h3 className="text-lg font-semibold mb-3">Probability Distribution</h3>
                      <div className="space-y-2">
                        {Object.entries(classification.probabilities).map(([type, prob]) => (
                          <div key={type} className="flex items-center justify-between">
                            <span className="text-sm text-gray-600 dark:text-gray-400">{type}:</span>
                            <div className="flex items-center gap-2">
                              <div className="w-24 bg-gray-200 dark:bg-gray-700 rounded-full h-2">
                                <div 
                                  className="bg-blue-600 h-2 rounded-full" 
                                  style={{ width: `${(prob as number) * 100}%` }}
                                ></div>
                              </div>
                              <span className="text-sm font-medium w-12 text-right">
                                {Math.round((prob as number) * 100)}%
                              </span>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                  
                  <div>
                    <h3 className="text-lg font-semibold mb-3">Top Predictions</h3>
                    <div className="space-y-2">
                      {classification.top_predictions.map(([type, confidence]: [string, number], index: number) => (
                        <div key={type} className="flex items-center justify-between p-3 bg-gray-50 dark:bg-gray-700 rounded-lg">
                          <span className="font-medium">#{index + 1} {type}</span>
                          <span className="text-sm text-gray-600 dark:text-gray-400">
                            {Math.round(confidence * 100)}%
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              ) : (
                <div className="text-center py-8 text-gray-500">
                  <p>No classification available</p>
                  <button 
                    onClick={() => window.location.reload()}
                    className="mt-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
                  >
                    Retry Classification
                  </button>
                </div>
              )}
            </div>
          )}

          {/* Raw Data Tab */}
          {activeTab === 'raw' && (
            <div className="bg-white dark:bg-gray-800 p-6 rounded-lg border border-gray-200 dark:border-gray-700">
              <h2 className="text-2xl font-bold mb-4">Raw Event Data</h2>
              {event.raw && Object.keys(event.raw).length > 0 ? (
                <pre className="text-sm overflow-x-auto bg-gray-50 dark:bg-gray-900 p-4 rounded-lg">
                  {JSON.stringify(event.raw, null, 2)}
                </pre>
              ) : (
                <p className="text-gray-500 dark:text-gray-400">No raw data available</p>
              )}
            </div>
          )}

        </div>
      </main>

      <footer className="border-t border-gray-200 dark:border-gray-700 py-6">
        <div className="max-w-7xl mx-auto px-8 text-center text-sm text-gray-600 dark:text-gray-400">
          <p>CosmicPulse Event Monitoring System</p>
        </div>
      </footer>
    </>
  )
}

