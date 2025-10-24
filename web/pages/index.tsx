import { useQuery } from '@tanstack/react-query'
import Head from 'next/head'
import { fetchEvents } from '@/lib/api'
import EventTable from '@/components/EventTable'

export default function Home() {
  // Auto-refresh every 5 seconds
  const { data: events, isLoading, error, refetch } = useQuery({
    queryKey: ['events'],
    queryFn: fetchEvents,
    refetchInterval: 5000, // 5 seconds
  })

  return (
    <>
      <Head>
        <title>CosmicPulse - Live Event Feed</title>
        <meta name="description" content="Real-time cosmic event monitoring" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <link rel="icon" href="/favicon.ico" />
      </Head>

      <main className="min-h-screen p-8">
        <div className="max-w-7xl mx-auto">
          <div className="mb-8">
            <div className="flex items-center justify-between mb-2">
              <h1 className="text-4xl font-bold">CosmicPulse Live Event Feed</h1>
              <div className="flex items-center gap-4">
                <div className="flex items-center gap-2">
                  <div className="w-3 h-3 bg-green-500 rounded-full animate-pulse"></div>
                  <span className="text-sm text-gray-600 dark:text-gray-400">
                    Auto-refresh: 5s
                  </span>
                </div>
                <button
                  onClick={() => refetch()}
                  className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition-colors"
                >
                  Refresh Now
                </button>
              </div>
            </div>
            <p className="text-gray-600 dark:text-gray-400">
              Real-time monitoring of gravitational wave and transient events
            </p>
          </div>

          {error && (
            <div className="mb-4 p-4 bg-red-100 dark:bg-red-900 text-red-700 dark:text-red-200 rounded-lg">
              <p className="font-semibold">Error loading events</p>
              <p className="text-sm">{error instanceof Error ? error.message : 'Unknown error'}</p>
              <p className="text-sm mt-2">Make sure the API is running at {process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'}</p>
            </div>
          )}

          {isLoading && !events && (
            <div className="flex items-center justify-center py-12">
              <div className="text-center">
                <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
                <p className="text-gray-600 dark:text-gray-400">Loading events...</p>
              </div>
            </div>
          )}

          {events && (
            <EventTable events={events} onRefresh={() => refetch()} />
          )}

          {!isLoading && !error && events && events.length === 0 && (
            <div className="text-center py-12 text-gray-500">
              <p className="text-xl mb-2">No events found</p>
              <p className="text-sm">Waiting for cosmic events to be detected...</p>
            </div>
          )}
        </div>
      </main>

      <footer className="border-t border-gray-200 dark:border-gray-700 mt-12 py-6">
        <div className="max-w-7xl mx-auto px-8 text-center text-sm text-gray-600 dark:text-gray-400">
          <p>CosmicPulse Event Monitoring System</p>
        </div>
      </footer>
    </>
  )
}

