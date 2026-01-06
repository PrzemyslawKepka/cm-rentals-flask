### Overview

This is a mature version of the property rental finder app, now focused on long-term rentals in Chiang Mai, Thailand. The app is publicly available at [cm-rentals.com](https://cm-rentals.com) and provides a curated collection of monthly rental listings with interactive map visualization and advanced filtering capabilities.

The original version was built with Streamlit as a personal tool to simplify apartment hunting. This Flask-based iteration expands on that foundation with production-ready features, availability tracking, detailed listing pages, and optimized performance for public use.

Core features:
- Browse curated rental listings on an interactive map
- Filter properties by price range and availability status
- View detailed listing pages with photos, descriptions, and contact information
- Track property availability over time with automated status updates
- Mobile-responsive design for on-the-go apartment hunting

The map-based interface makes it easy to navigate through all available listings based on location, helping users find their ideal place in Chiang Mai more efficiently.

### Tech stack

- Flask for web framework and routing
- Supabase (PostgreSQL + API) for persistence
- Folium for interactive map rendering
- Pandas for data processing
- Gunicorn for production deployment
- Python 3.11

### Installation

Below are the steps to run the app locally on any computer:

Prerequisites:
- Python 3.11 installed
- A Supabase instance (with tables and schema described in the Data storage section)

1) Install dependencies

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

2) Configure environment

Create a `.env` file in the project root with your Supabase credentials and configuration:

```env
SUPABASE_URL=your_supabase_url
SUPABASE_KEY=your_supabase_key
SUPABASE_SCHEMA=public
SUPABASE_PROPERTIES_TABLE=properties_CM_pub
SUPABASE_DEFAULT_LOCATION_TABLE=default_location_CM_pub
SUPABASE_AVAILABILITY_TABLE=availability_CM_pub
SECRET_KEY=your-secret-key-for-flask
SHOW_DEFAULT_LOCATION_ON_MAP=false
PROPERTY_SERVICE_CACHE_TTL=300
AVAILABILITY_EXPIRATION_PERIOD=6
```

3) Run the app

Development mode:
```bash
flask --app flask_app run
```

Production mode with Gunicorn:
```bash
gunicorn -w 4 -b 0.0.0.0:8000 wsgi:app
```

### Data storage

The app uses Supabase for persistence and relies on three tables:
  - `properties table`: Stores all property listings with details like title, price, location coordinates, URLs, and metadata (contract length, desk availability, etc.). All rows in this table are shown on the map.
  - `availability table`: Tracks the availability status of each property over time. Each record includes a status flag (Full/Free rooms), effective date, and optional description. The app automatically determines current status based on the most recent record.
  - `default location table`: Stores a single "home" or reference location used as the map's starting point. It is rendered with a different icon (currently a heart). This table is optional and managed manually in Supabase.

Configure the schema and exact table names in your `.env` file or use the defaults specified in [flask_app/config.py](flask_app/config.py).

### App usage

#### Pages

- Home page (`/`): Browse all listings on an interactive Folium map with price and status filters. Click any marker to see a popup with basic details and a link to the full listing page.
- Listing detail page (`/listing/<slug>`): View comprehensive information about a specific property, including description, photos, pricing, availability history, and a focused map showing just that location.

#### Browsing listings

- Use the price range sliders to filter properties within your budget (in Thai Baht)
- Select availability status checkboxes to show only properties matching your needs (e.g., "Free rooms", "Full", "TBD")
- Click on map markers to see property previews with links to detailed pages
- Navigate to individual listing pages to view photos, full descriptions, and availability timelines

#### Data management

This public version does not include property submission features. Listings are managed directly in the Supabase database by administrators.

#### Availability tracking

The app automatically calculates property status based on availability records:
- Properties with recent availability updates (within 6 months by default) show their current status
- Properties with outdated availability information automatically display "TBD" status
- Each listing detail page shows the full availability history timeline
