# Flask vs Streamlit App Comparison Guide

This document provides a detailed comparison between the Flask application (`cm-rentals-new`) and the Streamlit application (`property-map`) to help you understand how the Flask version works by relating it to concepts you already know from Streamlit.

---

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Application Structure](#application-structure)
3. [Data Access Layer](#data-access-layer)
4. [Request/Response Flow](#requestresponse-flow)
5. [UI Rendering](#ui-rendering)
6. [Map Building](#map-building)
7. [Key Concepts Explained](#key-concepts-explained)
8. [Code Flow Walkthrough](#code-flow-walkthrough)

---

## Architecture Overview

### Streamlit (What You Know)
- **Single-file execution**: The app runs top-to-bottom, re-executing on each interaction
- **State management**: Uses `st.session_state` to persist data between reruns
- **Reactive UI**: UI elements automatically trigger reruns when changed
- **Implicit routing**: Streamlit handles page navigation internally
- **Widget-based**: UI is built using Streamlit widgets (`st.sidebar`, `st.slider`, etc.)

### Flask (What You're Learning)
- **Request-response model**: Each HTTP request triggers a specific route handler
- **Explicit routing**: You define URL patterns and their handlers
- **Template-based**: HTML templates render the UI (like Jinja2 in Streamlit, but more control)
- **Stateless by default**: Each request is independent (state via sessions/cookies if needed)
- **Separation of concerns**: Clear separation between routes, services, and templates

---

## Application Structure

### Streamlit Structure
```
property-map/
├── app.py              # Main entry point, sets up navigation
├── pg/
│   ├── map.py         # Main map page (your familiar code)
│   └── form.py        # Form page (not currently used)
└── property_map/
    ├── db.py          # Database helper class
    └── map_utils.py   # Utility functions
```

**How it works:**
- `app.py` sets up page navigation
- `pg/map.py` contains all the logic: data fetching, filtering, map building, UI rendering
- Everything happens in one file per page

### Flask Structure
```
cm-rentals-new/
├── wsgi.py                    # Entry point (like app.py)
├── flask_app/
│   ├── __init__.py           # App factory (creates Flask app instance)
│   ├── views.py              # Route handlers (like your map.py logic)
│   ├── services/
│   │   └── properties.py     # Business logic & data access (like db.py)
│   └── utils/
│       └── map_builder.py    # Map building utilities (like map_utils.py)
└── templates/
    ├── base.html             # Base template (like a layout)
    ├── index.html            # Main page template
    └── listing_detail.html   # Detail page template
```

**Key Differences:**
- **Separation**: Logic is split across multiple files by responsibility
- **Templates**: HTML is in separate template files, not embedded in Python
- **Factory pattern**: App is created via `create_app()` function

---

## Data Access Layer

### Streamlit: `property_map/db.py`

```python
class Database:
    def __init__(self, ...):
        self.client = self.get_client()
    
    @st.cache_resource(ttl="1h")
    def get_client(_self) -> Client:
        return create_client(_self.url, _self.key)
    
    @st.cache_data(ttl="1h")
    def fetch_properties(_self, table: str) -> pd.DataFrame:
        # Returns pandas DataFrame
        response = _self.client.table(table).select("*").execute()
        return pd.DataFrame(response.data)
```

**Characteristics:**
- Uses Streamlit's `@st.cache_data` for caching
- Returns pandas DataFrames
- Simple, direct data access

### Flask: `flask_app/services/properties.py`

```python
class PropertyService:
    def __init__(self, ...):
        self._client: Optional[Client] = None
        self._cache: Dict[str, tuple[float, Any]] = {}
    
    @property
    def client(self) -> Client:
        # Lazy initialization
        if self._client is None:
            self._client = create_client(self.supabase_url, self.supabase_key)
        return self._client
    
    def list_properties(self, *, refresh: bool = False) -> List[Property]:
        # Custom caching with TTL
        cache_key = "properties"
        if not refresh:
            cached = self._get_cached(cache_key)
            if cached is not None:
                return cached
        
        # Fetch and convert to Property objects
        response = self.client.table(self.data_table).select("*").execute()
        properties = [self._build_property(row) for row in records]
        self._set_cached(cache_key, properties)
        return properties
```

**Key Differences:**
1. **Custom caching**: Manual cache with TTL (no Streamlit magic)
2. **Data objects**: Returns `Property` dataclass objects, not DataFrames
3. **Type safety**: Strong typing with dataclasses
4. **Business logic**: Includes filtering, status mapping, slug generation

**Why this matters:**
- In Streamlit, you work with DataFrames directly in your UI code
- In Flask, data is converted to objects first, then passed to templates
- This separation makes the code more maintainable and testable

---

## Request/Response Flow

### Streamlit Flow (What You Know)

```
User opens app
    ↓
app.py runs → sets up navigation
    ↓
pg/map.py runs (top to bottom):
    1. Load data from Supabase
    2. Create sidebar filters
    3. Filter data based on user input
    4. Build map
    5. Display map
    6. Display table
    ↓
User interacts (changes filter)
    ↓
pg/map.py runs again (rerun)
    ↓
Repeat...
```

**Key point:** The entire script re-executes on each interaction.

### Flask Flow (What You're Learning)

```
User visits URL (e.g., /)
    ↓
Flask matches URL to route in views.py
    ↓
Route handler function executes:
    @bp.route("/")
    def index():
        1. Get PropertyService from app config
        2. Fetch all properties
        3. Parse query parameters (filters)
        4. Filter properties
        5. Build map HTML
        6. Render template with data
    ↓
Template (index.html) renders with data
    ↓
HTML sent to browser
    ↓
User submits form (changes filter)
    ↓
Browser sends GET request with query params
    ↓
Same route handler runs again
    ↓
Repeat...
```

**Key Differences:**
1. **Explicit routing**: URLs map to specific functions
2. **Query parameters**: Filters come from URL query string (`?price_min=5000&status=Free+rooms`)
3. **Template rendering**: HTML is generated from templates, not Python code
4. **No automatic reruns**: Each request is independent

---

## UI Rendering

### Streamlit: Widget-Based UI

```python
# In pg/map.py
st.sidebar.slider("Price filter", ...)
st.sidebar.multiselect("Status filter", ...)
st_folium(m, width=map_width, height=map_height)
st.dataframe(filtered_df[...])
```

**Characteristics:**
- UI is defined in Python code
- Streamlit handles HTML generation
- Widgets automatically trigger reruns
- Limited styling control

### Flask: Template-Based UI

```python
# In views.py
return render_template(
    "index.html",
    properties=filtered_properties,
    status_options=status_options,
    selected_statuses=selected_statuses,
    ...
)
```

```html
<!-- In templates/index.html -->
<form method="get" class="filters__form">
  <input type="number" name="price_min" value="{{ selected_price_min }}">
  <input type="number" name="price_max" value="{{ selected_price_max }}">
  {% for status in status_options %}
    <input type="checkbox" name="status" value="{{ status }}">
  {% endfor %}
  <button type="submit">Apply filters</button>
</form>
```

**Characteristics:**
- UI is defined in HTML templates
- Jinja2 templating (similar to what Streamlit uses internally)
- Full control over HTML/CSS
- Forms submit via HTTP GET/POST

**Template Inheritance:**
```html
<!-- base.html defines the layout -->
{% block content %}{% endblock %}

<!-- index.html extends base.html -->
{% extends "base.html" %}
{% block content %}
  <!-- Page-specific content -->
{% endblock %}
```

This is like having a reusable layout component in Streamlit, but more flexible.

---

## Map Building

### Streamlit: Direct Folium Integration

```python
# In pg/map.py
m = folium.Map(location=start_coords, zoom_start=13)

for index, row in filtered_df.iterrows():
    folium.Marker(...).add_to(m)

st_folium(m, width=map_width, height=map_height)
```

**How it works:**
- Create Folium map object
- Add markers
- `st_folium()` handles rendering

### Flask: HTML Extraction

```python
# In flask_app/utils/map_builder.py
def build_map_html(properties, ...) -> dict:
    fmap = folium.Map(location=[center_lat, center_lon], zoom_start=13)
    
    for prop in properties:
        folium.Marker(...).add_to(fmap)
    
    # Extract HTML from Folium
    full_html = fmap.get_root().render()
    
    # Split into head (CSS/JS) and body (map div + scripts)
    head_content = extract_head(full_html)
    body_content = extract_body(full_html)
    
    return {"head": head_content, "body": body_content}
```

```python
# In views.py
map_data = build_map_html(filtered_properties, ...)

return render_template(
    "index.html",
    map_head=map_data["head"],  # Goes in <head>
    map_html=map_data["body"],   # Goes in <body>
)
```

```html
<!-- In templates/index.html -->
{% block map_head %}
  {{ map_head | safe }}
{% endblock %}

<div class="map-embed">
  {{ map_html | safe }}
</div>
```

**Why this complexity?**
- Folium generates a complete HTML page
- We need to extract just the map parts
- Head content (CSS/JS) goes in template's `<head>`
- Body content (map div) goes in template's `<body>`
- This allows the map to work within our custom page layout

---

## Key Concepts Explained

### 1. Blueprints (Flask's Module System)

**Streamlit equivalent:** Pages (`st.Page`)

```python
# In Streamlit
map_page = st.Page("pg/map.py", title="Chiang Mai rentals")
pg = st.navigation([map_page])
```

```python
# In Flask
bp = Blueprint("main", __name__)

@bp.route("/")
def index():
    ...

@bp.route("/listing/<slug>")
def listing_detail(slug):
    ...

# Register in __init__.py
app.register_blueprint(bp)
```

**Purpose:** Organize routes into modules. Like having separate page files in Streamlit, but more flexible.

### 2. Application Factory Pattern

```python
# flask_app/__init__.py
def create_app() -> Flask:
    app = Flask(__name__)
    property_service = PropertyService()
    app.config["PROPERTY_SERVICE"] = property_service
    app.register_blueprint(main_bp)
    return app
```

**Why?**
- Allows creating multiple app instances (testing, different configs)
- Better for deployment (WSGI servers)
- Dependency injection: services are created once and shared

**Streamlit equivalent:** Just running `app.py` directly

### 3. Context Processors

```python
@app.context_processor
def inject_globals():
    return {
        "property_service": property_service,
        "current_year": datetime.utcnow().year,
    }
```

**Purpose:** Make variables available in ALL templates automatically.

**Usage in template:**
```html
<footer>
  &copy; {{ current_year }} CM Rentals
</footer>
```

**Streamlit equivalent:** Global variables accessible everywhere

### 4. URL Generation

```python
# In views.py
detail_urls = {
    prop.slug: url_for("main.listing_detail", slug=prop.slug)
    for prop in filtered_properties
}
```

```html
<!-- In template -->
<a href="{{ url_for('main.index') }}">Home</a>
```

**Purpose:** Generate URLs dynamically. If you change a route name, all URLs update automatically.

**Streamlit equivalent:** Streamlit handles this internally

### 5. Query Parameters

**Streamlit:**
```python
# Filters are in session state, automatically synced
price_filter = st.sidebar.slider(...)
```

**Flask:**
```python
# Filters come from URL query string
query_min = request.args.get("price_min")  # From ?price_min=5000
query_max = request.args.get("price_max")   # From ?price_max=15000
selected_statuses = request.args.getlist("status")  # From ?status=Free+rooms&status=TBD
```

**Why?**
- URLs are shareable (you can bookmark filtered views)
- Browser back/forward works
- More RESTful approach

---

## Code Flow Walkthrough

### Scenario: User visits homepage and filters by price

#### Streamlit Flow

1. **User opens app**
   - `app.py` runs → sets up navigation
   - `pg/map.py` runs

2. **Data loading** (in `pg/map.py`)
   ```python
   supabase = Database()
   df_all = supabase.fetch_properties(table="all")
   ```
   - `Database.fetch_properties()` is called
   - Streamlit cache checks: is data cached? If yes, return cached DataFrame
   - If no, fetch from Supabase, cache it, return DataFrame

3. **UI rendering** (in `pg/map.py`)
   ```python
   price_filter = st.sidebar.slider(...)
   ```
   - Streamlit renders slider widget
   - Initial value set from DataFrame min/max

4. **Filtering** (in `pg/map.py`)
   ```python
   price_mask = (df_all["price"] >= price_filter[0]) & (df_all["price"] <= price_filter[1])
   filtered_df = df_all[price_mask]
   ```
   - Filter DataFrame using pandas boolean indexing

5. **Map building** (in `pg/map.py`)
   ```python
   m = folium.Map(...)
   for index, row in filtered_df.iterrows():
       folium.Marker(...).add_to(m)
   st_folium(m, ...)
   ```
   - Create map, add markers, Streamlit renders it

6. **User changes slider**
   - Streamlit detects change
   - `pg/map.py` reruns from top
   - Steps 2-5 repeat with new filter value

#### Flask Flow

1. **User visits `/`**
   - Flask matches URL to `@bp.route("/")` in `views.py`
   - `index()` function executes

2. **Get service** (in `views.py`)
   ```python
   service = _property_service()
   ```
   - Retrieves `PropertyService` from `app.config["PROPERTY_SERVICE"]`
   - This was created once when app started (in `__init__.py`)

3. **Load data** (in `views.py`)
   ```python
   all_properties = service.list_properties()
   ```
   - `PropertyService.list_properties()` checks cache
   - If cached and not expired, return cached list of `Property` objects
   - If not cached, fetch from Supabase, convert rows to `Property` objects, cache, return

4. **Parse filters** (in `views.py`)
   ```python
   query_min = _parse_int(request.args.get("price_min"))
   query_max = _parse_int(request.args.get("price_max"))
   ```
   - Extract filter values from URL query string
   - First visit: no query params, so `query_min = None`

5. **Filter data** (in `views.py`)
   ```python
   filtered_properties = service.filter_properties(
       min_price=query_min or price_min,
       max_price=query_max or price_max,
       statuses=selected_statuses,
   )
   ```
   - `PropertyService.filter_properties()` loops through properties
   - Returns filtered list of `Property` objects

6. **Build map** (in `views.py`)
   ```python
   map_data = build_map_html(
       filtered_properties,
       property_service=service,
       default_location=default_location,
       detail_url_by_slug=detail_urls,
   )
   ```
   - `build_map_html()` creates Folium map
   - Adds markers for each property
   - Extracts HTML, returns `{"head": ..., "body": ...}`

7. **Render template** (in `views.py`)
   ```python
   return render_template(
       "index.html",
       properties=filtered_properties,
       map_head=map_data["head"],
       map_html=map_data["body"],
       ...
   )
   ```
   - Jinja2 renders `templates/index.html`
   - Replaces `{{ properties }}`, `{{ map_html }}`, etc. with actual values
   - Returns complete HTML page

8. **User submits form** (changes price filter)
   - Browser sends GET request: `/?price_min=5000&price_max=15000`
   - Flask matches to same route
   - `index()` runs again
   - Steps 2-7 repeat with new query parameters

---

## Side-by-Side Code Comparison

### Data Fetching

**Streamlit:**
```python
supabase = Database()
df_all = supabase.fetch_properties(table="all")
# df_all is a pandas DataFrame
# Access: df_all["price"], df_all["title"], etc.
```

**Flask:**
```python
service = _property_service()
all_properties = service.list_properties()
# all_properties is a List[Property]
# Access: prop.price, prop.title, etc.
```

### Filtering

**Streamlit:**
```python
price_mask = (df_all["price"] >= price_filter[0]) & (df_all["price"] <= price_filter[1])
status_mask = df_all["mid_Sep_flag"].isin(status_filter)
filtered_df = df_all[price_mask & status_mask]
```

**Flask:**
```python
filtered_properties = service.filter_properties(
    min_price=query_min or price_min,
    max_price=query_max or price_max,
    statuses=selected_statuses,
)
# Returns List[Property] - filtering logic is in PropertyService
```

### Map Creation

**Streamlit:**
```python
m = folium.Map(location=start_coords, zoom_start=13)
for index, row in filtered_df.iterrows():
    folium.Marker(
        location=[row["latitude"], row["longitude"]],
        popup=popup_text,
        icon=folium.Icon(color=icon_color, icon="home"),
    ).add_to(m)
st_folium(m, width=map_width, height=map_height)
```

**Flask:**
```python
# In views.py
map_data = build_map_html(filtered_properties, ...)

# In map_builder.py
fmap = folium.Map(location=[center_lat, center_lon], zoom_start=13)
for prop in filtered_properties:
    folium.Marker(
        location=[prop.latitude, prop.longitude],
        popup=popup_html,
        icon=folium.Icon(color=marker_color, icon="home"),
    ).add_to(fmap)
# Extract and return HTML
return {"head": head_content, "body": body_content}
```

### UI Elements

**Streamlit:**
```python
price_filter = st.sidebar.slider(
    "Price filter (in THB)",
    min_value=df_all["price"].min(),
    max_value=df_all["price"].max(),
    value=(df_all["price"].min(), df_all["price"].max()),
)
```

**Flask:**
```html
<!-- In template -->
<input
    type="number"
    name="price_min"
    min="{{ price_min }}"
    max="{{ price_max }}"
    value="{{ selected_price_min }}"
>
```

---

## Key Takeaways

1. **Separation of Concerns**
   - Streamlit: Logic and UI mixed in one file
   - Flask: Logic in Python, UI in templates

2. **State Management**
   - Streamlit: Automatic via `st.session_state` and reruns
   - Flask: Manual via URL query parameters, sessions, or cookies

3. **Data Representation**
   - Streamlit: Pandas DataFrames (flexible, but less type-safe)
   - Flask: Dataclass objects (type-safe, but more structured)

4. **Caching**
   - Streamlit: `@st.cache_data` decorator (automatic)
   - Flask: Manual cache dictionary with TTL

5. **URLs and Routing**
   - Streamlit: Internal routing (you don't see URLs)
   - Flask: Explicit routes (`@bp.route("/")`)

6. **Templates**
   - Streamlit: UI defined in Python
   - Flask: UI defined in HTML templates with Jinja2

---

## Understanding the Flask App Structure

### Entry Point: `wsgi.py`
```python
from flask_app import create_app
app = create_app()
```
- This is what runs when you start the server
- Calls `create_app()` to build the Flask application

### App Factory: `flask_app/__init__.py`
```python
def create_app() -> Flask:
    app = Flask(__name__)
    property_service = PropertyService()  # Create service once
    app.config["PROPERTY_SERVICE"] = property_service  # Store in app config
    app.register_blueprint(main_bp)  # Register routes
    return app
```
- Creates the Flask app instance
- Initializes services (like your `Database` class)
- Registers blueprints (routes)
- Returns configured app

### Routes: `flask_app/views.py`
```python
bp = Blueprint("main", __name__)

@bp.route("/")
def index():
    # Handle homepage
    ...

@bp.route("/listing/<slug>")
def listing_detail(slug):
    # Handle detail page
    ...
```
- Defines URL patterns and their handlers
- Like your `pg/map.py` but split by URL instead of page

### Service Layer: `flask_app/services/properties.py`
```python
class PropertyService:
    def list_properties(self) -> List[Property]:
        # Fetch and cache properties
        ...
    
    def filter_properties(self, ...) -> List[Property]:
        # Filter logic
        ...
```
- Business logic and data access
- Similar to your `Database` class but returns objects instead of DataFrames

### Utilities: `flask_app/utils/map_builder.py`
```python
def build_map_html(...) -> dict:
    # Build Folium map and extract HTML
    ...
```
- Helper functions
- Similar to your `map_utils.py`

### Templates: `templates/*.html`
- HTML files with Jinja2 templating
- Like Streamlit's internal template system, but you control it

---

## Common Patterns Explained

### Pattern 1: Getting the Service in Routes

```python
def _property_service() -> PropertyService:
    service = current_app.config.get("PROPERTY_SERVICE")
    if not service:
        raise RuntimeError("Property service is not configured.")
    return service
```

**Why?**
- Service is stored in app config (created once in `__init__.py`)
- `current_app` is Flask's way to access the app instance from anywhere
- This function retrieves it safely

**Streamlit equivalent:** Just creating `Database()` directly (but Flask prefers dependency injection)

### Pattern 2: Query Parameter Parsing

```python
query_min = _parse_int(request.args.get("price_min"))
```

**What's happening:**
- `request.args` is a dictionary of URL query parameters
- `?price_min=5000` → `request.args.get("price_min")` returns `"5000"` (string)
- `_parse_int()` converts to integer or returns `None`

**Streamlit equivalent:** Streamlit widgets handle this automatically

### Pattern 3: Template Variables

```python
return render_template(
    "index.html",
    properties=filtered_properties,
    price_min=price_min,
)
```

**In template:**
```html
{% for listing in properties %}
  <tr>
    <td>{{ listing.title }}</td>
  </tr>
{% endfor %}
```

**What's happening:**
- Variables passed to `render_template()` become available in the template
- Jinja2 syntax (`{{ }}` for variables, `{% %}` for logic) processes the template
- Final HTML is returned to browser

**Streamlit equivalent:** Variables are just available in scope (but Flask templates are separate files)

---

## Debugging Tips

### In Streamlit
- Print statements work (output appears in sidebar)
- `st.write()` to inspect variables
- Reruns happen automatically

### In Flask
- Use Flask's debug mode: `app.run(debug=True)`
- Print to console (check terminal)
- Use `print()` or logging
- Browser dev tools for frontend debugging
- Flask debugger shows error pages with stack traces

---

## Next Steps for Understanding

1. **Start with the flow**: Follow a request from URL to response
2. **Read the templates**: See how data flows into HTML
3. **Trace the service**: Follow how `PropertyService` works
4. **Compare side-by-side**: Keep Streamlit code open while reading Flask code
5. **Experiment**: Change values and see what happens

---

## Summary

The Flask app does the same thing as your Streamlit app, but with a different architecture:

- **Streamlit**: Single file, reactive, widget-based, DataFrame-centric
- **Flask**: Multi-file, request-response, template-based, object-centric

Both fetch from Supabase, filter properties, and display maps. The Flask version just organizes the code differently and gives you more control over the HTML/CSS.

The core logic is the same—you're just seeing it structured in a more traditional web application pattern.

