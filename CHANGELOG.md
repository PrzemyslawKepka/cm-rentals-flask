# Changelog

All notable changes to the CM-Rentals Flask project are documented in this file.

## [2.0.0] - 2026-01 - Flask Production Version

### Added
- Complete Flask migration from Streamlit version
- SEO optimization (meta tags, proper HTML structure, sitemaps)
- Custom UI with Folium maps integration
- Individual listing detail pages with comprehensive property information
- Improved mobile responsiveness across all pages
- Availability tracking system with automatic status updates
- Privacy policy page
- GitHub link in footer for open source transparency
- Comprehensive README with setup instructions
- MIT License

### Changed
- **Framework:** Migrated from Streamlit to Flask for better SEO and control
- **Maps:** Switched from Streamlit-Folium to direct Folium integration for better customization
- **UI/UX:** Complete redesign with custom CSS for better user experience
- **Routing:** Implemented proper URL routing with slug-based listing pages
- **Performance:** Added caching layer for property data (configurable TTL)

### Technical Details
- Python 3.11
- Flask web framework
- Supabase for database (PostgreSQL)
- Folium for interactive maps
- Gunicorn for production WSGI server
- Nginx reverse proxy
- Cloudflare for DNS and SSL

## [1.0.0] - Late-September 2025 - Streamlit Public Version

### Added
- Public version of property-map tool
- Specialized for Chiang Mai rentals
- Interactive map with Folium
- Removed form input (admin manages data in Supabase)
- Deployed to production at cm-rentals.com (later migrated to Flask)
- Price range filters
- Availability status filters

### Technical Details
- Streamlit framework
- Supabase backend
- Streamlit-Folium for maps

## [0.1.0] - Mid-September 2025 - Weekend MVP (property-map)

### Added
- Initial weekend MVP built with Streamlit
- Form-based property input
- Basic map visualization
- Supabase integration
- Personal tool for tracking rental properties

### Purpose
- Solve personal apartment hunting challenges
- Aggregate properties from multiple sources (Facebook, Google Maps, etc.)
- Map-based visualization for location-based decisions

---

## Migration Journey

The evolution of this project demonstrates different approaches to building web applications:

1. **Property-map (v0.1):** Weekend MVP with form input - validated the concept
2. **CM-Rentals Streamlit (v1.0):** Public version - rapid deployment, proved user demand
3. **CM-Rentals Flask (v2.0):** Production version - SEO optimization, better UX, scalability

Each version served its purpose and taught valuable lessons about framework selection, deployment strategies, and product evolution.
