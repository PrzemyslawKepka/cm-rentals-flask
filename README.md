# CM-Rentals (Flask Version)

A Flask web application helping expats, travellers and digital nomads find monthly rentals in Chiang Mai, Thailand.

<img src="static/readme/main_screen_map.png" alt="Map" width="300" /> <img src="static/readme/main_screen_properties_table.png" alt="Listings" width="300" />

**Part of a migration journey:** This is the production Flask version with SEO optimization. See the evolution story below for how this project developed from a personal tool to a public service, non-commercial product.

## About

CM-Rentals began as a personal solution to a frustrating problem: finding monthly rentals across fragmented platforms (Facebook groups, Google Maps), and visually presenting the properties we might be interested in on a map. This Flask-based version represents the production-ready iteration, optimized for SEO, public access, and better user experience.

**Live Site:** [https://cm-rentals.com](https://cm-rentals.com)

### Features

- Browse curated rental listings on an interactive map
- Filter properties by price range and availability status
- View detailed listing pages with photos, descriptions, and contact information
- Track property availability over time with status updates
- Mobile-responsive design for on-the-go apartment hunting
- SEO-optimized for organic discovery

## Project Evolution

This project evolved through multiple iterations:

1. **[property-map](https://github.com/PrzemyslawKepka/property-map)** - General-purpose property mapping tool with form input, can be applied to any city (weekend MVP)
2. **[cm-rentals-streamlit](https://github.com/PrzemyslawKepka/cm-rentals-streamlit)** - Specialized Streamlit version, focused on one city (rapid prototyping)
3. **[cm-rentals-flask](https://github.com/PrzemyslawKepka/cm-rentals-flask)** - Flask migration for SEO optimization (this repository - production version)

### Why Flask?

**Migration from Streamlit to Flask:**
- ✅ Full SEO control (meta tags, sitemaps, proper HTML)
- ✅ Custom UI/UX design beyond Streamlit's constraints
- ✅ Better performance for public-facing sites
- ✅ More control over deployment and infrastructure

**When Streamlit was perfect:**
- ✅ Rapid MVP development (built in days)
- ✅ Perfect for internal tools and data apps
- ✅ Easy deployment for technical users

Both versions use the same Supabase database, just different frontends.

## Tech Stack

[![CM-Rentals (Flask): tech stack diagram made with tekyous.dev](https://img.tekyous.dev/d/YMgV2yBvmC8Or1ifYiWDpQ/v1.VZHBSgMxEIZfJYwgCluhnkpvohQVC0XBixQZd7Nt3CQTkkmxlj6DR4--hvhS-ggmreu2x8n-8___N7uCmrxBhiGwbJYUQ69SOPNooICF9EGRhWG_AFasZVKdj3u30jLqII5GGkNznIQzT9EFGD6sQFVJhM5Bt3K2mUrS5NMkjfSoq_ydSOclcEuep5gC6mwIxQqCjrOknbPReRUdb3rAtbLPeCpYGqeRZYD1dF38hRpMFbrUcRrFobhAxp300Cz3ktFWGGCaBDEwmQ6hJq1iPoJFk-1G7dyVubKcUEpWCyluJNZassglRO3JiEkLpcqN-ufj_ev78y09OK9KZTMfOWkfA0Vfyl2Satu5JckITxjkDsbBoD8o68EuSohuq-p85hQ4B3VWl_8vrZOnjXFr051e8quVfg_4fnInFgqFUY0_ien46TozZV-ySFOs0u_zOX-6_gU.png)](https://tekyous.dev/builder?utm_source=mcp&utm_medium=readme#doc=v1.VZHBSgMxEIZfJYwgCluhnkpvohQVC0XBixQZd7Nt3CQTkkmxlj6DR4--hvhS-ggmreu2x8n-8___N7uCmrxBhiGwbJYUQ69SOPNooICF9EGRhWG_AFasZVKdj3u30jLqII5GGkNznIQzT9EFGD6sQFVJhM5Bt3K2mUrS5NMkjfSoq_ydSOclcEuep5gC6mwIxQqCjrOknbPReRUdb3rAtbLPeCpYGqeRZYD1dF38hRpMFbrUcRrFobhAxp300Cz3ktFWGGCaBDEwmQ6hJq1iPoJFk-1G7dyVubKcUEpWCyluJNZassglRO3JiEkLpcqN-ufj_ev78y09OK9KZTMfOWkfA0Vfyl2Satu5JckITxjkDsbBoD8o68EuSohuq-p85hQ4B3VWl_8vrZOnjXFr051e8quVfg_4fnInFgqFUY0_ien46TozZV-ySFOs0u_zOX-6_gU)

*Tech stack diagram made with [Tekyous](https://tekyous.dev?utm_source=mcp&utm_medium=readme), a tech stack builder and developer tools directory. Click the image to view or edit it in the builder.*

- **Backend:** Flask + Supabase (PostgreSQL)
- **Frontend:** Jinja2 templates + Folium for maps
- **Hosting:** mikr.us VPS with Nginx reverse proxy
- **Domain:** Cloudflare DNS + SSL
- **Python:** 3.11

## Setup & Installation

### Prerequisites

- Python 3.11+
- A Supabase instance with the required tables (see Data Storage section)

### Installation Steps

1. **Clone the repository**
   ```bash
   git clone https://github.com/PrzemyslawKepka/cm-rentals-flask
   cd cm-rentals-flask
   ```

2. **Create virtual environment**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your Supabase credentials and configuration
   ```

5. **Run the application**

   Development mode:
   ```bash
   flask --app flask_app run
   ```

   Production mode with Gunicorn:
   ```bash
   gunicorn -w 4 -b 0.0.0.0:8000 wsgi:app
   ```

### Environment Variables

See [.env.example](.env.example) for required environment variables.

| Variable | Description | Required |
|----------|-------------|----------|
| SUPABASE_URL | Your Supabase project URL | Yes |
| SUPABASE_KEY | Supabase anonymous key | Yes |
| SUPABASE_SCHEMA | Database schema (default: public) | Yes |
| SUPABASE_PROPERTIES_TABLE | Table name for properties | Yes |
| SUPABASE_AVAILABILITY_TABLE | Table name for availability tracking | Yes |
| SUPABASE_DEFAULT_LOCATION_TABLE | Table name for default map location | Yes |
| SECRET_KEY | Flask secret key for sessions | Yes |
| SHOW_DEFAULT_LOCATION_ON_MAP | Show default location marker | No |
| PROPERTY_SERVICE_CACHE_TTL | Cache TTL in seconds (default: 300) | No |
| AVAILABILITY_EXPIRATION_PERIOD | Months before availability expires (default: 6) | No |

## Data Storage

The app uses Supabase for persistence with three main tables:

- **properties table**: Stores all property listings with details like title, price, location coordinates, URLs, and metadata (contract length, desk availability, etc.)
- **availability table**: Tracks the availability status of each property over time with status flag (Full/Free rooms), effective date, and optional description
- **default location table**: Stores a single "home" or reference location used as the map's starting point (optional, rendered with a different icon, not used in this version)

Configure the schema and table names in your `.env` file or use the defaults specified in [flask_app/config.py](flask_app/config.py).

## Usage

### Pages

- **Home page (`/`)**: Browse all listings on an interactive Folium map with price and status filters. Click any marker to see a popup with basic details and a link to the full listing page.
- **Listing detail page (`/listing/<slug>`)**: View comprehensive information about a specific property, including description, photos, pricing, availability history, and a focused map.

### Browsing Listings

- Use the price range sliders to filter properties within your budget (in Thai Baht)
- Select availability status checkboxes to show only properties matching your needs
- Click on map markers to see property previews with links to detailed pages
- Navigate to individual listing pages to view photos, full descriptions, and availability timelines

### Data Management

This public version does not include property submission features. Listings are managed directly in the Supabase database by the admin.

### Availability Tracking

The app automatically calculates property status based on availability records:
- Properties with recent availability updates (within 6 months by default) show their current status
- Properties with outdated availability information automatically display "TBD" status
- Each listing detail page shows the full availability history timeline

## Architecture

The application follows a clean architecture with:
- Route handlers in `flask_app/routes/`
- Business logic in `flask_app/services/`
- Configuration in `flask_app/config.py`
- Templates in `templates/`
- Static assets in `static/`

## Deployment

Currently deployed at [https://cm-rentals.com](https://cm-rentals.com)

The production setup uses:
- mikr.us VPS (IPv6-only)
- Nginx as reverse proxy
- Cloudflare for IPv4 access and SSL
- Gunicorn as WSGI server

## Contributing

The project was created to solve a one-time need, and the public website is basically collateral,
a side effect from that. Therefore my engagement on the project might be more moderate in the future,
maybe only with some occasional availability updates.
But suggestions and bug reports are more than welcome via GitHub Issues, and I'am also open to
contact through dedicated e-mail, contact@cm-rentals.com, including requests for adding new properties
and updating the availability.

### Bug Reports

Please open a GitHub Issue with:
- Description of the bug
- Steps to reproduce
- Expected vs actual behavior

### Pull Requests

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a PR with clear description

## License

MIT License - See [LICENSE](LICENSE) file for details.

## Author

Built by [Przemysław Kępka](https://przemek-kepka.com)

- GitHub: [@PrzemyslawKepka](https://github.com/PrzemyslawKepka)
- Portfolio: [przemek-kepka.com](https://przemek-kepka.com)
