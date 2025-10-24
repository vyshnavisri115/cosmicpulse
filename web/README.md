# CosmicPulse Web Frontend

Next.js TypeScript-based dashboard for CosmicPulse event monitoring and visualization.

## Features

- **Live Event Feed**: Auto-refreshing table (5-second interval) with real-time event monitoring
- **Event Details**: Comprehensive event detail pages with:
  - Metadata cards displaying key event information
  - Sky map visualization with 50%/90% confidence contours
  - Observability charts showing altitude vs. time
  - Cross-match listings with angular separation and redshift
- **Sortable & Filterable Tables**: Click column headers to sort, filter by status and stream
- **Responsive Design**: Mobile-first design using Tailwind CSS
- **Type-Safe API**: Zod schema validation for all API responses

## Tech Stack

- **Next.js 14** - React framework with pages directory
- **TypeScript** - Type-safe development
- **Tailwind CSS** - Utility-first CSS framework
- **@tanstack/react-query** - Data fetching and caching
- **Zod** - Schema validation
- **Plotly.js** - Interactive charts
- **Axios** - HTTP client

## Project Structure

```
web/
├── pages/
│   ├── _app.tsx           # Root app with React Query provider
│   ├── _document.tsx      # HTML document structure
│   ├── index.tsx          # Live event feed page
│   └── event/
│       └── [id].tsx       # Event detail page (dynamic route)
├── components/
│   ├── EventTable.tsx     # Sortable, filterable event table
│   ├── SkyMap.tsx         # Canvas-based sky map with contours
│   └── ObservabilityChart.tsx  # Plotly altitude vs time chart
├── lib/
│   └── api.ts             # API client and Zod schemas
├── styles/
│   └── globals.css        # Global styles with Tailwind
├── public/                # Static assets
├── package.json           # Dependencies
├── tsconfig.json          # TypeScript configuration
├── tailwind.config.js     # Tailwind configuration
└── next.config.js         # Next.js configuration
```

## Getting Started

### Prerequisites

- Node.js 18+ and npm/yarn/pnpm
- CosmicPulse API running (default: http://localhost:8000)

### Installation

```bash
cd web
npm install
# or
yarn install
# or
pnpm install
```

### Environment Variables

Create a `.env.local` file in the `web/` directory:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

### Development

```bash
npm run dev
# or
yarn dev
# or
pnpm dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

### Production Build

```bash
npm run build
npm run start
```

## Pages

### Home Page (`/`)

- Live event feed table with auto-refresh every 5 seconds
- Displays: ID, Stream, Event Time, P Area, Status
- Sortable columns (click header to sort)
- Filters: Status dropdown, Stream text search
- Click "View Details" to navigate to event detail page

### Event Detail Page (`/event/[id]`)

- **Metadata Cards**: Key event information (time, area, coordinates, FAR, etc.)
- **Sky Map**: Canvas-based visualization
  - Equatorial coordinate grid (RA/Dec)
  - 50% confidence contour (red)
  - 90% confidence contour (orange)
  - Event position marker (green)
  - Skymap PNG overlay (if URL provided)
- **Observability Chart**: Plotly chart showing altitude vs. time
  - Horizon line (0°)
  - Optimal observing altitude (30°)
  - Time-series data from API
- **Cross-matches Table**: Top 10 matches
  - Name, Redshift, Angular Separation
  - Optional: Catalog, Match Probability
- **Additional Metadata**: JSON display of extra event data

## Components

### EventTable

```tsx
<EventTable events={events} />
```

- Sortable columns (click headers)
- Status filter (dropdown)
- Stream filter (text input)
- Responsive table with hover effects

### SkyMap

```tsx
<SkyMap
  skymapUrl={event.skymap_url}
  ra={event.ra}
  dec={event.dec}
  contours={{ contour_50: [...], contour_90: [...] }}
/>
```

- Canvas-based rendering
- Automatic coordinate scaling
- Contour overlays
- Legend showing confidence levels

### ObservabilityChart

```tsx
<ObservabilityChart data={observabilityData} observatoryName="Palomar" />
```

- Interactive Plotly chart
- Altitude vs. time plot
- Horizon and optimal altitude indicators
- Zoom, pan, and hover tooltips

## API Integration

All API calls are in `lib/api.ts` with Zod validation:

```typescript
// Fetch all events
const events = await fetchEvents()

// Fetch single event
const event = await fetchEventById(id)

// Fetch cross-matches
const matches = await fetchCrossMatches(id)

// Fetch observability data
const obs = await fetchObservability(id, observatoryId)
```

## Customization

### Change Auto-Refresh Interval

Edit `pages/index.tsx`:

```typescript
refetchInterval: 5000, // Change to desired milliseconds
```

### Modify Theme Colors

Edit `tailwind.config.js` to customize colors, or modify the component classes directly.

### Add More Metadata Cards

Edit `pages/event/[id].tsx` and add new cards in the metadata grid section.

## Troubleshooting

### API Connection Error

- Ensure the API is running at the URL specified in `.env.local`
- Check CORS settings on the API
- Verify network connectivity

### Plotly Not Rendering

- Plotly is dynamically imported to avoid SSR issues
- Check browser console for errors
- Ensure `plotly.js-basic-dist` is installed

### TypeScript Errors

Run type checking:

```bash
npm run lint
```

## Future Enhancements

- WebSocket support for real-time updates
- Dark mode toggle
- Event search and advanced filtering
- Export data to CSV/JSON
- Multiple observatory observability comparison
- 3D sky visualization

## License

Part of the CosmicPulse project.
