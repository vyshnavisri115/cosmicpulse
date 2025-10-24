import { useMemo, useState, useEffect } from 'react'
import { useRouter } from 'next/router'
import { Event } from '@/lib/api'

interface EventTableProps {
  events: Event[]
  onRefresh?: () => void
}

type SortField = keyof Event
type SortDirection = 'asc' | 'desc'

// Helper function for relative time
function getRelativeTime(dateString: string): string {
  const date = new Date(dateString)
  const now = new Date()
  const diffMs = now.getTime() - date.getTime()
  const diffSec = Math.floor(diffMs / 1000)
  const diffMin = Math.floor(diffSec / 60)
  const diffHour = Math.floor(diffMin / 60)
  const diffDay = Math.floor(diffHour / 24)

  if (diffSec < 60) return `${diffSec}s ago`
  if (diffMin < 60) return `${diffMin}m ago`
  if (diffHour < 24) return `${diffHour}h ago`
  if (diffDay < 7) return `${diffDay}d ago`
  return date.toLocaleDateString()
}

// Stream severity colors
function getStreamBadge(stream: string) {
  const s = stream.toUpperCase()
  
  if (s.includes('LIGO') || s.includes('GW')) {
    return 'bg-purple-100 text-purple-800 dark:bg-purple-900 dark:text-purple-200 border border-purple-300 dark:border-purple-700'
  }
  if (s.includes('GCN') || s.includes('GRB') || s.includes('FERMI') || s.includes('SWIFT')) {
    return 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200 border border-red-300 dark:border-red-700'
  }
  if (s.includes('GOES') || s.includes('SOLAR')) {
    return 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200 border border-yellow-300 dark:border-yellow-700'
  }
  if (s.includes('NEU') || s.includes('ICECUBE')) {
    return 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200 border border-blue-300 dark:border-blue-700'
  }
  return 'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-300 border border-gray-300 dark:border-gray-600'
}

export default function EventTable({ events, onRefresh }: EventTableProps) {
  const router = useRouter()
  const [sortField, setSortField] = useState<SortField>('event_time')
  const [sortDirection, setSortDirection] = useState<SortDirection>('desc')
  const [statusFilter, setStatusFilter] = useState<string>('')
  const [streamFilter, setStreamFilter] = useState<string>('all')
  const [timeWindowFilter, setTimeWindowFilter] = useState<string>('all')
  const [pAreaFilter, setPAreaFilter] = useState<string>('')
  const [searchQuery, setSearchQuery] = useState<string>('')
  const [confidenceFilter, setConfidenceFilter] = useState<string>('')
  const [energyFilter, setEnergyFilter] = useState<string>('')
  const [currentTime, setCurrentTime] = useState(new Date())

  // Auto-refresh every 5 seconds
  useEffect(() => {
    const interval = setInterval(() => {
      setCurrentTime(new Date()) // Update current time for relative times
      if (onRefresh) {
        onRefresh()
      }
    }, 5000)

    return () => clearInterval(interval)
  }, [onRefresh])

  // Filter and sort events
  const filteredAndSortedEvents = useMemo(() => {
    let filtered = events

    // Search query filter
    if (searchQuery) {
      const query = searchQuery.toLowerCase()
      filtered = filtered.filter(e => 
        e.id.toLowerCase().includes(query) ||
        e.stream.toLowerCase().includes(query) ||
        (e.raw?.event_type && e.raw.event_type.toLowerCase().includes(query))
      )
    }

    // Status filter
    if (statusFilter) {
      filtered = filtered.filter(e => e.status === statusFilter)
    }

    // Stream filter
    if (streamFilter && streamFilter !== 'all') {
      const s = streamFilter.toLowerCase()
      filtered = filtered.filter(e => {
        const stream = e.stream.toLowerCase()
        if (s === 'gw') return stream.includes('ligo') || stream.includes('gw')
        if (s === 'grb') return stream.includes('gcn') || stream.includes('grb') || stream.includes('fermi') || stream.includes('swift')
        if (s === 'sol') return stream.includes('goes') || stream.includes('solar')
        if (s === 'neu') return stream.includes('neu') || stream.includes('icecube')
        return stream.includes(s)
      })
    }

    // Time window filter
    if (timeWindowFilter && timeWindowFilter !== 'all') {
      const now = new Date()
      const cutoff = new Date()
      
      switch (timeWindowFilter) {
        case '1h':
          cutoff.setHours(cutoff.getHours() - 1)
          break
        case '6h':
          cutoff.setHours(cutoff.getHours() - 6)
          break
        case '24h':
          cutoff.setHours(cutoff.getHours() - 24)
          break
        case '7d':
          cutoff.setDate(cutoff.getDate() - 7)
          break
        case '30d':
          cutoff.setDate(cutoff.getDate() - 30)
          break
      }
      
      filtered = filtered.filter(e => new Date(e.event_time) >= cutoff)
    }

    // P area filter
    if (pAreaFilter && pAreaFilter !== '') {
      const maxArea = parseFloat(pAreaFilter)
      if (!isNaN(maxArea)) {
        filtered = filtered.filter(e => e.p_area_sqdeg !== null && e.p_area_sqdeg <= maxArea)
      }
    }

    // Confidence filter (for events with classification)
    if (confidenceFilter && confidenceFilter !== '') {
      const minConfidence = parseFloat(confidenceFilter)
      if (!isNaN(minConfidence)) {
        filtered = filtered.filter(e => {
          // This would need to be implemented based on your classification data structure
          // For now, we'll skip this filter
          return true
        })
      }
    }

    // Energy filter
    if (energyFilter && energyFilter !== '') {
      const maxEnergy = parseFloat(energyFilter)
      if (!isNaN(maxEnergy)) {
        filtered = filtered.filter(e => {
          const energy = e.raw?.energy || e.raw?.log_energy
          return energy !== null && energy !== undefined && energy <= maxEnergy
        })
      }
    }

    // Sort
    return [...filtered].sort((a, b) => {
      const aVal = a[sortField]
      const bVal = b[sortField]

      if (aVal === undefined || bVal === undefined) return 0

      let comparison = 0
      if (typeof aVal === 'string' && typeof bVal === 'string') {
        comparison = aVal.localeCompare(bVal)
      } else if (typeof aVal === 'number' && typeof bVal === 'number') {
        comparison = aVal - bVal
      }

      return sortDirection === 'asc' ? comparison : -comparison
    })
  }, [events, sortField, sortDirection, statusFilter, streamFilter, timeWindowFilter, pAreaFilter, searchQuery, confidenceFilter, energyFilter, currentTime])

  const handleSort = (field: SortField) => {
    if (sortField === field) {
      setSortDirection(sortDirection === 'asc' ? 'desc' : 'asc')
    } else {
      setSortField(field)
      setSortDirection('asc')
    }
  }

  const SortIcon = ({ field }: { field: SortField }) => {
    if (sortField !== field) return <span className="text-gray-400">↕</span>
    return <span>{sortDirection === 'asc' ? '↑' : '↓'}</span>
  }

  // Get unique statuses for filter
  const uniqueStatuses = useMemo(() => {
    return Array.from(new Set(events.map(e => e.status)))
  }, [events])

  const handleRowClick = (eventId: string) => {
    router.push(`/event/${eventId}`)
  }

  return (
    <div className="w-full">
      {/* Search and Filters */}
      <div className="mb-4 bg-white dark:bg-gray-800 p-4 rounded-lg border border-gray-200 dark:border-gray-700">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300">Search & Filters</h3>
          <div className="text-xs text-gray-500 dark:text-gray-400">
            {onRefresh && '🔄 Auto-refresh: 5s'}
          </div>
        </div>
        
        {/* Search bar */}
        <div className="mb-4">
          <label className="block text-xs font-medium mb-1 text-gray-600 dark:text-gray-400">Search</label>
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search by ID, stream, or event type..."
            className="w-full px-3 py-2 text-sm border border-gray-300 rounded-md dark:bg-gray-700 dark:border-gray-600 dark:text-gray-200 dark:placeholder-gray-500"
          />
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-4">
          <div>
            <label className="block text-xs font-medium mb-1 text-gray-600 dark:text-gray-400">Stream Type</label>
            <select
              value={streamFilter}
              onChange={(e) => setStreamFilter(e.target.value)}
              className="w-full px-3 py-2 text-sm border border-gray-300 rounded-md dark:bg-gray-700 dark:border-gray-600 dark:text-gray-200"
            >
              <option value="all">All Streams</option>
              <option value="gw">🌊 Gravitational Waves</option>
              <option value="grb">💥 Gamma-Ray Bursts</option>
              <option value="neu">❄️ Neutrinos</option>
              <option value="sol">☀️ Solar Events</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium mb-1 text-gray-600 dark:text-gray-400">Time Window</label>
            <select
              value={timeWindowFilter}
              onChange={(e) => setTimeWindowFilter(e.target.value)}
              className="w-full px-3 py-2 text-sm border border-gray-300 rounded-md dark:bg-gray-700 dark:border-gray-600 dark:text-gray-200"
            >
              <option value="all">All Time</option>
              <option value="1h">Last Hour</option>
              <option value="6h">Last 6 Hours</option>
              <option value="24h">Last 24 Hours</option>
              <option value="7d">Last 7 Days</option>
              <option value="30d">Last 30 Days</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium mb-1 text-gray-600 dark:text-gray-400">Status</label>
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="w-full px-3 py-2 text-sm border border-gray-300 rounded-md dark:bg-gray-700 dark:border-gray-600 dark:text-gray-200"
            >
              <option value="">All Status</option>
              {uniqueStatuses.map(status => (
                <option key={status} value={status}>{status}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium mb-1 text-gray-600 dark:text-gray-400">Max P Area (deg²)</label>
            <input
              type="number"
              value={pAreaFilter}
              onChange={(e) => setPAreaFilter(e.target.value)}
              placeholder="e.g. 100"
              className="w-full px-3 py-2 text-sm border border-gray-300 rounded-md dark:bg-gray-700 dark:border-gray-600 dark:text-gray-200 dark:placeholder-gray-500"
            />
          </div>
          <div>
            <label className="block text-xs font-medium mb-1 text-gray-600 dark:text-gray-400">Max Energy</label>
            <input
              type="number"
              value={energyFilter}
              onChange={(e) => setEnergyFilter(e.target.value)}
              placeholder="e.g. 10"
              className="w-full px-3 py-2 text-sm border border-gray-300 rounded-md dark:bg-gray-700 dark:border-gray-600 dark:text-gray-200 dark:placeholder-gray-500"
            />
          </div>
        </div>
        {(streamFilter !== 'all' || timeWindowFilter !== 'all' || statusFilter || pAreaFilter || searchQuery || energyFilter) && (
          <button
            onClick={() => {
              setStreamFilter('all')
              setTimeWindowFilter('all')
              setStatusFilter('')
              setPAreaFilter('')
              setSearchQuery('')
              setEnergyFilter('')
            }}
            className="mt-3 text-xs text-blue-600 hover:text-blue-800 dark:text-blue-400 dark:hover:text-blue-300"
          >
            Clear all filters
          </button>
        )}
      </div>

      {/* Results count */}
      <div className="mb-2 text-sm text-gray-600 dark:text-gray-400">
        Showing {filteredAndSortedEvents.length} of {events.length} events
      </div>

      <div className="overflow-x-auto border border-gray-200 dark:border-gray-700 rounded-lg shadow-sm">
        <table className="min-w-full divide-y divide-gray-200 dark:divide-gray-700">
          <thead className="bg-gray-50 dark:bg-gray-800">
            <tr>
              <th
                onClick={() => handleSort('stream')}
                className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider cursor-pointer hover:bg-gray-100 dark:hover:bg-gray-700"
              >
                Stream <SortIcon field="stream" />
              </th>
              <th
                onClick={() => handleSort('event_time')}
                className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider cursor-pointer hover:bg-gray-100 dark:hover:bg-gray-700"
              >
                Event Time <SortIcon field="event_time" />
              </th>
              <th
                onClick={() => handleSort('p_area_sqdeg')}
                className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider cursor-pointer hover:bg-gray-100 dark:hover:bg-gray-700"
              >
                Localization <SortIcon field="p_area_sqdeg" />
              </th>
              <th
                onClick={() => handleSort('revision')}
                className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider cursor-pointer hover:bg-gray-100 dark:hover:bg-gray-700"
              >
                Revision <SortIcon field="revision" />
              </th>
              <th
                onClick={() => handleSort('status')}
                className="px-6 py-3 text-left text-xs font-medium text-gray-500 dark:text-gray-300 uppercase tracking-wider cursor-pointer hover:bg-gray-100 dark:hover:bg-gray-700"
              >
                Status <SortIcon field="status" />
              </th>
            </tr>
          </thead>
          <tbody className="bg-white dark:bg-gray-900 divide-y divide-gray-200 dark:divide-gray-700">
            {filteredAndSortedEvents.map((event) => (
              <tr 
                key={event.id} 
                onClick={() => handleRowClick(event.id)}
                className="hover:bg-blue-50 dark:hover:bg-gray-700 cursor-pointer transition-colors"
              >
                <td className="px-6 py-4 whitespace-nowrap">
                  <div className="flex items-center gap-2">
                    <span className={`px-2 py-1 text-xs font-semibold rounded ${getStreamBadge(event.stream)}`}>
                      {event.stream}
                    </span>
                  </div>
                </td>
                <td className="px-6 py-4 whitespace-nowrap">
                  <div className="text-sm text-gray-900 dark:text-gray-100">
                    {getRelativeTime(event.event_time)}
                  </div>
                  <div className="text-xs text-gray-500 dark:text-gray-400">
                    {new Date(event.event_time).toLocaleString()}
                  </div>
                </td>
                <td className="px-6 py-4 whitespace-nowrap">
                  {event.p_area_sqdeg !== null ? (
                    <div className="flex items-center gap-1">
                      <span className="text-sm font-medium text-gray-900 dark:text-gray-100">
                        {event.p_area_sqdeg.toFixed(1)}
                      </span>
                      <span className="text-xs text-gray-500 dark:text-gray-400">deg²</span>
                      {event.p_area_sqdeg < 50 && (
                        <span className="ml-1 text-green-600 dark:text-green-400" title="Well localized">
                          ✓
                        </span>
                      )}
                    </div>
                  ) : (
                    <span className="text-sm text-gray-400 dark:text-gray-500">N/A</span>
                  )}
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-700 dark:text-gray-300">
                  {event.revision !== undefined ? (
                    <span className={`px-2 py-1 rounded text-xs font-medium ${
                      event.revision === 0 
                        ? 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200'
                        : event.revision >= 2
                        ? 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200'
                        : 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200'
                    }`}>
                      Rev {event.revision}
                    </span>
                  ) : '-'}
                </td>
                <td className="px-6 py-4 whitespace-nowrap">
                  <span className={`px-2 py-1 inline-flex text-xs leading-5 font-semibold rounded-full ${
                    event.status === 'active' ? 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200' :
                    event.status === 'retracted' ? 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200' :
                    'bg-gray-100 text-gray-800 dark:bg-gray-700 dark:text-gray-300'
                  }`}>
                    {event.status}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {filteredAndSortedEvents.length === 0 && (
        <div className="text-center py-8 text-gray-500">
          No events found matching the filters.
        </div>
      )}
    </div>
  )
}

