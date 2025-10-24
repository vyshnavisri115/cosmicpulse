# Quick Start Guide

## Prerequisites

Before starting, ensure you have:
- Node.js 18+ installed (`node --version`)
- npm, yarn, or pnpm package manager
- CosmicPulse API running at http://localhost:8000

## Installation Steps

1. **Navigate to the web directory**:
   ```bash
   cd /Users/srivyshnavikampelli/Desktop/workspace/cosmicpulse/web
   ```

2. **Install dependencies**:
   ```bash
   npm install
   # or
   yarn install
   # or
   pnpm install
   ```

3. **Configure environment** (optional):
   Create `.env.local` if you need to change the API URL:
   ```bash
   echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > .env.local
   ```

4. **Start the development server**:
   ```bash
   npm run dev
   ```

5. **Open your browser**:
   Navigate to [http://localhost:3000](http://localhost:3000)

## What You'll See

### Home Page (/)
- **Live Event Feed**: Auto-refreshing table every 5 seconds
- **Filters**: Filter by status and stream name
- **Sortable Columns**: Click any column header to sort
- **Actions**: Click "View Details" on any event

### Event Detail Page (/event/[id])
- **Metadata Cards**: Event time, probability area, coordinates, FAR
- **Sky Map**: Celestial coordinates with 50%/90% confidence contours
- **Observability Chart**: Altitude vs. time for the event
- **Cross-matches**: Top 10 catalog matches with angular separation

## Troubleshooting

### Cannot connect to API
```
Error: connect ECONNREFUSED 127.0.0.1:8000
```
**Solution**: Start the CosmicPulse API server first:
```bash
cd /Users/srivyshnavikampelli/Desktop/workspace/cosmicpulse/api
source venv/bin/activate
uvicorn main:app --reload
```

### Port 3000 already in use
```
Error: Port 3000 is already in use
```
**Solution**: Run on a different port:
```bash
npm run dev -- -p 3001
```

### Dependencies not installing
```
npm ERR! code ERESOLVE
```
**Solution**: Use legacy peer deps:
```bash
npm install --legacy-peer-deps
```

## Testing with Mock Data

If the API is not ready yet, you can modify `lib/api.ts` to return mock data:

```typescript
export const fetchEvents = async (): Promise<Event[]> => {
  // Uncomment for mock data:
  // return [
  //   { id: 1, stream: "GW", event_time: new Date().toISOString(), 
  //     p_area: 50.5, status: "active" },
  // ]
  
  const response = await api.get('/events')
  return z.array(EventSchema).parse(response.data)
}
```

## Next Steps

1. **Customize styling**: Edit `tailwind.config.js` and component classes
2. **Add features**: Extend components in `components/` directory
3. **Modify API endpoints**: Update `lib/api.ts` to match your API
4. **Build for production**: Run `npm run build` when ready

## Useful Commands

| Command | Description |
|---------|-------------|
| `npm run dev` | Start development server |
| `npm run build` | Build for production |
| `npm run start` | Run production build |
| `npm run lint` | Run ESLint |

## Component Usage Examples

### Using EventTable in your own page
```tsx
import EventTable from '@/components/EventTable'

const events = [{ id: 1, stream: "GW", ... }]
<EventTable events={events} />
```

### Using SkyMap
```tsx
import SkyMap from '@/components/SkyMap'

<SkyMap 
  ra={180.5} 
  dec={-30.2}
  skymapUrl="/path/to/skymap.png"
/>
```

### Using ObservabilityChart
```tsx
import ObservabilityChart from '@/components/ObservabilityChart'

<ObservabilityChart 
  data={{ time: [...], altitude: [...] }}
  observatoryName="Palomar"
/>
```

## Questions?

Check the main [README.md](./README.md) for more detailed information.

